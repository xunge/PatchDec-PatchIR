#!/usr/bin/env python3
"""V3.1 captured-context normalization for PatchDec. Requires bundled V2 and capture module.
Read verified compressed preprocessed units captured during compilation; no historical rebuild.
Contextual C fragments have reversible names, NOT standalone C compilation units.
No project build scripts, network access, or generated C programs are executed.
Use trusted historical source/metadata, an isolated unprivileged account, and
exact historical generated headers for reproducible preprocessing.
"""
from __future__ import annotations
import argparse, collections, concurrent.futures, contextlib, hashlib, json, os
from pathlib import Path
import re, shutil, sqlite3, subprocess, sys, tarfile, tempfile
import filter_normalize_patchdec_v2 as v2
import patchdec_context_v31 as capture
from functools import lru_cache

VERSION='captured-context-paired-v3.1'
SIDES=('before','after')
R=v2.Reject

def reject(reason, detail='', stage='context_recovery'):
    raise R(stage,reason,detail)

def digest(x): return hashlib.sha256(x).hexdigest()
def readonly(p): return sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro',uri=True)
def jsonlines(path):
    with open(path,encoding='utf-8') as f:
        for l in f:
            if l.strip(): yield json.loads(l)

def invoke(cmd, cfg, data=None, cwd=None, reason='context_compiler_failed'):
    try:
        p=subprocess.run(cmd,input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=cwd,timeout=cfg['timeout'],env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_TERMINAL_PROMPT':'0'})
    except (OSError,subprocess.TimeoutExpired) as e: reject('context_command_error',e)
    if p.returncode: reject(reason,p.stderr.decode('utf-8','replace')[-4000:])
    if len(p.stdout)>cfg['max_bytes']: reject('context_output_too_large',len(p.stdout))
    return p.stdout

# Replay only flags that affect source interpretation and known benign flags.
# No response files, plugins, arbitrary driver actions, or shell commands.
SINGLE=re.compile(r'^(?:-O(?:[0-3sgz]|fast)?|-g(?:[0-3]|dwarf-[2-5]|line-tables-only)?|-std=[A-Za-z0-9+_-]+|--target=[A-Za-z0-9_.-]+|-m(?:32|64|sse[0-9.]*|avx[0-9]*|no-[A-Za-z0-9_-]+)|-m(?:arch|tune|abi|cpu)=[A-Za-z0-9_.+-]+|-f(?:PIC|pic|PIE|pie|no-pic|no-pie|no-PIE|no-PIC|no-lto|lto|wrapv|no-wrapv|strict-overflow|no-strict-overflow|strict-aliasing|no-strict-aliasing|no-builtin(?:-[A-Za-z0-9_]+)?|builtin|unsigned-char|signed-char|short-wchar|short-enums|no-short-enums|ms-extensions|gnu89-inline|no-gnu89-inline|common|no-common|freestanding|hosted|blocks|no-blocks|visibility=(?:hidden|default|protected)|stack-protector(?:-strong|-all)?|no-stack-protector|no-omit-frame-pointer|omit-frame-pointer|fast-math|no-fast-math|finite-math-only|no-finite-math-only|math-errno|no-math-errno|exceptions|no-exceptions|unwind-tables|no-unwind-tables|asynchronous-unwind-tables|no-asynchronous-unwind-tables|no-ident|no-color-diagnostics|color-diagnostics|diagnostics-color(?:=always|=never|=auto)?)|-pthread|-ansi|-pedantic(?:-errors)?|-pipe|-nostdinc|-nostdlibinc|-nobuiltininc|-w|-W(?![alp],)[A-Za-z0-9_=,+.-]+)$')
PATH_FLAGS=('-I','-isystem','-iquote','-idirafter','-include','-imacros','--sysroot','-isysroot','-resource-dir')

def ast_function(pp,name,std,target,cfg,semantic_flags=()):
    # A filtered Clang JSON dump can contain multiple adjacent JSON documents.
    argv=[cfg['clang'],'-target',target,'-x','cpp-output','-std='+std,*semantic_flags,'-fsyntax-only','-Wno-everything',*(['-Wno-error=implicit-function-declaration','-Wno-error=implicit-int'] if cfg.get('historical_implicit') else ['-Werror=implicit-function-declaration','-Werror=implicit-int']),'-Xclang','-ast-dump=json','-Xclang','-ast-dump-filter','-Xclang',name,'-']
    raw=invoke(argv,cfg,pp,reason='context_ast_failed').decode('utf-8')
    dec=json.JSONDecoder(); pos=0; candidates=[]
    while pos<len(raw):
        while pos<len(raw) and raw[pos].isspace(): pos+=1
        if pos==len(raw): break
        try: n,pos=dec.raw_decode(raw,pos)
        except ValueError as e: reject('context_ast_json_invalid',e)
        if v2.defn(n) and n.get('name')==name: candidates.append(n)
    if len(candidates)!=1: reject('context_target_not_unique',f'{name}: {len(candidates)}')
    return candidates[0]

EXTRA_KEYWORDS=set('struct union enum typedef __attribute__ __attribute __asm__ __asm asm __real__ __imag__ _Alignas __alignof__ __auto_type __builtin_offsetof __builtin_types_compatible_p __builtin_choose_expr __builtin_va_list __builtin_va_start __builtin_va_end __builtin_va_arg __builtin_va_copy __builtin_bit_cast __int64 __int32 __int16 __int8 __declspec'.split())
# Known spelling of compiler attributes is preserved, but unsupported attribute
# identifier arguments are rejected unless semantically bound elsewhere.
ATTR=set('unused __unused__ used __used__ always_inline __always_inline__ noinline __noinline__ noreturn __noreturn__ warn_unused_result __warn_unused_result__ pure __pure__ const __const__ cold __cold__ hot __hot__ aligned __aligned__ packed __packed__ visibility __visibility__ format __format__ printf scanf nonnull __nonnull__ deprecated __deprecated__ fallthrough __fallthrough__'.split())
KEYWORDS=v2.KEYWORDS|EXTRA_KEYWORDS

def loc_edit(edits,pp,lo,hi,loc,name,key):
    off=v2.loc_offset(loc); data=name.encode()
    if off is None or not lo<=off<hi or pp[off:off+len(data)]!=data or loc.get('tokLen')!=len(data): reject('context_identifier_location_mismatch',name,'binding_normalization')
    val=(len(data),key)
    if off in edits and edits[off]!=val: reject('context_conflicting_edits',name,'binding_normalization')
    edits[off]=val

class ContextSide:
    def __init__(self,pp,name,std,target,cfg,provenance,semantic_flags=()):
        self.pp,self.name,self.std,self.target,self.cfg,self.provenance=pp,name,std,target,cfg,provenance
        self.semantic_flags=semantic_flags; self.func=ast_function(pp,name,std,target,cfg,semantic_flags); self.lo,self.hi=v2.node_range(self.func)
        self.nodes=list(v2.walk(self.func)); self.edits={}; self.bindings=[]; self.labels=[]; self.external={}; self.typewords=set(); self.alias_keys=[]
        self.analyze()
    def edit(self,loc,n,k): loc_edit(self.edits,self.pp,self.lo,self.hi,loc,n,k)
    def alias(self,kind,name,typ=''):
        key=(kind,name)
        if key not in self.external: self.external[key]=set(); self.alias_keys.append(key)
        if typ: self.external[key].add(typ)
        return key
    def analyze(self):
        local={}; labels={}
        for n in self.nodes:
            k=n.get('kind',''); name=n.get('name',''); typ=n.get('type',{}).get('qualType','')
            for t in (n.get('type',{}),n.get('argType',{})):
                if isinstance(t,dict): self.typewords.update(v2.ids(t.get('qualType','').encode()))
            if k in ('RecordDecl','EnumDecl','TypedefDecl','FieldDecl','IndirectFieldDecl','GCCAsmStmt','MSAsmStmt','AddrLabelExpr','IndirectGotoStmt','PredefinedExpr','DesignatedInitExpr'):
                reject('context_unsupported_local_construct',k,'type_filter')
            if k=='FunctionDecl' and n is not self.func: reject('context_local_function_declaration',name,'type_filter')
            if k in ('ParmVarDecl','VarDecl'):
                if not name or n.get('storageClass')=='extern': reject('context_unsupported_local_decl',name,'dependency_filter')
                kind='arg' if k=='ParmVarDecl' else 'static' if n.get('storageClass')=='static' else 'var'
                ident=n['id']; local[ident]=name
                self.bindings.append({'id':ident,'name':name,'kind':kind,'type':typ,'offset':v2.loc_offset(n.get('loc',{}))})
                self.edit(n.get('loc',{}),name,ident)
            elif k=='LabelStmt':
                ident=n['declId']; labels[ident]=name
                self.labels.append({'id':ident,'name':name,'kind':'label','type':'','offset':v2.node_start(n)})
                self.edit(n['range']['begin'],name,ident)
        self.bindings.sort(key=lambda x:x['offset']); self.labels.sort(key=lambda x:x['offset'])
        self.edit(self.func['loc'],self.name,('self',self.name))
        for n in self.nodes:
            k=n.get('kind'); name=n.get('name','')
            if k=='GotoStmt':
                ident=n.get('targetLabelDeclId'); self.edit(n['range']['end'],labels[ident],ident)
            elif k=='MemberExpr':
                self.edit(n['range']['end'],name,self.alias('field',name,n.get('type',{}).get('qualType','')))
            elif k=='DeclRefExpr':
                d=n.get('referencedDecl',{}); ident=d.get('id'); name=d.get('name',''); dk=d.get('kind'); typ=d.get('type',{}).get('qualType','')
                if ident in local: key=ident
                elif dk=='FunctionDecl' and name==self.name: key=('self',name)
                elif dk=='FunctionDecl' and self.cfg['allow_stdlib'] and name in v2.LIB|{x:None for x in v2.BUILTIN_CALLS}: key=('keep',name)
                elif dk=='FunctionDecl': key=self.alias('func',name,typ)
                elif dk=='VarDecl': key=self.alias('global',name,typ)
                elif dk=='EnumConstantDecl': key=self.alias('const',name,typ)
                else: reject('context_unknown_decl_reference',f'{dk}: {name}','dependency_filter')
                self.edit(n['range']['begin'],name,key)
        # Only names actually observed in AST types may be classified as types.
        # Any other unbound spelling is rejected rather than regex-guessed.
        local_names=set(local.values())|set(labels.values())
        for t in v2.tokens(self.pp[self.lo:self.hi]):
            s=t.group(); off=self.lo+t.start()
            if off in self.edits or not v2.IDENT.fullmatch(s): continue
            n=s.decode()
            if n in KEYWORDS or n in ATTR: continue
            if n in self.typewords and n not in local_names and not n.startswith('__builtin_'):
                self.edits[off]=(len(s),self.alias('type',n)); continue
            reject('context_unresolved_token',n,'binding_normalization')
    def rewrite(self,local,aliases):
        repl={**local,**aliases,('self',self.name):'func0'}
        for _,k in self.edits.values():
            if isinstance(k,tuple) and k[0]=='keep': repl[k]=k[1]
        out=[]; restore=[]; hit=set()
        for t in v2.tokens(self.pp[self.lo:self.hi]):
            raw=t.group(); off=self.lo+t.start()
            if off not in self.edits: out.append(raw); restore.append(raw); continue
            length,key=self.edits[off]
            if len(raw)!=length or key not in repl: reject('context_edit_mismatch',str(key),'binding_normalization')
            out.append(repl[key].encode()); restore.append(raw if isinstance(key,tuple) else repl[key].encode()); hit.add(off)
        if hit!=set(self.edits): reject('context_unapplied_edits',stage='binding_normalization')
        return b''.join(out).decode().strip()+'\n',b''.join(restore)
    def record(self,local,aliases):
        return {'function':{self.name:'func0'},'bindings':[{'original':x['name'],'normalized':local[x['id']],'kind':x['kind'],'type':x['type']} for x in self.bindings], 'labels':{x['name']:local[x['id']] for x in self.labels}, 'context_aliases':[{'kind':k[0],'original':k[1],'normalized':aliases[k],'types':sorted(self.external[k])} for k in self.alias_keys]}
    def validate(self,restored,local):
        new=ast_function(self.pp[:self.lo]+restored+self.pp[self.hi:],self.name,self.std,self.target,self.cfg,self.semantic_flags)
        # Compare all binding roles and expression node structure after renaming.
        # Clang IDs are process-local; assign ordered declaration indices.
        local_rename={x['name']:local[x['id']] for x in self.bindings if sum(y['name']==x['name'] for y in self.bindings)==1}
        def signature(func, original):
            nodes=list(v2.walk(func)); ds={n['id']:i for i,n in enumerate(x for x in nodes if x.get('kind') in ('VarDecl','ParmVarDecl'))}; ls={n['declId']:i for i,n in enumerate(x for x in nodes if x.get('kind')=='LabelStmt')}
            out=[]
            for n in nodes:
                k=n.get('kind'); d=n.get('referencedDecl',{}); ident=d.get('id')
                ref=('local',ds[ident]) if ident in ds else (d.get('kind'),d.get('name'))
                if k=='DeclRefExpr': extra=ref
                elif k=='GotoStmt': extra=ls.get(n.get('targetLabelDeclId'))
                elif k in ('VarDecl','ParmVarDecl','LabelStmt'): extra=n.get('storageClass')
                else: extra=(n.get('name'),n.get('opcode'),n.get('value'),n.get('castKind'),n.get('isArrow'))
                types=[]
                for field in ('type','argType','typeArg'):
                    t=n.get(field,{})
                    if isinstance(t,dict):
                        q=t.get('qualType','')
                        if original:
                            q=re.sub(r'\[[^\]]*\]',lambda m:re.sub(r'\b[A-Za-z_]\w*\b',lambda z:local_rename.get(z.group(),z.group()),m.group()),q)
                        types.append(q)
                out.append((k,extra,tuple(types),len(n.get('inner',[]))))
            return out
        if signature(self.func,True)!=signature(new,False): reject('context_binding_roundtrip_mismatch',stage='normalized_validation')


def get_context(row,side,cfg,manifest):
    # No Git, no missing include directory recovery, no replay of arbitrary commands.
    try:
        rec=capture.load_side(cfg['store'],row,side)
        if rec['clang_version']!=cfg['clang_version']:
            reject('captured_compiler_version_mismatch',rec['clang_version'])
        if rec.get('volatile_macro_tokens') and not cfg['allow_volatile']:
            reject('volatile_predefined_macro_in_context',rec['volatile_macro_tokens'])
        raw=capture.get(cfg['store'],rec['source_sha256'],cfg['max_bytes'])
        snippet=row['source_'+side].strip().encode()
        if snippet not in raw:
            st=v2.token_sequence(snippet); rt=v2.token_sequence(raw)
            if not st or not any(rt[i:i+len(st)]==st for i,x in enumerate(rt) if x==st[0]):
                reject('captured_source_mismatch',rec['source_path'])
        pp=capture.get(cfg['store'],rec['plain_sha256'],cfg['max_bytes'])
        extra=rec['semantic_flags']; std=rec['std']; target=rec['target']
        if any(not SINGLE.fullmatch(x) for x in extra):
            reject('unsupported_captured_semantic_flag',[x for x in extra if not SINGLE.fullmatch(x)])
        if not re.fullmatch('[A-Za-z0-9+_-]+',std) or not re.fullmatch('[A-Za-z0-9_.-]+',target):
            reject('invalid_captured_target_or_std',str((target,std)))
        return ContextSide(pp,row['function_name'],std,target,cfg,{'method':'captured_preprocessed_unit','command_id':rec['command_id'],'preprocessed_sha256':rec['preprocessed_sha256'],'plain_sha256':rec['plain_sha256'],'macro_trace_sha256':rec['macro_trace_sha256'],'source_sha256':rec['source_sha256'],'ir_sha256':rec['ir_sha256'],'commit':row.get('commit_'+side),'file':row.get('file_'+side),'semantic_flags':extra,'standard':std,'target':target,'volatile_macro_tokens':rec.get('volatile_macro_tokens',[])},extra)
    except (ValueError,OSError,KeyError) as e:
        reject('captured_context_unavailable',str(e))

def context_pair(row,cfg,manifest):
    a=get_context(row,'before',cfg,manifest); b=get_context(row,'after',cfg,manifest)
    # V2 pair matching operates on lexical declarations. Match same names across
    # sides, preserve different external symbols, and never use raw AST IDs cross-side.
    a.external_saved=a.external; b.external_saved=b.external
    a.external={}; b.external={}
    ma,mb,_=v2.assign_pair(a,b); a.external=a.external_saved; b.external=b.external_saved
    counters=collections.Counter({'func':1}); aliases={}
    for k in dict.fromkeys(a.alias_keys+b.alias_keys):
        i=counters[k[0]]; counters[k[0]]+=1; aliases[k]=f'{k[0]}{i}'
    aa,ar=a.rewrite(ma,aliases); bb,br=b.rewrite(mb,aliases)
    xa,_=a.rewrite(v2.independent(a),aliases); xb,_=b.rewrite(v2.independent(b),aliases)
    if v2.token_sequence(xa.encode())==v2.token_sequence(xb.encode()) or v2.token_sequence(aa.encode())==v2.token_sequence(bb.encode()): reject('empty_after_normalization',stage='nonempty_patch')
    a.validate(ar,ma); b.validate(br,mb)
    if cfg.get('formatter'):
        def fmt(s):
            try: z=invoke([cfg['formatter'],'--assume-filename=normalized.c','--style=LLVM'],cfg,s.encode())
            except R: return s
            return z.decode().strip()+'\n' if v2.token_sequence(z)==v2.token_sequence(s.encode()) else s
        aa,bb=fmt(aa),fmt(bb)
    patch=v2.full_diff(aa,bb)
    assert '\n'.join(l[1:] for l in patch.splitlines() if l[0]!='+')+'\n'==aa
    assert '\n'.join(l[1:] for l in patch.splitlines() if l[0]!='-')+'\n'==bb
    return {'ok':True,'normalization_tier':'contextual','source_normalized_before':aa,'source_normalized_after':bb,'source_normalized_diff':patch,'identifier_mapping':{'before':a.record(ma,aliases),'after':b.record(mb,aliases)},'normalization_context_used':{'before':a.provenance,'after':b.provenance},'normalization_compiler_checked':True,'normalization_validation_scope':'restored_context_and_binding_roundtrip','normalization_standalone':False,'normalized_changed_lines':sum(l[0] in '+-' for l in patch.splitlines())}


def recover(task):
    key,row,cfg,old,manifest=task
    try:
        return key,context_pair(row,cfg,None)
    except R as e:
        return key,{'ok':False,'reason':e.reason,'stage':e.stage,'detail':e.detail}
    except (OSError,UnicodeError,ValueError,KeyError,RecursionError,AssertionError) as e:
        return key,{'ok':False,'reason':'context_processing_error','detail':str(e)[:1800]}

def stats(args):
    paths=v2.input_paths(args.inputs); snap=v2.snapshot(paths)
    clang=shutil.which(args.clang); fmt=shutil.which(args.clang_format) if args.clang_format else None
    if not clang or (args.clang_format and not fmt): raise RuntimeError('Clang or clang-format not found')
    cfg={'clang':clang,'clang_version':subprocess.check_output([clang,'--version'],text=True).splitlines()[0],'formatter':fmt,'timeout':args.timeout,'max_bytes':args.max_mb*1024*1024,'allow_stdlib':args.allow_stdlib,'allow_volatile':args.allow_volatile_macros,'store':str(Path(args.context_store).resolve()),'v2':{'units':{'root':os.getcwd(),'maps':[]}}}
    report={'options':{'units':cfg['v2']['units']}}; manifest={}
    cache=Path(args.cache).resolve(); cache.parent.mkdir(parents=True,exist_ok=True)
    if cache.exists(): raise FileExistsError(cache)
    temp=cache.with_suffix(cache.suffix+'.tmp'); fd=os.open(temp,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600); os.close(fd)
    db=sqlite3.connect(temp); db.executescript('CREATE TABLE result(sample_id TEXT PRIMARY KEY,pair_key TEXT,payload TEXT NOT NULL); CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL);')
    seen=set(); projects=collections.defaultdict(lambda:{'all':set(),'kept':set(),'variants':0,'kept_rows':0,'kept_unit_rows':0,'kept_unit_pairs':set(),'tiers':collections.Counter(),'tier_pairs':collections.defaultdict(set),'reasons':collections.Counter(),'reason_pairs':collections.defaultdict(set),'examples':{}}); total_rows=0
    def tasks():
        for key,split,r in v2.rows(paths):
            if args.projects and r['project'] not in args.projects: continue
            if key not in seen:
                if args.limit_pairs and len(seen)>=args.limit_pairs: continue
                seen.add(key)
            yield key,split,r,None
    try:
        with concurrent.futures.ProcessPoolExecutor(max_workers=args.jobs) as pool:
            for batch in v2.chunks(tasks(),max(16,args.jobs*2)):
                work=[(r['sample_id'],r,cfg,prev,manifest.get(r['sample_id'])) for key,split,r,prev in batch]
                for (key,split,r,prev),(sid,res) in zip(batch,pool.map(recover,work,chunksize=1)):
                    if sid!=r['sample_id']: raise RuntimeError('worker result mismatch')
                    p=projects[r['project']]; p['all'].add(key); p['variants']+=1; total_rows+=1
                    res['original_split']=split; res['unit_missing']=v2.unit_status(r,report['options']['units'])
                    db.execute('INSERT INTO result VALUES (?,?,?)',(sid,key,json.dumps(res,ensure_ascii=False)))
                    if res['ok']:
                        p['kept'].add(key); p['kept_rows']+=1;
                        if not res['unit_missing']: p['kept_unit_rows']+=1; p['kept_unit_pairs'].add(key)
                        p['tiers'][res['normalization_tier']]+=1; p['tier_pairs'][res['normalization_tier']].add(key)
                    else:
                        reason=res['reason']; p['reasons'][reason]+=1; p['reason_pairs'][reason].add(key)
                        if reason not in p['examples']: p['examples'][reason]={'sample_id':sid,'detail':res.get('detail'),'v2_reason':res.get('v2_reason')}
                db.commit()
                if total_rows%1024<len(batch): print(f'Scanned {total_rows:,} variants; {len(seen):,} pairs; kept {sum(p["kept_rows"] for p in projects.values()):,} rows',file=sys.stderr,flush=True)
        if v2.snapshot(paths)!=snap: raise RuntimeError('input changed during scan')
        out={n:{'input_unique':len(p['all']),'retained_unique':len(p['kept']),'input_variants':p['variants'],'retained_variants':p['kept_rows'],'source_and_units_unique':len(p['kept_unit_pairs']),'source_and_units_variants':p['kept_unit_rows'],'tiers_variants':dict(p['tiers']),'tiers_unique':{k:len(v) for k,v in p['tier_pairs'].items()},'rejected_variants_by_reason':dict(p['reasons']),'rejected_unique_by_reason':{k:len(v) for k,v in p['reason_pairs'].items()},'failure_examples':p['examples']} for n,p in sorted(projects.items())}
        total={k:sum(p[k] for p in out.values()) for k in ('input_unique','retained_unique','input_variants','retained_variants','source_and_units_unique','source_and_units_variants')}
        for k in ('tiers_variants','tiers_unique','rejected_variants_by_reason','rejected_unique_by_reason'):
            c=collections.Counter()
            for p in out.values(): c.update(p[k])
            total[k]=dict(c)
        info={'version':VERSION,'inputs':snap,'options':cfg,'context_store':cfg['store'],'pilot':bool(args.limit_pairs or args.projects),'projects':out,'total':total}
        v2.put_meta(db,'report',info); db.commit(); db.close(); os.replace(temp,cache)
        rp=Path(str(cache)+'.report.json'); rp.write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n')
        print(f'{"Project":20} {"All pairs":>10} {"Kept pairs":>10} {"All rows":>10} {"Kept rows":>10}')
        for name,p in [*out.items(),('TOTAL',total)]: print(f'{name:20} {p["input_unique"]:10,d} {p["retained_unique"]:10,d} {p["input_variants"]:10,d} {p["retained_variants"]:10,d}')
        print(json.dumps(total,indent=2)); print('Report:',rp)
    finally:
        db.close()
        if temp.exists(): temp.unlink()


def export(args):
    db=readonly(args.cache); report=v2.get_meta(db,'report')
    if report['version']!=VERSION: raise ValueError('V3 cache required')
    paths=[Path(x['path']) for x in report['inputs']]
    if v2.snapshot(paths)!=report['inputs']: raise ValueError('Input snapshot changed')
    out=Path(args.out).resolve(); out.parent.mkdir(parents=True,exist_ok=True)
    if out.exists(): raise FileExistsError(out)
    stage=Path(tempfile.mkdtemp(prefix=out.name+'.tmp-',dir=out.parent)); files={}; pairs=collections.defaultdict(set); count=collections.Counter(); tiers=collections.Counter()
    try:
        for s in v2.SPLITS: files[s]=(stage/(s+'.jsonl')).open('w',encoding='utf-8')
        for key,split,r in v2.rows(paths):
            hit=db.execute('SELECT pair_key,payload FROM result WHERE sample_id=?',(r['sample_id'],)).fetchone()
            if not hit:
                if report['pilot']: continue
                raise ValueError('Missing sample in cache '+r['sample_id'])
            if hit[0]!=key: raise ValueError('Pair mismatch')
            v=json.loads(hit[1]); tier=v.get('normalization_tier')
            if not v['ok'] or (args.tier=='strict' and tier=='contextual') or (args.tier=='contextual' and tier!='contextual'): continue
            if args.require_units and v2.unit_status(r,report['options']['v2']['units']): continue
            dest='train' if args.all_train else split; pairs[key].add(dest)
            extra={k:x for k,x in v.items() if k not in ('ok','stages_passed','original_split','unit_missing','recovery_attempts')}
            if any(k in r and r[k]!=x for k,x in extra.items()): raise ValueError('Normalization field collision '+r['sample_id'])
            r.update(extra); r['normalization_version']=VERSION; r['original_split']=split; r['split']=dest
            files[dest].write(json.dumps(r,ensure_ascii=False)+'\n'); count[dest]+=1; tiers[tier]+=1
        if any(len(s)>1 for s in pairs.values()): raise ValueError('Source pair crosses splits; resolve data leakage or explicitly --all-train')
        for f in files.values(): f.close()
        (stage/'manifest.json').write_text(json.dumps({'version':VERSION,'variants':dict(count),'unique_pairs':len(pairs),'tiers':dict(tiers),'tier_policy':args.tier,'pilot':report['pilot'],'source_stats':report},indent=2)+'\n')
        if v2.snapshot(paths)!=report['inputs']: raise ValueError('Input changed during export')
        stage.rename(out); print(f'Saved {sum(count.values()):,} rows / {len(pairs):,} pairs to {out}')
    finally:
        for f in files.values(): f.close()
        db.close()
        if stage.exists(): shutil.rmtree(stage)


def main():
    p=argparse.ArgumentParser(description=__doc__); subs=p.add_subparsers(dest='cmd',required=True)
    s=subs.add_parser('stats'); s.add_argument('--inputs',nargs='+',required=True); s.add_argument('--context-store',required=True); s.add_argument('--allow-stdlib',action='store_true'); s.add_argument('--allow-volatile-macros',action='store_true'); s.add_argument('--cache',required=True)
    s.add_argument('--clang',default='clang-14'); s.add_argument('--clang-format'); s.add_argument('--jobs',type=int,default=4); s.add_argument('--timeout',type=int,default=120); s.add_argument('--max-mb',type=int,default=256)
    s.add_argument('--limit-pairs',type=int,default=0); s.add_argument('--projects',nargs='+')
    e=subs.add_parser('export'); e.add_argument('--cache',required=True); e.add_argument('--out',required=True); e.add_argument('--tier',choices=('all','contextual'),default='all'); e.add_argument('--require-units',action='store_true'); e.add_argument('--all-train',action='store_true')
    a=p.parse_args()
    if a.cmd=='stats':
        if min(a.jobs,a.timeout,a.max_mb)<1 or a.limit_pairs<0: p.error('invalid numeric options')
        stats(a)
    else: export(a)
if __name__=='__main__': main()
