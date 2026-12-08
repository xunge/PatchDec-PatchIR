#!/usr/bin/env python3
"""PatchDec V3.2.3 offline semantic/canonical normalization. V3.1 context store unchanged.
Conservative transformations; uncertain cases remain auditable and are never silently merged.
"""
from __future__ import annotations
import argparse, collections, concurrent.futures, difflib, hashlib, json, os, re, shutil, sqlite3, subprocess, sys, tempfile, struct
from pathlib import Path
import filter_normalize_patchdec_v2 as v2
import filter_normalize_patchdec_v3_1 as old
import patchdec_context_v31 as capture
import semantic32 as sem
import binary32 as binary
import function_only as fo
import contextlib, fcntl
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from patchdec_pipeline.source_diff import source_diff, source_diff_details, SOURCE_DIFF_VERSION
import importlib.metadata
def source_diff_parser_versions():
    versions={}
    for name in ('tree-sitter','tree-sitter-c'):
        try:versions[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:versions[name]='unavailable'
    return versions

VERSION='captured-context-paired-v3.3.0'
R=v2.Reject
C=collections.Counter
SIDES=('before','after')
reject=old.reject

def h(x):return hashlib.sha256(x).hexdigest()
def tokens(b):return v2.token_sequence(b)
def normtype(s):return ' '.join(s.split())
def qtype(n):return n.get('type',{}).get('desugaredQualType',n.get('type',{}).get('qualType',''))
def int_type(s):
    s=normtype(re.sub(r'\b(?:const|volatile|restrict|__restrict|__restrict__)\b','',s))
    return s if re.fullmatch(r'(?:_Bool|char|signed char|unsigned char|(?:unsigned |signed )?(?:short(?: int)?|int|long(?: int)?|long long(?: int)?)|unsigned|signed)',s) else None
def simple_type(s):
    s=normtype(s)
    return bool(s and all(x in v2.PRIMITIVE|v2.QUALIFIERS for x in s.split()))
def literal(v,t):
    t=int_type(t)
    if not t or not isinstance(v,int) or v<-(1<<63) or v>=(1<<64):return None
    # A typed expression preserves integer promotions, width and signedness.
    if t in ('int','signed int','signed') and -2147483647<=v<=2147483647:return str(v) if v>=0 else f'({v})'
    if v==-(1<<63):base='(-9223372036854775807LL - 1LL)'
    elif v<0:base=f'({v}LL)'
    elif v>=(1<<63):base=f'{v}ULL'
    else:base=f'{v}LL' if v>2147483647 else str(v)
    return f'(({t}){base})'
def loc(n):return v2.loc_offset(n.get('loc',{}))
def rng(n):
    try:return v2.node_range(n)
    except R:return (-1,-1)
def diff(a,b):
    p=v2.full_diff(a,b)
    if '\n'.join(x[1:] for x in p.splitlines() if x[0]!='+')+'\n'!=a or '\n'.join(x[1:] for x in p.splitlines() if x[0]!='-')+'\n'!=b:reject('diff_roundtrip_failed')
    return p
def change_count(p):return sum(x.startswith(('+','-')) for x in p.splitlines())
def stable_json(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'))

def volatile_use(raw,trace,volatile):
    if not volatile:return []
    # Conservative transitive macro-name reachability over all captured definitions.
    defs=collections.defaultdict(set)
    for m in re.finditer(rb'(?m)^\s*#\s*define\s+([A-Za-z_]\w*)(.*)$',trace):
        defs[m[1].decode()].update(v2.ids(m[2]))
    seen=set(v2.ids(raw));queue=list(seen)
    while queue:
        for n in defs.get(queue.pop(),()):
            if n not in seen:seen.add(n);queue.append(n)
    return sorted(set(volatile)&seen)

class Side(old.ContextSide):
    def __init__(self,row,side,cfg):
        self.row=row; self.side=side;self.quality=C();self.details={};self.canonical_edits={};self.declarator_suffix={};self.meta={};self.env=[];self.semantic=None
        try:
            rec=capture.load_side(cfg['store'],row,side);self.rec=rec
            if rec['clang_version']!=cfg['clang_version']:reject('captured_compiler_version_mismatch',rec['clang_version'])
            raw=capture.get(cfg['store'],rec['source_sha256'],cfg['max_bytes']); snippet=row['source_'+side].strip().encode()
            if snippet not in raw:
                st=tokens(snippet);rt=tokens(raw)
                if not st or not any(rt[i:i+len(st)]==st for i,x in enumerate(rt) if x==st[0]):reject('captured_source_mismatch')
            volatile=rec.get('volatile_macro_tokens',[])
            trace=capture.get(cfg['store'],rec['macro_trace_sha256'],cfg['max_bytes'])
            environment_names=('__FILE__','__LINE__','__BASE_FILE__','__COUNTER__','__INCLUDE_LEVEL__')
            self.details['environment_macros_reachable']=volatile_use(snippet,trace,environment_names)
            if self.details['environment_macros_reachable']:
                # Count raw invocations whose macro dependency graph reaches an env macro.
                defs=collections.defaultdict(set)
                for m in re.finditer(rb'(?m)^\s*#\s*define\s+([A-Za-z_]\w*)(.*)$',trace):defs[m[1].decode()].update(v2.ids(m[2]))
                affected=set(environment_names)
                while True:
                    extra={n for n,d in defs.items() if d&affected}-affected
                    if not extra:break
                    affected.update(extra)
                self.details['environment_macro_site_count']=sum(t.decode() in affected for t in tokens(snippet) if v2.IDENT.fullmatch(t))
            if volatile:
                use=volatile_use(snippet,trace,volatile)
                self.details['volatile_macro_reachable']=use
                if use and not cfg['allow_volatile']:reject('volatile_macro_reachable',use)
                if not use:self.quality['unused_volatile_context_recovered']+=1
            pp=capture.get(cfg['store'],rec['plain_sha256'],cfg['max_bytes']);marked=capture.get(cfg['store'],rec['preprocessed_sha256'],cfg['max_bytes']);flags=rec['semantic_flags'];std=rec['std'];target=rec['target']
            if any(not old.SINGLE.fullmatch(x) for x in flags):reject('unsupported_captured_semantic_flag',[x for x in flags if not old.SINGLE.fullmatch(x)])
            if not re.fullmatch('[A-Za-z0-9+_-]+',std) or not re.fullmatch('[A-Za-z0-9_.-]+',target):reject('invalid_captured_target_or_std')
            # Captured frontend successfully compiled this side; retry historical
            # implicit declarations only when strict IR verification is enabled.
            self.semantic=sem.Unit(pp,marked,flags,std,target,cfg)
            prov={k:rec[k] for k in ('command_id','preprocessed_sha256','plain_sha256','macro_trace_sha256','source_sha256','ir_sha256')};prov.update({'method':'captured_preprocessed_unit_v32','standard':std,'target':target,'semantic_flags':flags})
            super().__init__(pp,row['function_name'],std,target,cfg,prov,flags)
        except BaseException:
            self.close();raise
    def close(self):
        if self.semantic:self.semantic.close();self.semantic=None
    def alias32(self,kind,identity,name,typ='',**metadata):
        key=(kind,identity)
        if key not in self.external:self.external[key]=set();self.alias_keys.append(key);self.meta[key]={'kind':kind,'original':name,**metadata}
        if typ:self.external[key].add(typ)
        spell=self.meta[key].setdefault('original_spellings',[])
        if name not in spell:spell.append(name)
        return key
    def decl_meta(self,c):
        u=self.semantic;a=u.api;d=u.definition(c);k=a.kind(d);name=a.spelling(d);file,line,system=u.source(d);ti=u.typeinfo(a.getCursorType(d));fp=None
        if a.isCursorDefinition(d):
            lo,hi=a.range(d)
            if 0<=lo<hi<=len(self.pp):
                ts=tokens(self.pp[lo:hi]);needle=name.encode();fp=h(b'\0'.join(b'__SELF__' if t==needle else t for t in ts))
        # Source provenance is not used to allocate binary names. Paths stripped to basename for reporting only.
        return {'usr':a.usr(c),'declaration_file':file,'declaration_line':line,'system_header':system,'canonical_type':ti,'definition_fingerprint':fp,'linkage':a.getCursorLinkage(d),'storage':a.Cursor_getStorageClass(d)}
    def is_std(self,c,name):
        a=self.semantic.api;d=self.semantic.definition(c);file,_,system=self.semantic.source(d)
        return self.cfg['allow_stdlib'] and (name in v2.BUILTIN_CALLS or (name in binary.STD and system and not a.isCursorDefinition(d)))
    def alias_ref(self,c,name,kind):
        u=self.semantic;a=u.api
        if kind in ('func','global') and self.is_std(c,name):return ('keep',name)
        info=self.decl_meta(c);return self.alias32(kind,name,name,info['canonical_type']['spelling'],**info)
    def field_key(self,c):
        record,f=self.semantic.field(c);name=f['name'];return self.alias32('field',(record,name),name,f['type']['spelling'],record=list(record),ordinal=f['ordinal'],bit_offset=f['bit_offset'],bit_width=f['bit_width'],canonical_type=f['type'])
    def declarator_type(self,t,decl,parts,depth=0):
        """Produce a C declarator around a sentinel identifier. Named/typedef-backed
        records get aliases in the anonymous projection and real spelling on restore.
        Reject unknown calling conventions, VLAs, anonymous unnameable records, etc.
        """
        u=self.semantic;a=u.api;q=a.getCanonicalType(t);ti=u.typeinfo(q)
        if depth>12:raise ValueError('complex type nesting')
        qualifiers=' '.join(v for v,f in [('const',a.isConstQualifiedType),('volatile',a.isVolatileQualifiedType),('restrict',a.isRestrictQualifiedType)] if f(q))
        if q.kind==101:
            inner=a.getPointeeType(q);c=a.getCanonicalType(inner);d='*'+(qualifiers+' ' if qualifiers else '')+decl
            if c.kind in (110,111,112):d='('+d+')'
            return self.declarator_type(inner,d,parts,depth+1)
        if q.kind in (110,111):
            if q.kind!=111 or re.search(r'__attribute__|__stdcall|__vectorcall|__fastcall|__regcall|__cdecl|__attribute|__declspec',ti['canonical']):raise ValueError('unsupported function type')
            count=a.getNumArgTypes(q)
            if count<0 or count>32:raise ValueError('unsupported parameter count')
            args=[self.declarator_type(a.getArgType(q,i),'',parts,depth+1).strip() for i in range(count)]
            if a.isFunctionTypeVariadic(q):args.append('...')
            return self.declarator_type(a.getResultType(q),decl+'('+', '.join(args or ['void'])+')',parts,depth+1)
        if q.kind==112:
            size=a.getArraySize(q)
            if size<0:raise ValueError('nonconstant array')
            return self.declarator_type(a.getArrayElementType(q),decl+'['+str(size)+']',parts,depth+1)
        if q.kind in (105,106):
            d=a.getTypeDeclaration(q);dk=a.kind(d);category={'StructDecl':'struct','UnionDecl':'union','EnumDecl':'enum'}.get(dk)
            if not category:raise ValueError('unknown record')
            tag=a.spelling(d);raw=normtype(re.sub(r'\b(?:const|volatile|restrict)\b','',ti['canonical']))
            # Canonical spelling can be a typedef name for an anonymous record.
            if re.fullmatch(r'(?:struct|union|enum) [A-Za-z_]\w*',raw):restored=raw
            elif re.fullmatch(r'[A-Za-z_]\w*',raw):restored=raw
            else:raise ValueError('unnameable anonymous record')
            rk=u.record_key(d)
            if dk!='EnumDecl':u.layout(d)
            key=self.alias32('type',rk,tag or raw,ti['spelling'],canonical_type=ti,category=category,record=list(rk),record_tag=tag)
            marker='__PD322_TYPE_'+str(len(parts))+'__';parts.append((marker,key,category+' ',restored))
            return (qualifiers+' ' if qualifiers else '')+marker+(' '+decl if decl else '')
        if not simple_type(ti['canonical']):raise ValueError('unsupported base type')
        return ti['canonical']+(' '+decl if decl else '')
    def plan_declarator(self,off,name,owner,t):
        if not owner or owner.get('kind') not in ('ParmVarDecl','VarDecl'):return False
        no=loc(owner)
        if no is None or no<=off or self.pp[off+len(name.encode()):no].strip():return False
        lo,hi=rng(owner);prefix=self.pp[lo:off]
        # Only unqualified, standalone typedef declarators. Existing primitive
        # pointer rules handle casts/sizeof. Shared declarations remain intact.
        if re.search(rb'\b(?:const|volatile|restrict|_Atomic|__restrict|__restrict__)\b',prefix):return False
        p=self.parent.get(id(owner))
        if p and p.get('kind')=='DeclStmt' and sum(z.get('kind')=='VarDecl' for z in p.get('inner',[]))>1:return False
        if no not in self.edits:return False
        parts=[]
        try:template=self.declarator_type(t,'__PD322_NAME__',parts)
        except ValueError:return False
        if template.count('__PD322_NAME__')!=1:return False
        head,tail=template.split('__PD322_NAME__')
        self.canonical_edits[off]={'kind':'declarator','template':head,'parts':parts,'len':len(name.encode())}
        self.declarator_suffix[no]={'template':tail,'parts':parts}
        self.quality['complex_declarator_expanded']+=1
        return True
    def materialize_type(self,z,aliases,restore):
        text=z['template']
        for marker,key,prefix,raw in z['parts']:text=text.replace(marker,raw if restore else prefix+aliases[key])
        return text
    def type_key(self,c,name,off,is_decl=False):
        u=self.semantic;a=u.api;k=a.kind(c);t=a.getTypedefDeclUnderlyingType(c) if k=='TypedefDecl' else a.getCursorType(c);q=a.getCanonicalType(t);ti=u.typeinfo(t)
        if k=='TypedefDecl' and simple_type(ti['canonical']):
            key=self.alias32('type',('typedef',a.usr(c)),name,ti['spelling'],canonical_type=ti,category='scalar_typedef')
            if not is_decl:self.canonical_edits[off]={'kind':'scalar_typedef','replacement':ti['canonical'],'restored':ti['canonical'],'len':len(name.encode())};self.quality['scalar_typedef_expanded']+=1
            return key
        if q.kind in (105,106):
            d=a.getTypeDeclaration(q);dk=a.kind(d)
            if dk in ('StructDecl','UnionDecl','EnumDecl'):
                rk=u.record_key(d);category={'StructDecl':'struct','UnionDecl':'union','EnumDecl':'enum'}[dk]
                if dk!='EnumDecl':u.layout(d)
                key=self.alias32('type',rk,name,ti['spelling'],canonical_type=ti,category=category,record=list(rk),record_tag=a.spelling(d))
                # A typedef spelling needs a tag keyword in the canonical fragment; explicit tags already have it.
                if k=='TypedefDecl' and not is_decl:
                    prefix=' '.join(x for x in ('const' if a.isConstQualifiedType(q) else '', 'volatile' if a.isVolatileQualifiedType(q) else '') if x)
                    self.canonical_edits[off]={'kind':'record_typedef','key':key,'prefix':(prefix+' ' if prefix else '')+category+' ','restored':name,'len':len(name.encode())};self.quality['record_typedef_resolved']+=1
                elif k=='TypedefDecl' and is_decl:
                    # Local typedef declaration is its own entity; don't replace its name by a tag name.
                    return self.alias32('type',('typedef',a.usr(c)),name,ti['spelling'],canonical_type=ti,category='local_typedef')
                return key
        key=self.alias32('type',('typedef',a.usr(c) or name),name,ti['spelling'],canonical_type=ti,category='complex_typedef')
        # Expand simple pointer typedefs only when the declarator context is provably safe:
        # unqualified typedef use with no comma declarator, no function/array type.
        if k=='TypedefDecl' and not is_decl and q.kind==101:
            canonical=ti['canonical'];span=[n for n in self.nodes if n.get('kind') in ('ParmVarDecl','VarDecl','FieldDecl','CStyleCastExpr','UnaryExprOrTypeTraitExpr','FunctionDecl','TypedefDecl') and rng(n)[0]<=off<rng(n)[1]]
            owner=min(span,key=lambda n:rng(n)[1]-rng(n)[0]) if span else None
            # A primitive pointer alias can be expanded only if there are no
            # alias-level qualifiers and no shared declarator (P x,y). Preserve
            # function/array pointers and qualified pointer aliases in metadata.
            before=self.pp[max(self.lo,off-80):off];after=self.pp[off+len(name.encode()):min(self.hi,off+len(name.encode())+80)]
            qual=bool(re.search(rb'\b(?:const|volatile|restrict|__restrict__|_Atomic)\s*$',before) or re.match(rb'\s*(?:const|volatile|restrict|__restrict__|_Atomic)\b',after))
            parent=self.parent.get(id(owner)) if owner else None
            multi=bool(parent and parent.get('kind')=='DeclStmt' and len([z for z in parent.get('inner',[]) if z.get('kind')=='VarDecl'])>1)
            primitive_ptr=bool(re.fullmatch(r'[A-Za-z_][A-Za-z_ ]*\s*\*(?:\s*(?:const|volatile|restrict)\s*|\s*\*)*',canonical)) and all(z in v2.PRIMITIVE|v2.QUALIFIERS for z in re.findall(r'[A-Za-z_]\w*',canonical))
            # Function declarations are safe only when alias is the return type,
            # or another specifically resolved parameter/variable/cast owns it.
            if owner and primitive_ptr and not qual and not multi and owner.get('kind') not in ('FieldDecl','TypedefDecl'):
                self.canonical_edits[off]={'kind':'pointer_typedef','replacement':canonical,'restored':canonical,'len':len(name.encode())};self.quality['pointer_typedef_expanded']+=1
            elif not qual and not multi and self.plan_declarator(off,name,owner,t):pass
            else:self.quality['complex_typedef_preserved']+=1
        elif k=='TypedefDecl' and not is_decl:
            span=[n for n in self.nodes if n.get('kind') in ('ParmVarDecl','VarDecl') and rng(n)[0]<=off<rng(n)[1]]
            owner=min(span,key=lambda n:rng(n)[1]-rng(n)[0]) if span else None
            if q.kind==112 and self.plan_declarator(off,name,owner,t):pass
            else:self.quality['complex_typedef_preserved']+=1
        return key
    def analyze(self):
        u=self.semantic;a=u.api;self.binding_nodes={};self.parent={};self.local_cursors={};self.local_offsets={};local={};labels={}
        def index(n,p=None):
            self.parent[id(n)]=p
            for ch in n.get('inner',[]):index(ch,n)
        index(self.func)
        target=u.at(loc(self.func));u.enumerate_expr(target)
        for n in self.nodes:
            k=n.get('kind','');name=n.get('name','');typ=qtype(n)
            if k in ('ParmVarDecl','VarDecl'):
                if not name or n.get('storageClass')=='extern':reject('context_unsupported_local_decl',name)
                # Only declarations in target body/parameters, not synthetic nodes.
                off=loc(n)
                if off is None:reject('context_identifier_location_mismatch',name)
                kind='arg' if k=='ParmVarDecl' else 'static' if n.get('storageClass')=='static' else 'var';ident=n['id'];local[ident]=name
                c=u.ref(u.at(off));ti=u.typeinfo(a.getCursorType(c));usr=a.usr(c)
                if usr:self.local_cursors[usr]=ident
                decloff=a.offset(a.getCursorLocation(c))
                if decloff>=0:self.local_offsets[decloff]=ident
                self.bindings.append({'id':ident,'name':name,'kind':kind,'type':ti['canonical'] or typ,'original_type':typ,'offset':off,'typeinfo':ti});self.binding_nodes[ident]=n;self.edit(n['loc'],name,ident)
            elif k=='LabelStmt':
                ident=n['declId'];labels[ident]=name;self.labels.append({'id':ident,'name':name,'kind':'label','type':'','offset':v2.node_start(n)});self.edit(n['range']['begin'],name,ident)
            elif k in ('GCCAsmStmt','MSAsmStmt','IndirectGotoStmt','AddrLabelExpr'):
                reject('context_unsupported_control_construct',k)
        self.bindings.sort(key=lambda x:x['offset']);self.labels.sort(key=lambda x:x['offset'])
        self.edit(self.func['loc'],self.name,('self',self.name))
        for n in self.nodes:
            k=n.get('kind');name=n.get('name','')
            if k=='GotoStmt':self.edit(n['range']['end'],labels[n['targetLabelDeclId']],n['targetLabelDeclId'])
            elif k=='DeclRefExpr':
                d=n.get('referencedDecl',{});ident=d.get('id');name=d.get('name','');dk=d.get('kind');off=rng(n)[0]
                if ident in local:key=ident
                elif dk=='FunctionDecl' and name==self.name:key=('self',name)
                elif dk in ('FunctionDecl','VarDecl','EnumConstantDecl'):
                    c=u.ref(u.at(off));ck=a.kind(c)
                    if a.spelling(c)!=name:reject('libclang_reference_mismatch',f'{name}/{a.spelling(c)}')
                    if dk=='EnumConstantDecl':
                        t=u.typeinfo(a.getCursorType(c));v=a.getEnumConstantDeclUnsignedValue(c) if t['canonical'].startswith('unsigned') else a.getEnumConstantDeclValue(c)
                        key=self.alias32('const',(a.usr(c) or name),name,t['spelling'],value=v,canonical_type=t)
                        val=literal(v,t['canonical'])
                        if val:self.canonical_edits[off]={'kind':'enum','replacement':val,'restored':val,'len':len(name.encode())};self.quality['enum_resolved']+=1
                    else:key=self.alias_ref(c,name,'func' if dk=='FunctionDecl' else 'global')
                else:reject('context_unknown_decl_reference',str(dk)+':'+name)
                self.edit(n['range']['begin'],name,key)
            elif k=='MemberExpr':
                off=v2.loc_offset(n['range']['end']);c=u.ref(u.at(off))
                if a.kind(c)!='FieldDecl' or a.spelling(c)!=name:
                    c=u.resolve_field(off,name,rng(n))
                    if c is None:reject('context_member_resolution_failed',f'{name} at {off}; range={rng(n)}')
                    self.quality['member_identity_recovered']+=1
                self.edit(n['range']['end'],name,self.field_key(c))
        # Token-resolved typedef/tag references and local record/designated-initializer declarations.
        for t in v2.tokens(self.pp[self.lo:self.hi]):
            s=t.group();off=self.lo+t.start()
            if off in self.edits or not v2.IDENT.fullmatch(s):continue
            name=s.decode()
            if name in old.KEYWORDS or name in old.ATTR:continue
            c=u.at(off);r=u.ref(c);k=a.kind(r);rn=a.spelling(r)
            if k in ('TypedefDecl','StructDecl','UnionDecl','EnumDecl') and rn==name:
                is_decl=a.kind(c)==k and a.offset(a.getCursorLocation(c))==off
                key=self.type_key(r,name,off,is_decl)
            elif k=='FieldDecl' and rn==name:key=self.field_key(r)
            elif k=='EnumConstantDecl' and rn==name:
                ti=u.typeinfo(a.getCursorType(r));val=a.getEnumConstantDeclUnsignedValue(r) if ti['canonical'].startswith('unsigned') else a.getEnumConstantDeclValue(r)
                key=self.alias32('const',a.usr(r) or name,name,ti['spelling'],value=val,canonical_type=ti)
            elif k in ('ParmDecl','VarDecl') and rn==name and (a.usr(r) in self.local_cursors or a.offset(a.getCursorLocation(r)) in self.local_offsets):
                key=self.local_offsets.get(a.offset(a.getCursorLocation(r))) or self.local_cursors[a.usr(r)]
                self.quality['declaration_identity_recovered']+=1
            elif k=='FunctionDecl' and rn==name:
                key=('self',name) if name==self.name else self.alias_ref(r,name,'func')
                self.quality['declaration_identity_recovered']+=1
            elif k=='VarDecl' and rn==name and a.getCursorLinkage(r) in (2,3,4):
                key=self.alias_ref(r,name,'global');self.quality['declaration_identity_recovered']+=1
            elif name in ('__func__','__FUNCTION__','__PRETTY_FUNCTION__'):
                # Actual string is tied to the original function spelling. Preserve and annotate; don't rename.
                key=('keep',name);self.quality['predefined_function_literal_preserved']+=1
            elif name in v2.BUILTIN_CALLS:key=('keep',name)
            else:reject('context_unresolved_token',f'{name} ({a.kind(c)}/{k}/{rn})')
            self.edits[off]=(len(s),key)
        self.plan_cleanup()
    def impossible_unsigned_condition(self,n,evaluate):
        while n.get('kind') in ('ParenExpr','ImplicitCastExpr') and len(n.get('inner',[]))==1:n=n['inner'][0]
        if n.get('kind')!='BinaryOperator' or n.get('opcode') not in ('>','<') or len(n.get('inner',[]))!=2:return False
        left,right=n['inner'];op=n['opcode']
        if op=='<':left,right=right,left
        # x > UMAX (or UMAX < x), for an ordinary unsigned local of the
        # exact comparison width. Exclude volatile, calls and casts with effects.
        cmp_type=qtype(left)
        if not cmp_type.startswith('unsigned ' ) or qtype(right)!=cmp_type:return False
        while left.get('kind') in ('ParenExpr','ImplicitCastExpr') and len(left.get('inner',[]))==1:left=left['inner'][0]
        if left.get('kind')!='DeclRefExpr':return False
        ident=left.get('referencedDecl',{}).get('id');x=next((z for z in self.bindings if z['id']==ident),None)
        if not x or x['type']!=cmp_type or x['typeinfo'].get('volatile') or not 0<x['typeinfo']['size']<=8:return False
        # Right must be a literal/cast/parenthesis tree, never a side effect.
        if any(z.get('kind') not in ('IntegerLiteral','ParenExpr','ImplicitCastExpr','CStyleCastExpr','ConstantExpr') for z in v2.walk(right)):return False
        return evaluate(right)==(1<<(8*x['typeinfo']['size']))-1
    def plan_cleanup(self):
        # Ranges are disjoint after priority selection. Keep true semantics in original context.
        pp=self.pp;self.cleanup=[];u=self.semantic
        def offer(n,replacement,kind,prio=10,extend=False):
            lo,hi=rng(n)
            if not self.lo<=lo<hi<=self.hi:return
            if extend:
                m=re.match(rb'\s*;',pp[hi:self.hi]);hi+=m.end() if m else 0
            self.cleanup.append((lo,hi,replacement,kind,prio))
        def safe_const(n):
            k=n.get('kind');ch=n.get('inner',[])
            if k in ('IntegerLiteral','CharacterLiteral','GNUNullExpr'):return True
            if k=='DeclRefExpr':return n.get('referencedDecl',{}).get('kind')=='EnumConstantDecl'
            if k in ('ParenExpr','ImplicitCastExpr','CStyleCastExpr','ConstantExpr','UnaryOperator','BinaryOperator'):
                if k=='UnaryOperator' and n.get('opcode') not in ('+','-','~','!'):return False
                if k=='BinaryOperator' and n.get('opcode') not in ('+','-','*','/','%','<<','>>','&','|','^','==','!=','<','>','<=','>=','&&','||'):return False
                return bool(ch) and all(safe_const(c) for c in ch)
            if k=='UnaryExprOrTypeTraitExpr' and n.get('name')=='sizeof':
                # Only constant-sized string / primitive types; don't fold VLA or record sizeof.
                t=n.get('argType',{}).get('desugaredQualType',n.get('argType',{}).get('qualType',''))
                return bool(ch and ch[0].get('kind')=='StringLiteral') or bool(t and (simple_type(t) or ('*' in t and not any(z in t for z in ('[','(',')')))))
            return False
        def val(n):
            lo,hi=rng(n);return u.eval(lo,hi) if lo>=0 else None
        def hazards(n):return any(x.get('kind') in ('LabelStmt','CaseStmt','DefaultStmt','GotoStmt','IndirectGotoStmt','GCCAsmStmt','MSAsmStmt') for x in v2.walk(n))
        for n in self.nodes:
            k=n.get('kind');ch=n.get('inner',[]);p=self.parent.get(id(n));pk=p.get('kind') if p else None
            if k=='ParmVarDecl':
                binding=next((z for z in self.bindings if z['id']==n.get('id')),None)
                # Top-level parameter const is not part of the calling convention;
                # preserve it when the address/type can be observed in the body.
                if binding and binding['typeinfo']['const'] and not any(z.get('kind') in ('GenericSelectionExpr','TypeTraitExpr','TypeOfExprType','TypeOfType','ChooseExpr') for z in self.nodes):
                    addr=any(z.get('kind')=='UnaryOperator' and z.get('opcode')=='&' and any(q.get('kind')=='DeclRefExpr' and q.get('referencedDecl',{}).get('id')==binding['id'] for q in v2.walk(z)) for z in self.nodes)
                    # typeof may occur only in type spellings in Clang JSON. Skip conservatively.
                    if not addr and not re.search(rb'\b(?:typeof|__typeof|__typeof__|__builtin_types_compatible_p|_Generic)\b',pp[self.lo:self.hi]):
                        lo,hi=rng(n);nameoff=binding['offset'];prefix=pp[lo:nameoff];qual=list(re.finditer(rb'\b(?:const|__const|__const__)\b',prefix))
                        if qual and b'[' not in pp[lo:hi] and b'(' not in prefix:
                            m=qual[-1];star=prefix.rfind(b'*')
                            if star<0 or m.start()>star:self.cleanup.append((lo+m.start(),lo+m.end(),'','top_level_parameter_const',40))
            if k=='IfStmt' and not n.get('hasElse') and len(ch)==2 and ((safe_const(ch[0]) and val(ch[0])==0) or self.impossible_unsigned_condition(ch[0],val)) and not hazards(ch[1]):
                # Preserve an empty statement if used as the body of another control construct.
                offer(n,'' if pk=='CompoundStmt' else ';','dead_if_false',100,True);continue
            if k=='DoStmt' and len(ch)==2 and ch[0].get('kind')=='CompoundStmt' and safe_const(ch[1]) and val(ch[1])==0 and not hazards(ch[0]) and not any(x.get('kind') in ('BreakStmt','ContinueStmt') for x in v2.walk(ch[0])):
                lo,hi=rng(n);bl,bh=rng(ch[0]);m=re.match(rb'\s*;',pp[hi:self.hi]);end=hi+(m.end() if m else 0)
                if lo<bl<bh<=hi:self.cleanup.extend([(lo,bl,'','do_while_zero_prefix',80),(bh,end,'','do_while_zero_suffix',80)])
            if pk=='CompoundStmt' and k=='NullStmt':offer(n,'','empty_statement',75)
            if pk=='CompoundStmt' and k in ('CStyleCastExpr','ParenExpr','ImplicitCastExpr') and qtype(n)=='void':
                # Only integer literals / ordinary nonvolatile local parameter references and cast/parens.
                leaf=[x for x in v2.walk(n) if not x.get('inner')]
                allowed={'CStyleCastExpr','ParenExpr','ImplicitCastExpr','IntegerLiteral','CharacterLiteral','DeclRefExpr'}
                if all(x.get('kind') in allowed and 'volatile' not in qtype(x).split() for x in v2.walk(n)) and all(x.get('kind')!='DeclRefExpr' or x.get('referencedDecl',{}).get('id') in self.binding_nodes for x in leaf):offer(n,'','void_noop',90,True)
            if k in ('BinaryOperator','UnaryExprOrTypeTraitExpr') and safe_const(n):
                v=val(n);lit=literal(v,qtype(n))
                if lit is not None:offer(n,lit,'constant_fold',55)
            if k=='CStyleCastExpr' and len(ch)==1 and ch[0].get('kind')=='IntegerLiteral' and qtype(n)==qtype(ch[0])=='int':
                clo,chi=rng(ch[0]);offer(n,pp[clo:chi].decode(),'redundant_integer_cast',52)
            if k=='IntegerLiteral':
                lo,hi=rng(n);raw=pp[lo:hi];t=int_type(qtype(n))
                try:v=int(n['value'])
                except (ValueError,KeyError,TypeError):v=None
                if v is not None and 0<=v<1<<64 and t and re.fullmatch(rb'(?:0[xX][0-9a-fA-F]+|0[bB][01]+|[0-9]+)[uUlL]*',raw):
                    typ=normtype(t);suffix={'int':'','signed int':'','unsigned int':'U','unsigned':'U','long':'L','long int':'L','unsigned long':'UL','unsigned long int':'UL','long long':'LL','long long int':'LL','unsigned long long':'ULL','unsigned long long int':'ULL'}.get(typ)
                    # Decimal everywhere except actual bitwise mask/shift operands;
                    # always preserve compiler-resolved literal type via suffix.
                    mask=bool(p and p.get('kind') in ('BinaryOperator','UnaryOperator') and p.get('opcode') in ('&','|','^','~'))
                    if suffix is not None:
                        text=(hex(v) if mask and v>=16 else str(v))+suffix
                        if text.encode()!=raw:offer(n,text,'integer_literal_canonicalized',30)
            if k=='BinaryOperator' and n.get('opcode')=='!=' and len(ch)==2:
                # Direct condition x != 0 / x != NULL has the same truth value as
                # x for integer/pointer scalars. No expression with side effects is duplicated.
                ancestor=p
                while ancestor and ancestor.get('kind') in ('ParenExpr','ImplicitCastExpr'):ancestor=self.parent.get(id(ancestor))
                left,right=ch;lo,hi=rng(n);ll,lh=rng(left)
                def zero(z):
                    if z.get('kind') in ('ImplicitCastExpr','CStyleCastExpr','ParenExpr') and len(z.get('inner',[]))==1:return zero(z['inner'][0])
                    return z.get('kind')=='IntegerLiteral' and z.get('value')=='0'
                if ancestor and ancestor.get('kind') in ('IfStmt','WhileStmt') and ancestor.get('inner') and rng(ancestor['inner'][0])[0]<=lo<hi<=rng(ancestor['inner'][0])[1] and zero(right) and (int_type(qtype(left)) or '*' in qtype(left)) and lo==ll and lo<lh<hi:
                    self.cleanup.append((lh,hi,'','truthiness_compare_zero',45))
            if k=='ParenExpr' and len(ch)==1 and ch[0].get('kind') in ('ParenExpr','IntegerLiteral','DeclRefExpr','StringLiteral','CharacterLiteral','MemberExpr','ArraySubscriptExpr','CallExpr'):
                lo,hi=rng(n);cl,ce=rng(ch[0]);
                if pk not in ('UnaryExprOrTypeTraitExpr','TypeTraitExpr','GenericSelectionExpr','ChooseExpr') and pp[lo:lo+1]==b'(' and pp[hi-1:hi]==b')' and lo<cl<ce<hi:
                    # Preserve lexical token boundaries even when whitespace is absent.
                    self.cleanup.extend([(lo,lo+1,' ','redundant_paren',20),(hi-1,hi,' ','redundant_paren',20)])
            if k=='StringLiteral':
                lo,hi=rng(n);value=n.get('value','');raw=pp[lo:hi]
                if isinstance(value,str) and value.startswith('"') and value.endswith('"') and len(tokens(raw))>1 and all(t.startswith(b'"') for t in tokens(raw)):
                    offer(n,value,'string_concat',50)
                # Capture path strings are environment noise even if live; preserve in semantic view.
                # Canonical training policy will quarantine live paths rather than change runtime data.
                source=self.rec['source_path']
                if source in value or '/workspace_v31/work/' in value or re.search(r'/work/[^/]+/src/',value):self.env.append((lo,hi,value))
        # Do not blindly remove parentheses around function pointer declarators etc.
    def canonical_ops(self,level=3):
        chosen=[]
        for lo,hi,repl,kind,prio in sorted((z for z in self.cleanup if level==3 or (level==2 and z[3] in ('dead_if_false','void_noop','empty_statement','string_concat','integer_literal_canonicalized','constant_fold'))),key=lambda x:(-x[4],-(x[1]-x[0]),x[0])):
            if any(lo<b and a<hi for a,b,*_ in chosen):continue
            chosen.append((lo,hi,repl,kind,prio));self.quality[kind]+=1
        live=[v for lo,hi,v in self.env if not any(a<=lo and hi<=b and kind=='dead_if_false' for a,b,_,kind,_ in chosen)]
        self.details['live_environment_paths']=len(live)
        # Provenance only: portable diagnostic path, NOT a substitution into
        # executable source or data. A live __LINE__ may affect runtime behavior.
        self.details['environment_path_policy']='preserve_active_quarantine'
        self.details['environment_path_examples']=[{'original':v,'portable':re.sub(r'(?<=/work/)[^/]+/src/','<checkout>/',v)} for v in live[:8]]
        self.details['removed_environment_paths']=len(self.env)-len(live)
        envmac=self.details.get('environment_macros_reachable',[])
        # No macro expansion provenance was captured by V3.1. A reachable line-only
        # macro cannot safely be rewritten. Quarantine unresolved active sites.
        self.details['environment_macro_unresolved']=bool(envmac and (self.details.get('environment_macro_site_count',0)>self.details['removed_environment_paths'] or any(z in envmac for z in ('__COUNTER__','__INCLUDE_LEVEL__'))))
        return chosen
    def render(self,local,aliases,canonical=False,restore=False,ops=(),level=3):
        repl={**local,**aliases,('self',self.name):'func0'}
        replacements=[]
        for off,(length,key) in self.edits.items():
            if any(a<=off<b for a,b,*_ in ops):continue
            original=self.pp[off:off+length].decode()
            r=original if restore else key[1] if isinstance(key,tuple) and key[0]=='keep' else repl[key]
            if canonical and level>=1 and off in self.canonical_edits:
                z=self.canonical_edits[off]
                r=self.materialize_type(z,aliases,restore) if z['kind']=='declarator' else z['restored'] if restore else z['replacement'] if 'replacement' in z else z['prefix']+aliases[z['key']]
            if canonical and level>=1 and off in self.declarator_suffix:r+=self.materialize_type(self.declarator_suffix[off],aliases,restore)
            replacements.append((off,off+length,r))
        replacements.extend((lo,hi,r if r else ' ') for lo,hi,r,*_ in ops)
        pos=self.lo;out=[]
        for lo,hi,r in sorted(replacements):
            if lo<pos or hi>self.hi:reject('overlapping_canonical_edits')
            out.extend((self.pp[pos:lo],r.encode()));pos=hi
        out.append(self.pp[pos:self.hi]);joined=b''.join(out)
        # No edit may cause two neighboring lexical tokens to fuse or split.
        # This catches sizeofbuffer, ++/--, and identifier/punctuation joins.
        if tuple(t for piece in out for t in tokens(piece))!=tokens(joined):
            reject('token_boundary_mismatch','adjacent edit changed token boundaries','canonical_validation')
        return joined.decode().strip()+'\n'
    def binding_restore(self,local):
        # Original external/type names, renamed locals only, for V3.1 structural validation.
        pos=self.lo;out=[]
        for off,(n,k) in sorted(self.edits.items()):
            if isinstance(k,tuple):continue
            out.extend((self.pp[pos:off],local[k].encode()));pos=off+n
        out.append(self.pp[pos:self.hi]);return b''.join(out)
    def record32(self,local,aliases):
        return {'function':{self.name:'func0'},'bindings':[{**{k:v for k,v in x.items() if k not in ('id','offset')},'original':x['name'],'normalized':local[x['id']]} for x in self.bindings], 'labels':{x['name']:local[x['id']] for x in self.labels},'context_aliases':[{**self.meta[k],'normalized':aliases[k],'types':sorted(self.external[k])} for k in self.alias_keys]}

def local_match(a,b):
    """Conservative one-to-one alignment; exact names + scope/context first, then
    changed names with structural anchors. Parameters align by position when the
    arity is unchanged, including a qualifier change. Never renumber known insertions."""
    ma=v2.independent(a);mb={};used=set();matches=[];counter=C(x['kind'] for x in a.bindings+a.labels)
    aa=a.bindings+a.labels;bb=b.bindings+b.labels
    def scope(s,x):
        n=s.binding_nodes.get(x['id']);path=[]
        while n is not None:
            p=s.parent.get(id(n))
            if p is None:break
            if p.get('kind') in ('ForStmt','WhileStmt','IfStmt','DoStmt','SwitchStmt','CompoundStmt','CaseStmt','DefaultStmt'):
                children=p.get('inner',[]);i=next((i for i,c in enumerate(children) if c is n),-1)
                # CompoundStmt positions change when statements are inserted; only use depth.
                anchor=tuple(t.decode('utf-8','replace') for t in tokens(s.pp[rng(children[0])[0]:rng(children[0])[1]])) if p['kind']=='CaseStmt' and children else ()
                path.append((p['kind'],i if p['kind']!='CompoundStmt' else -1,anchor))
            n=p
        return tuple(reversed(path))
    def init_sig(s,x):
        n=s.binding_nodes.get(x['id'],{});cs=n.get('inner',[])
        if not cs:return None
        def shape(z):
            k=z.get('kind');d=z.get('referencedDecl',{});return (k,z.get('opcode'),z.get('value'),d.get('kind'),d.get('name') if d.get('kind')=='FunctionDecl' else None,tuple(shape(c) for c in z.get('inner',[])))
        return shape(cs[-1])
    def use_sig(s,x):
        counts=C()
        for n in s.nodes:
            if n.get('kind')!='DeclRefExpr' or n.get('referencedDecl',{}).get('id')!=x['id']:continue
            p=s.parent.get(id(n));path=[]
            for _ in range(5):
                if not p:break
                k=p.get('kind');
                if k not in ('ImplicitCastExpr','ParenExpr'):
                    path.append((k,p.get('opcode')))
                    if k in ('CallExpr','BinaryOperator','ReturnStmt','ArraySubscriptExpr','MemberExpr','UnaryOperator'):break
                p=s.parent.get(id(p))
            counts[tuple(path)]+=1
        return counts
    def bind(x,y,reason):
        used.add(x['id']);mb[y['id']]=ma[x['id']];matches.append({'kind':x['kind'],'before':x['name'],'after':y['name'],'normalized':ma[x['id']],'evidence':reason})
    # Token-aligned declarations in unchanged source spans are strong identity
    # anchors, including identical names in disjoint case/loop scopes.
    def indexed(s):
        ts=[t for t in v2.tokens(s.pp[s.lo:s.hi]) if not t.group().isspace() and not t.group().startswith((b'/*',b'//'))];return ts,{s.lo+t.start():i for i,t in enumerate(ts)}
    ta,oa=indexed(a);tb,ob=indexed(b)
    equal={}
    for i,j,n in difflib.SequenceMatcher(None,[t.group() for t in ta],[t.group() for t in tb],autojunk=False).get_matching_blocks():
        for d in range(n):equal[i+d]=j+d
    target_at={ob[y['offset']]:y for y in bb if y['offset'] in ob}
    for x in aa:
        i=oa.get(x['offset']);j=equal.get(i);y=target_at.get(j)
        if not y or y['id'] in mb or x['kind']!=y['kind'] or x['name']!=y['name'] or scope(a,x)!=scope(b,y):continue
        # Require the declaration's complete token span to be aligned, not merely
        # an occurrence of a repeated name chosen by SequenceMatcher.
        nx=a.binding_nodes.get(x['id']);ny=b.binding_nodes.get(y['id'])
        if not nx or not ny:continue
        lx,hx=rng(nx);ly,hy=rng(ny)
        if lx<0 or ly<0 or tokens(a.pp[lx:hx])!=tokens(b.pp[ly:hy]):continue
        bind(x,y,'unchanged_declaration_token_alignment')
    ga=collections.defaultdict(list);gb=collections.defaultdict(list)
    for x in aa:
        if x['id'] not in used:ga[x['kind'],x['name']].append(x)
    for y in bb:
        if y['id'] not in mb:gb[y['kind'],y['name']].append(y)
    for k,ys in gb.items():
        xs=ga.get(k,[])
        if len(xs)==len(ys)==1 and (xs[0]['kind'] in ('arg','label') or scope(a,xs[0])==scope(b,ys[0])):bind(xs[0],ys[0],'unique_same_name_scope_kind')
        elif xs and len(xs)==len(ys) and len(set(scope(a,x) for x in xs))==len(xs) and [scope(a,x) for x in xs]==[scope(b,y) for y in ys]:
            for x,y in zip(xs,ys):bind(x,y,'same_name_scope')
    pa=[x for x in aa if x['kind']=='arg'];pb=[y for y in bb if y['kind']=='arg']
    def compatible(x,y):
        # Ignore top-level const only for matching identity; retain all source qualifiers.
        tx=x.get('typeinfo',{});ty=y.get('typeinfo',{});return x['type']==y['type'] or (tx.get('kind')==ty.get('kind') and tx.get('size')==ty.get('size') and re.sub(r'\bconst\b\s*','',x['type']).strip()==re.sub(r'\bconst\b\s*','',y['type']).strip())
    if len(pa)==len(pb):
        for x,y in zip(pa,pb):
            if x['id'] not in used and y['id'] not in mb:
                if compatible(x,y):bind(x,y,'same_parameter_position_compatible_type')
                # Same arity + same ordinal, with noncrossing existing anchors.
                # Pointer type changes are common; preserve argument identity,
                # never change the actual declared type or merge with a local.
                elif x.get('typeinfo',{}).get('kind')==y.get('typeinfo',{}).get('kind')==101 and all(ma[p['id']]==mb[q['id']] for p,q in zip(pa,pb) if p['id'] in used and q['id'] in mb) and all((p['id'] in used)==(q['id'] in mb) for p,q in zip(pa,pb)):
                    bind(x,y,'same_parameter_position_pointer_type_change')
    else:
        # For insert/delete with simultaneous rename, use anchors and unique
        # compatible types/use roles within each monotone unmatched interval.
        for i,x in enumerate(pa):
            if x['id'] in used:continue
            left=[j for j,y in enumerate(pb) if y['id'] in mb and any(z['id'] in used and ma[z['id']]==mb[y['id']] for z in pa[:i])]
            right=[j for j,y in enumerate(pb) if y['id'] in mb and any(z['id'] in used and ma[z['id']]==mb[y['id']] for z in pa[i+1:])]
            lo=max(left,default=-1);hi=min(right,default=len(pb));cand=[y for y in pb[lo+1:hi] if y['id'] not in mb and compatible(x,y) and bool(use_sig(a,x)&use_sig(b,y))]
            if len(cand)==1 and sum(z['id'] not in used and compatible(z,cand[0]) and bool(use_sig(a,z)&use_sig(b,cand[0])) for z in pa)==1:bind(x,cand[0],'unique_compatible_parameter_between_anchors')
    # Match high confidence local rename using scope, exact canonical type, initializer
    # or use roles; require reciprocal unique best candidate, not name similarity alone.
    scores={};un_a=[x for x in aa if x['id'] not in used and x['kind'] in ('var','static')];un_b=[y for y in bb if y['id'] not in mb and y['kind'] in ('var','static')]
    for x in un_a:
        for y in un_b:
            if x['kind']!=y['kind'] or not compatible(x,y) or scope(a,x)!=scope(b,y):continue
            sa,sb=use_sig(a,x),use_sig(b,y);same_init=init_sig(a,x) is not None and init_sig(a,x)==init_sig(b,y)
            overlap=sum((sa&sb).values());union=sum((sa|sb).values());similar=overlap/union if union else 0
            if same_init and overlap or (overlap>=2 and similar>=.65):scores[x['id'],y['id']]=3*same_init+similar+min(overlap,4)*.2
    for x in un_a:
        cand=sorted([(s,y) for y in un_b if (s:=scores.get((x['id'],y['id']))) is not None],key=lambda z:z[0],reverse=True)
        if not cand or (len(cand)>1 and cand[0][0]-cand[1][0]<.35):continue
        s,y=cand[0];rev=sorted([v for (i,j),v in scores.items() if j==y['id']],reverse=True)
        if y['id'] not in mb and rev[0]==s and (len(rev)==1 or s-rev[1]>=.35):bind(x,y,'unique_scope_type_initializer_use_roles')
    # Remaining same-name declarations: require unique matching scope and
    # initializer, not global spelling uniqueness. CaseStmt anchors disambiguate
    # sibling switch arms; exact lexical anchors above handle repeated loops.
    for x in aa:
        if x['id'] in used or x['kind'] not in ('var','static'):continue
        ys=[y for y in bb if y['id'] not in mb and y['kind']==x['kind'] and y['name']==x['name'] and scope(a,x)==scope(b,y) and init_sig(a,x)==init_sig(b,y)]
        if len(ys)==1:
            y=ys[0];xs=[z for z in aa if z['id'] not in used and z['kind']==y['kind'] and z['name']==y['name'] and scope(a,z)==scope(b,y) and init_sig(a,z)==init_sig(b,y)]
            if len(xs)==1:bind(x,y,'unique_same_name_scope_initializer')
    for y in bb:
        if y['id'] not in mb:mb[y['id']]=y['kind']+str(counter[y['kind']]);counter[y['kind']]+=1
    # Audit aligned identifier tokens: unchanged declarations AND references must
    # keep the same identity. This is an observed alignment diagnostic, not a
    # ground-truth estimate. Avoid flagging deliberately changed bindings.
    unchanged_decl=0;unchanged_refs=0;examples=[];reference_kinds=C();ak={x['id']:x for x in aa};bk={y['id']:y for y in bb}
    adecl={x['offset']:x for x in aa};bdecl={y['offset']:y for y in bb}
    for i,j in equal.items():
        xoff=a.lo+ta[i].start();yoff=b.lo+tb[j].start();xe=a.edits.get(xoff);ye=b.edits.get(yoff)
        if not xe or not ye or xe[1] not in ma or ye[1] not in mb or ma[xe[1]]==mb[ye[1]]:continue
        if xoff in adecl and yoff in bdecl:
            x,y=adecl[xoff],bdecl[yoff];nx=a.binding_nodes.get(x['id']);ny=b.binding_nodes.get(y['id'])
            if not nx or not ny or scope(a,x)!=scope(b,y):continue
            lx,hx=rng(nx);ly,hy=rng(ny)
            if tokens(a.pp[lx:hx])!=tokens(b.pp[ly:hy]):continue
            unchanged_decl+=1
        else:
            unchanged_refs+=1
            xk=ak.get(xe[1],{}).get('kind');yk=bk.get(ye[1],{}).get('kind')
            category='parameter_to_local_alias_candidate' if xk=='arg' and yk in ('var','static') else 'binding_kind_changed' if xk!=yk else 'ambiguous_reference_alignment'
            reference_kinds[category]+=1
        if len(examples)<12:examples.append({'original':ta[i].group().decode(),'before':ma[xe[1]],'after':mb[ye[1]],'before_offset':xoff-a.lo,'after_offset':yoff-b.lo})
    a.details['local_alignment_audit']={'aligned_declaration_identity_conflicts':unchanged_decl,'aligned_reference_identity_conflicts':unchanged_refs,'reference_change_categories':dict(reference_kinds),'examples':examples}
    return ma,mb,matches

def aliases_pair(a,b,bmap,bcounters,visible_objects=()):
    # Global/source function aliases are assigned after binary-visible names. Source-only
    # identities are explicitly separate, so source names never determine the input IDs.
    aliases={};cs=C(bcounters);cs['func']=max(cs['func'],1);seen_names=set(bmap.values());info=[];semantic_matches=[]
    # Distinguish fields by owner. Stable member index across functions; on insertions
    # retain the before ordinal and allocate new index if necessary.
    fields=collections.defaultdict(dict);sidekeys=list(dict.fromkeys(a.alias_keys+b.alias_keys))
    for key in sidekeys:
        k,ident=key;m=a.meta.get(key,b.meta.get(key));name=m['original']
        if k=='field':
            owner=tuple(m['record']);used=fields[owner];n=m['ordinal'];base=n
            while n in used and used[n]!=ident:n+=1
            used[n]=ident;aliases[key]='field'+str(n)
        elif k in ('func','global') and name in bmap:aliases[key]=bmap[name]
        else:
            while f'{k}{cs[k]}' in seen_names:cs[k]+=1
            aliases[key]=f'{k}{cs[k]}';cs[k]+=1;seen_names.add(aliases[key])
    # Proof-limited external rename detection: only unique identical definitions, type,
    # linkage/storage, with both actual definitions available in captured translation units.
    def sig(m):
        return (m.get('kind'),m.get('definition_fingerprint'),m.get('canonical_type',{}).get('canonical'),m.get('linkage'),m.get('storage'))
    am=collections.defaultdict(list);bm=collections.defaultdict(list)
    for s,d,other in ((a,am,b),(b,bm,a)):
        for k,m in s.meta.items():
            if k[0] in ('global','func') and k not in other.meta and m.get('definition_fingerprint'):d[sig(m)].append(k)
    norm_aliases=aliases.copy()
    # A different symbol can have the same initializer/definition. Do not merge
    # if either spelling still occurs anywhere in the other captured TU.
    ids_a=v2.ids(a.pp) if am and bm else set();ids_b=v2.ids(b.pp) if am and bm else set()
    for sign,ka in am.items():
        kb=bm.get(sign,[])
        if len(ka)!=1 or len(kb)!=1:continue
        x,y=ka[0],kb[0];nx=a.meta[x]['original'];ny=b.meta[y]['original']
        if nx in ids_b or ny in ids_a:continue
        # Strong source match doesn't prove externally observable behavior; preserve
        # both visible symbol names in ASM canonical labels, record source identity separately.
        visible=(nx in bmap and ny in bmap and bmap[nx]!=bmap[ny]) or (x[0]=='global' and nx in visible_objects and ny in visible_objects and nx!=ny)
        if visible:
            semantic_matches.append({'kind':x[0],'before':nx,'after':ny,'status':'candidate_visible_symbol_conflict','evidence':'identical_definition_type_linkage'})
        else:
            # One visible symbol gets precedence over a source-only alias.
            chosen=bmap.get(nx,bmap.get(ny,aliases[x]));aliases[x]=aliases[y]=chosen;norm_aliases[x]=norm_aliases[y]=chosen
            semantic_matches.append({'kind':x[0],'before':nx,'after':ny,'status':'matched','normalized':chosen,'evidence':'unique_identical_definition_type_linkage'})
    return norm_aliases,aliases,semantic_matches

def format_code(s,cfg):
    if not cfg['formatter']:return s,'not_requested'
    last='fallback_unknown'
    for width in (100,0):
        try:
            style='{BasedOnStyle: LLVM, SortIncludes: false, BreakStringLiterals: false, ColumnLimit: '+str(width)+'}'
            z=old.invoke([cfg['formatter'],'--assume-filename=normalized.c','--style='+style],cfg,s.encode())
            if tokens(z)!=tokens(s.encode()):last='fallback_token_mismatch';continue
            return z.decode().strip()+'\n','formatted' if width else 'formatted_no_column_limit'
        except R as e:last='fallback_'+e.reason
    return s,last

def clean_blank(s):
    # Preserve strings, strip only whitespace-only lines (C preprocessing already removed directives).
    out='\n'.join(l.rstrip() for l in s.splitlines() if l.strip())+'\n'
    return out if tokens(out.encode())==tokens(s.encode()) else s

def validate_canonical(s,restored,cfg):
    pp=s.pp[:s.lo]+restored.encode()+s.pp[s.hi:]
    old.ast_function(pp,s.name,s.std,s.target,cfg,s.semantic_flags)
    if not cfg['verify_ir']:return 'syntax_checked'
    def compile(data):
        flags=[x for x in s.semantic_flags if not x.startswith('-g') and x not in ('-flto','-fno-lto')]
        argv=[cfg['clang'],'-target',s.target,'-x','cpp-output','-std='+s.std,*flags,'-g0','-S','-emit-llvm','-Wno-everything',*(['-Wno-error=implicit-function-declaration','-Wno-error=implicit-int'] if cfg.get('historical_implicit') else []),'-o','-','-']
        x=old.invoke(argv,cfg,data,reason='canonical_ir_compile_failed').decode()
        # Whole module equality is intentionally strict, not an equivalence proof.
        return '\n'.join(l for l in x.splitlines() if not l.startswith(('; ModuleID =','source_filename =')))
    if not hasattr(s,'baseline_ir'):s.baseline_ir=compile(s.pp)
    candidate=compile(pp)
    if s.baseline_ir!=candidate:
        d=list(difflib.unified_diff(s.baseline_ir.splitlines(),candidate.splitlines(),fromfile='original',tofile='restored',n=2))
        reject('canonical_ir_mismatch','\n'.join(d[:35]),stage='canonical_validation')
    return 'whole_module_ir_equal'

def binary_observability(a,b,aa,bb,row):
    # Named symbol/relocation and instruction evidence. Section-relative references
    # may refer to different data; equal normalized text is not proof of equivalence.
    if aa!=bb:
        # If the only visible difference is an unresolved section-relative data
        # address, this may be layout drift, not a target-function semantic edit.
        def without_unresolved(text):
            return '\n'.join(re.sub(r'(R_X86_64_[A-Z0-9_]+) (\.[^ +\-]+)(?:[+-](?:0x[0-9a-fA-F]+|\d+))?',r'\1 \2+<unresolved>',l) if 'reloc ' in l else l for l in text.splitlines())
        if (a.unresolved_data or b.unresolved_data) and without_unresolved(aa)==without_unresolved(bb):return 'unresolved_section_only_difference'
        return 'instruction_or_relocation_difference'
    if a.unresolved_data or b.unresolved_data:return 'identical_instructions_unresolved_section_data'
    return 'no_instruction_or_relocation_difference'

def ir_types(a,b,aliases):
    out={};ambig=set()
    for s in (a,b):
        for k,m in s.meta.items():
            if k[0]!='type' or m.get('category') not in ('struct','union'):continue
            tag=m.get('record_tag','')
            if not re.fullmatch(r'[A-Za-z_]\w*',tag):continue
            n=m['category']+'.'+tag;v=aliases[k]
            if n in out and out[n]!=v:ambig.add(n)
            out[n]=v
    return {k:v for k,v in out.items() if k not in ambig}

def layout_output(s,aliases):
    out=[]
    for i,(key,rec) in enumerate(s.semantic.records.items()):
        names={k[1][1]:v for k,v in aliases.items() if k[0]=='field' and k[1][0]==key}
        used=set(names.values());fields=[]
        for f in rec['fields']:
            n=f['name'];nm=names.get(n)
            if nm is None:
                j=f['ordinal']
                while 'field'+str(j) in used:j+=1
                nm='field'+str(j);used.add(nm)
            fields.append({**f,'normalized':nm,'used_in_fragment':n in names})
        out.append({**rec,'normalized_type':aliases.get(('type',key),'layout_only_type'+str(i)),'fields':fields})
    return out

def abi_layout_signature(s):
    return sorted([(list(k),r['category'],r['type']['size'],r['type']['align'],[(f['ordinal'],f['bit_offset'],f['bit_width'],f['type']['kind'],f['type']['size'],f['type']['align']) for f in r['fields']]) for k,r in s.semantic.records.items()],key=str)

def compare_layouts(a,b):
    """Compare observed record layouts on matching compiler identities. Ignore
    typedef/tag spelling in scalar ABI comparisons; record replacement remains
    visible via field type/size changes. No claim about unobserved definitions."""
    def signature(rec):
        def typ(t):return (t.get('kind'),t.get('size'),t.get('align'),t.get('canonical') if t.get('kind') not in (101,105,106) else None)
        return (rec['category'],rec['type']['size'],rec['type']['align'],tuple((f['ordinal'],f['bit_offset'],f['bit_width'],typ(f['type'])) for f in rec['fields']))
    before=a.semantic.records;after=b.semantic.records;changes=[]
    for k in sorted(before.keys() & after.keys(),key=str):
        x,y=before[k],after[k]
        if signature(x)==signature(y):continue
        # Local record definitions are part of target source, external layouts aren't.
        external=not (a.lo<=x.get('declaration_offset',-1)<a.hi and b.lo<=y.get('declaration_offset',-1)<b.hi)
        changes.append({'identity':list(k),'name':x['name'],'external':external,'before_size':x['type']['size'],'after_size':y['type']['size'],'before_align':x['type']['align'],'after_align':y['type']['align'],'before_fields':x['fields'],'after_fields':y['fields']})
    return {'changes':changes,'matched_records':len(before.keys() & after.keys()),'before_only_records':[list(k) for k in sorted(before.keys()-after.keys(),key=str)],'after_only_records':[list(k) for k in sorted(after.keys()-before.keys(),key=str)],'scope':'observed matching record identities; unmatched records are reported, not proven equivalent'}

def layout_impact(a,b,layouts):
    """Narrow proof for direct scalar field access through a record pointer.
    All more complex or unmatched cases are diagnostic/uncertain. No blanket
    clearance of layout changes based only on unchanged member offsets.
    """
    for change in layouts['changes']:
        if not change['external']:
            change['impact']='local_definition_change';continue
        name=change['name'];key=tuple(change['identity']);reasons=[]
        oldf,newf=change['before_fields'],change['after_fields']
        def sig(f):
            t=f['type'];return (f['name'],f['ordinal'],f['bit_offset'],f['bit_width'],t['canonical'],t['size'],t['align'])
        if not name or not oldf or len(newf)<len(oldf) or [sig(f) for f in oldf]!=[sig(f) for f in newf[:len(oldf)]]:reasons.append('existing_member_or_layout_changed')
        if change['before_align']!=change['after_align']:reasons.append('alignment_changed')
        existing_names={f['name'] for f in oldf}
        if any(m['original'] not in existing_names for side in (a,b) for k,m in side.meta.items() if k[0]=='field' and tuple(m['record'])==key):reasons.append('new_member_used_in_function')
        if change['before_size']>change['after_size']:reasons.append('size_decreased')
        for side in (a,b):
            # Intentionally narrow: no calls, casts, sizeof, array indexing,
            # address taking, asm or aggregate value operations anywhere in target.
            forbidden={'CallExpr','UnaryExprOrTypeTraitExpr','ArraySubscriptExpr','CStyleCastExpr','CompoundLiteralExpr','InitListExpr','GCCAsmStmt','MSAsmStmt','GenericSelectionExpr','OffsetOfExpr'}
            if any(n.get('kind') in forbidden or (n.get('kind')=='UnaryOperator' and n.get('opcode') in ('&','*','++','--')) for n in side.nodes):reasons.append(side.side+':complex_use')
            pat=r'\b'+re.escape(name)+r'\b';binding_ids=set()
            for n in side.nodes:
                typ=qtype(n);k=n.get('kind')
                if re.search(pat,typ) and k not in ('FunctionDecl','TypedefDecl'):
                    if k in ('ParmVarDecl','VarDecl') and re.fullmatch(r'(?:const |volatile )*(?:struct |union )?'+re.escape(name)+r'\s*\*(?:\s*(?:const|volatile|restrict))*',typ.strip()):
                        if k!='ParmVarDecl':reasons.append(side.side+':non_parameter_pointer')
                        binding_ids.add(n['id'])
                    elif k=='DeclRefExpr' or k in ('ImplicitCastExpr','ParenExpr'):
                        pass
                    else:reasons.append(side.side+':by_value_or_other_record_use')
            if not binding_ids:reasons.append(side.side+':no_proven_pointer_parameter')
            for n in side.nodes:
                if n.get('kind')!='DeclRefExpr' or n.get('referencedDecl',{}).get('id') not in binding_ids:continue
                p=side.parent.get(id(n))
                while p and p.get('kind') in ('ImplicitCastExpr','ParenExpr'):p=side.parent.get(id(p))
                if not p or p.get('kind')!='MemberExpr' or not p.get('isArrow') or not re.search(r'^(?:const |volatile )*(?:unsigned |signed )?(?:char|short|int|long|float|double|_Bool)(?: int| long)?$',qtype(p).strip()):reasons.append(side.side+':pointer_escapes_or_non_scalar_member')
            # Every other matching record may contain this one by value. Never
            # clear a nested layout change without examining its users.
            for rk,rec in side.semantic.records.items():
                if rk!=key and any(re.search(pat,f['type']['canonical']) and '*' not in f['type']['canonical'] for f in rec['fields']):reasons.append(side.side+':nested_record_dependency')
        change['impact']='layout_change_irrelevant_proven_subset' if not reasons else 'layout_change_uncertain_or_relevant'
        change['impact_reasons']=sorted(set(reasons))
    return layouts


def hidden_symbol_analysis(a,b,ca,bmap,ba,bb,x,y):
    """Classify changed source-only identities, separate function agreement from
    data visibility. Evidence is diagnostic; no AST-derived input symbol IDs."""
    ev=[fo.evidence(z) for z in (ba,bb)];visible_objects=set().union(*(set(e['raw_visible_objects']) for e in ev));resolved_objects=set().union(*(set(e['resolved_objects']) for e in ev));initializer=set().union(*(set(e['initializer_only_functions']) for e in ev))
    ambiguous=set().union(*(set(e['ambiguous_references']) for e in ev));ta=tokens(x.encode());tb=tokens(y.encode());counts_a=C(ta);counts_b=C(tb);changed_tokens=set()
    for op,i,j,k,l in difflib.SequenceMatcher(None,ta,tb,autojunk=False).get_opcodes():
        if op!='equal':changed_tokens.update(ta[i:j]);changed_tokens.update(tb[k:l])
    out=[];seen=set()
    for side in (a,b):
        for k,m in side.meta.items():
            if k[0] not in ('func','global'):continue
            n=m['original'];alias=ca[k];key=(k[0],n,alias)
            if key in seen:continue
            seen.add(key)
            if k[0]=='func' and n in bmap:continue
            if k[0]=='global' and n in bmap:continue
            if k[0]=='global' and n in (visible_objects|ambiguous):category='raw_visible_global_not_renamed'
            elif k[0]=='global' and n in resolved_objects:category='resolved_global_not_named_in_input'
            elif k[0]=='global':category='source_only_global'
            elif n in initializer:category='initializer_function_not_in_input'
            elif n in ambiguous:category='ambiguous_function_reference'
            elif any(z.sym.get(n,{}).get('defined') for z in (ba,bb)):category='defined_but_not_code_visible_function'
            else:category='source_only_function_unknown_inline_or_eliminated'
            out.append({'kind':k[0],'original':n,'alias':alias,'category':category,'changed_occurrence_count':counts_a[alias.encode()]!=counts_b[alias.encode()], 'changed_token_alignment':alias.encode() in changed_tokens, 'changed':counts_a[alias.encode()]!=counts_b[alias.encode()] or alias.encode() in changed_tokens})
    return out


def classify_source(row):
    vals=[str(row.get(k,'')) for k in ('file_before','file_after')];paths=[v.lower().replace('\\','/') for v in vals if v]
    if not paths:return 'unknown'
    if any(re.search(r'(^|/)(tests?|testdata|testing|fuzz(?:ers|ing)?|benchmarks?|examples?|samples?)(/|$)',p) or re.search(r'(^|/)(?:test[_-]|fuzz[_-]|fuzzer\.|[^/]+_test\.)',p) for p in paths):return 'test_example_or_benchmark_candidate'
    return 'other_source_path'


def dependency_analysis(a,b,ba,bb):
    """Observed dependency changes, not a proof of full transitive equivalence."""
    changes=[];data_changes=[]
    for k in sorted(a.meta.keys() & b.meta.keys(),key=str):
        if k[0] not in ('func','global'):continue
        x,y=a.meta[k],b.meta[k];fx=x.get('definition_fingerprint');fy=y.get('definition_fingerprint')
        if fx and fy and fx!=fy:changes.append({'kind':k[0],'name':x['original'],'before_definition_hash':fx,'after_definition_hash':fy})
    def data_by_name(side):
        out={}
        for d in side.data_refs:
            if d['symbol'] and d['kind']=='object_initializer' and not any(r['symbol_type']=='SECTION' for r in d['initializer_relocations']):
                out[d['symbol']]=(d['size'],d['sha256'],stable_json(d['initializer_relocations']))
        return out
    da,db=data_by_name(ba),data_by_name(bb)
    ext={m['original'] for k,m in a.meta.items() if k[0]=='global' and k in b.meta}
    for n in sorted(da.keys() & db.keys() & ext):
        if da[n]!=db[n]:data_changes.append({'name':n,'before_size':da[n][0],'after_size':db[n][0],'before_sha256':da[n][1],'after_sha256':db[n][1],'initializer_relocations_changed':da[n][2]!=db[n][2]})
    return {'external_definition_fingerprint_changes':changes,'external_data_initializer_changes':data_changes,'scope':'same-name directly referenced external definitions/ELF objects only; source fingerprint differences may be nonsemantic'}

def normalize(row,cfg):
    a=b=None
    try:
        # Disassembly is computed from the original ELF artifacts, not target source/IR.
        try:
            ba=binary.Binary(row,'before',cfg);bb=binary.Binary(row,'after',cfg)
            function_mode=cfg.get('assembly_mode','function-only')=='function-only'
            bmap,kinds,counters=(fo.pair if function_mode else binary.pair)(ba,bb,cfg['allow_stdlib'])
            if cfg.get('symbol_mode')=='pair-shared' and cfg.get('shared_map') is None:reject('pair_shared_evidence_incomplete',stage='binary')
            if cfg.get('shared_map') is not None:
                bmap,kinds,counters=cfg['shared_map'];counters=C(counters)
                if not (set(fo.evidence(ba)['refs']+fo.evidence(bb)['refs']) if function_mode else set(ba.refs+bb.refs))<=set(bmap):reject('pair_shared_evidence_incomplete',stage='binary')
            if function_mode:
                if cfg.get('assembly_format'):
                    from patchdec_pipeline.assembly_upgrade import render_views
                    raw_asm_a,raw_asm_b,asm_a,asm_b,projection,obs,obs_detail=render_views(ba,bb,bmap)
                else:
                    asm_a,qa=fo.render(ba,bmap);asm_b,qb=fo.render(bb,bmap)
                    obs,obs_detail=fo.observability(ba,bb);projection={'before':qa,'after':qb}
                    raw_asm_a=row.get('assembly_raw_before','');raw_asm_b=row.get('assembly_raw_after','')
                block_alignment=None
            else:
                asm_a,asm_b,block_alignment=binary.render_pair(ba,bb,bmap);obs=binary_observability(ba,bb,asm_a,asm_b,row);obs_detail={'scope':'full-semantic rendering comparison'};projection={} 
            # Existing raw assembly text remains untouched in the original fields.
            if not asm_a or not asm_b:reject('empty_binary_projection',stage='binary')
        except (ValueError,OSError,KeyError,subprocess.TimeoutExpired,struct.error) as e:
            reject('binary_normalization_failed',e,'binary')
        # Historical implicit declarations only under IR checking. Preserve the
        # compiler's inferred signature rather than inserting invented headers.
        cfg['_assembly_metrics']={'assembly_processing_success':True,'data_references_resolved':sum(z.get('data_references_resolved',0) for z in projection.values())}
        a=Side(row,'before',cfg);b=Side(row,'after',cfg)
        ma,mb,local_matches=local_match(a,b);sa,ca,external_matches=aliases_pair(a,b,bmap,counters,set(ba.used)|set(bb.used))
        a.validate(a.binding_restore(ma),ma);b.validate(b.binding_restore(mb),mb)
        na=a.render(ma,sa);nb=b.render(mb,sa)
        # Paired fallback: both sides use the same policy, otherwise cleanup itself
        # can manufacture changes. Rejected attempts are preserved for diagnostics.
        attempts=[];base_quality=[a.quality.copy(),b.quality.copy()]
        for level in (3,2,1,0):
            for side,base in zip((a,b),base_quality):
                side.quality=base.copy()
                if level==0:
                    for kind in ('record_typedef_resolved','scalar_typedef_expanded','pointer_typedef_expanded','complex_declarator_expanded','enum_resolved'):
                        side.quality.pop(kind,None)
            oa=a.canonical_ops(level);ob=b.canonical_ops(level)
            checking='render'
            try:
                ra=a.render(ma,ca,True,True,oa,level);rb=b.render(mb,ca,True,True,ob,level)
                checking='before';va=validate_canonical(a,ra,cfg);checking='after';vb=validate_canonical(b,rb,cfg)
                x=a.render(ma,ca,True,False,oa,level);y=b.render(mb,ca,True,False,ob,level)
                break
            except R as e:
                attempts.append({'level':level,'side':checking,'reason':e.reason,'stage':e.stage,'detail':e.detail,'operations':dict(C(z[3] for z in oa+ob))})
                if level==0:reject(e.reason,json.dumps(attempts,ensure_ascii=False),e.stage)
        cfg['_source_verified']=True
        # Audit lexing: the restored expression and its anonymous projection
        # have the same non-identifier tokens except explicitly typed edits.
        # Reconstructability is checked by diff() below; formatting checks tokens.
        na,fa=format_code(na,cfg);nb,fb=format_code(nb,cfg);x,fx=format_code(x,cfg);y,fy=format_code(y,cfg)
        x,y=clean_blank(x),clean_blank(y)
        np,np_details=source_diff_details(na,nb, cfg.get('source_diff_mode','ast'));cp,cp_details=source_diff_details(x,y, cfg.get('source_diff_mode','ast'));q=a.quality+b.quality;layouts=layout_impact(a,b,compare_layouts(a,b));dependencies=dependency_analysis(a,b,ba,bb)
        if tokens(x.encode())==tokens(y.encode()):
            reject('context_only_change' if obs=='instruction_or_relocation_difference' else 'empty_after_canonicalization',stable_json({'binary_observability':obs,'layout_analysis':layouts,'dependency_analysis':dependencies})[:8000],stage='nonempty_patch')
        # Do not treat pretty printing as successful if the formatter was requested but failed.
        flags=[]
        if not cfg['verify_ir']:flags.append('ir_verification_not_requested')
        if any(z.quality['unresolved_branch_targets'] for z in (ba,bb)):flags.append('binary_unresolved_direct_branch')
        if function_mode and any(fo.unresolved_direct_relocation(z) for z in (ba,bb)):flags.append('binary_unresolved_direct_function_relocation')
        if len(set(bmap.values()))!=len(bmap):reject('binary_symbol_mapping_collision',stage='binary')
        if any(z.quality['negative_relative_relocation'] or z.quality['relocation_out_of_function'] or not z.quality['instruction_bytes_verified'] for z in (ba,bb)):reject('binary_boundary_validation_failed',stage='binary')
        if any(z['external'] and z.get('impact')!='layout_change_irrelevant_proven_subset' for z in layouts['changes']):flags.append('external_record_layout_change')
        if dependencies['external_data_initializer_changes']:
            visible=False
            if cfg.get('assembly_format'):
                from patchdec_pipeline.assembly_upgrade import visible_initializer_changes
                visible=visible_initializer_changes(dependencies['external_data_initializer_changes'],projection)
            if not visible:flags.append('external_data_initializer_change')
        if a.details['local_alignment_audit']['aligned_declaration_identity_conflicts']:flags.append('unchanged_declaration_identity_conflict')
        if any(z.startswith('fallback') for z in (fa,fb,fx,fy)):flags.append('formatter_fallback')
        if a.details['live_environment_paths'] or b.details['live_environment_paths']:flags.append('live_environment_path')
        if a.details['environment_macro_unresolved'] or b.details['environment_macro_unresolved']:flags.append('environment_macro_reachable_unresolved')
        if any(s.details.get('volatile_macro_reachable') for s in (a,b)):flags.append('volatile_macro_reachable')
        if any(s.quality.get('predefined_function_literal_preserved') for s in (a,b)):flags.append('predefined_function_literal')
        # Different input-visible symbols are legitimate distinct targets. Do not
        # conflate them; keep candidate evidence and actual call/data difference.
        for match in external_matches:
            if match['status']=='candidate_visible_symbol_conflict':
                q['external_rename_visible_distinct_preserved']+=1
                match['policy']='distinct_binary_visible_aliases_preserved'
                # Additional positive evidence only; equal initializers alone
                # never establish identity of mutable objects.
                da={d['sha256'] for d in ba.data_refs if d['symbol']==match['before']}
                dbs={d['sha256'] for d in bb.data_refs if d['symbol']==match['after']}
                if da and da==dbs:match['equal_resolved_elf_initializer_evidence']=True
        if obs!='instruction_or_relocation_difference':flags.append(obs)
        if asm_a==asm_b:flags.append('identical_model_input_sides')
        # Input-visible aliases must remain identical on the source side. Names only
        # available from source are never inserted into assembly.
        smap={**bmap};agreement_conflicts=[];visible_source_refs=set()
        for s in (a,b):
            for k,m in s.meta.items():
                if k[0] not in ('func','global'):continue
                if m['original'] in bmap:
                    visible_source_refs.add(m['original'])
                    if ca[k]!=bmap[m['original']]:agreement_conflicts.append(m['original'])
                elif m['original'] not in smap:smap[m['original']]=ca[k]
            for _,key in s.edits.values():
                if isinstance(key,tuple) and key[0]=='keep' and key[1] in bmap:
                    visible_source_refs.add(key[1])
                    if bmap[key[1]]!=key[1]:agreement_conflicts.append(key[1])
        if agreement_conflicts:flags.append('source_binary_symbol_mapping_conflict')
        # Source-only identities are never inserted into binary input. A changed
        # hidden identity is an ambiguous source label; keep as isolated evidence.
        hidden_aliases={smap[n] for n in smap.keys()-bmap.keys()}-set(bmap.values())
        changed_hidden=sorted(hidden_aliases & (v2.ids('\n'.join(l[1:] for l in cp.splitlines() if l.startswith(('+','-'))).encode())))
        changed_hidden=sorted(n for n in changed_hidden if C(tokens(x.encode()))[n.encode()]!=C(tokens(y.encode()))[n.encode()])
        symbol_analysis=hidden_symbol_analysis(a,b,ca,bmap,ba,bb,x,y)
        if function_mode:
            # Globals deliberately are not renamed in ASM. Raw visible globals
            # are not source-only just because they are excluded from function map.
            changed_hidden=sorted({z['alias'] for z in symbol_analysis if z['changed'] and z['category']!='raw_visible_global_not_renamed'})
            if any(z['changed'] and z['kind']=='func' for z in symbol_analysis):flags.append('changed_source_only_function')
            if any(z['changed'] and z['kind']=='global' and z['category']!='raw_visible_global_not_renamed' for z in symbol_analysis):flags.append('changed_unresolved_global')
        elif changed_hidden:flags.append('changed_source_only_symbol')
        shared={};icc=C();tm=ir_types(a,b,ca)
        ia=binary.ir_normalize(row['llvm_ir_before'],smap,tm,shared,icc);ib=binary.ir_normalize(row['llvm_ir_after'],smap,tm,shared,icc)
        # aliases_pair returns semantic and canonical mappings; neutral mapping
        # is for diagnostics only, never fed to the input model.
        _,neutral,_=aliases_pair(a,b,{},C({'func':1}))
        neutral_a=a.render(ma,neutral,True,False,oa,level);neutral_b=b.render(mb,neutral,True,False,ob,level)
        neutral_hash=h(b'\x00'.join([b' '.join(tokens(neutral_a.encode())),b' '.join(tokens(neutral_b.encode()))]))
        rawdiff,rawdiff_details=source_diff_details(row['source_before'].strip()+'\n',row['source_after'].strip()+'\n',cfg.get('source_diff_mode','ast'))
        quality={'source_diff':{'raw':rawdiff_details,'normalized':np_details,'canonical':cp_details},'fallback_level':level,'fallback_attempts':attempts,'symbol_mode':cfg.get('symbol_mode','variant-local'),'flags':flags,'training_eligible':not flags,'counts':dict(q),'format_status':{'normalized_before':fa,'normalized_after':fb,'canonical_before':fx,'canonical_after':fy},'ast_binding_validation':'passed','canonical_validation':{'before':va,'after':vb},'binary_observability':obs,'binary_visible_symbols':len(bmap)-1,'binary_unresolved_section_refs':len(ba.unresolved_data)+len(bb.unresolved_data),'binary_resolved_data_refs':len(ba.data_refs)+len(bb.data_refs),'source_only_symbols':len({z['original'] for z in symbol_analysis if z['category']!='raw_visible_global_not_renamed'}),'source_only_symbol_names_unobservable':sorted({z['original'] for z in symbol_analysis if z['category']!='raw_visible_global_not_renamed'}),'raw_changed_lines':change_count(rawdiff),'normalized_changed_lines':change_count(np),'canonical_changed_lines':change_count(cp),'normalized_tokens':len(tokens(np.encode())),'canonical_tokens':len(tokens(cp.encode())),'before':a.details,'after':b.details,'local_renames_matched':sum(m['before']!=m['after'] for m in local_matches),'local_identities_matched':len(local_matches),'before_local_identities':len(a.bindings)+len(a.labels),'after_local_identities':len(b.bindings)+len(b.labels),'external_renames_matched':sum(m['status']=='matched' for m in external_matches),'unresolved_complex_type_uses':q['complex_typedef_preserved']}
        quality.update({'binary_validation':{'before':ba.quality,'after':bb.quality,**({'block_alignment':block_alignment} if block_alignment is not None else {}),'projection':projection,'symbol_mapping_collision':0,'binary_observability_rechecked':True,'source_binary_symbol_agreement':{'visible_source_symbols':len(visible_source_refs),'conflicts':sorted(set(agreement_conflicts)),'changed_source_only_aliases':changed_hidden}},'local_alignment_audit':a.details['local_alignment_audit'],'patch_context_class':'mixed_context_change' if any(z['external'] for z in layouts['changes']) and (dependencies['external_definition_fingerprint_changes'] or dependencies['external_data_initializer_changes']) else 'mixed_external_record_layout_change' if any(z['external'] for z in layouts['changes']) else 'external_dependency_change_candidate' if dependencies['external_definition_fingerprint_changes'] or dependencies['external_data_initializer_changes'] else 'function_local_with_local_record_change' if layouts['changes'] else 'function_local_or_unresolved_context','layout_analysis':layouts,'dependency_analysis':dependencies,'source_symbol_analysis':symbol_analysis,'source_path_class':classify_source(row),'binary_observability_evidence':obs_detail,'assembly_mode':cfg.get('assembly_mode','function-only')})
        extra_binary={}
        if cfg.get('assembly_format'):
            from patchdec_assembly import ASSEMBLY_PROTOCOL,serialize_side
            quality.update(assembly_protocol=ASSEMBLY_PROTOCOL,assembly_format=cfg['assembly_format'],assembly_data_mode=cfg['assembly_data_mode'],
                           binary_resolved_data_refs=sum(z.get('data_references_resolved',0) for z in projection.values()))
            extra_binary={'assembly_protocol':ASSEMBLY_PROTOCOL,'assembly_raw_before':raw_asm_a,'assembly_raw_after':raw_asm_b,
                          'assembly_records':{'before':serialize_side(ba),'after':serialize_side(bb)}}
        return {**extra_binary,'ok':True,'normalization_tier':'semantic_canonical','source_normalized_before':na,'source_normalized_after':nb,'source_normalized_diff':np,'source_canonical_before':x,'source_canonical_after':y,'source_canonical_diff':cp,'assembly_normalized_before':asm_a,'assembly_normalized_after':asm_b,'function_symbol_mapping':{n:v for n,v in bmap.items() if n==ba.target or kinds.get(n)=='func'},'llvm_ir_normalized_before':ia,'llvm_ir_normalized_after':ib,'llvm_ir_normalized_diff':diff(ia,ib),'identifier_mapping':{'before':a.record32(ma,ca),'after':b.record32(mb,ca),'local_matches':local_matches,'external_matches':external_matches},'type_mapping':{s.side:[{**m,'normalized':ca[k]} for k,m in s.meta.items() if k[0]=='type'] for s in (a,b)},'constant_mapping':{s.side:[{**m,'normalized':ca[k]} for k,m in s.meta.items() if k[0]=='const'] for s in (a,b)},'record_layout':{s.side:layout_output(s,ca) for s in (a,b)},'binary_symbol_mapping':{'symbols':bmap,'kinds':kinds,'allocation':cfg.get('symbol_mode','variant-local')+'; ELF only; source-independent','source_only':sorted({z['original'] for z in symbol_analysis if z['category']!='raw_visible_global_not_renamed'}), 'projection_mode':cfg.get('assembly_mode','function-only'),'object_sha256':{'before':ba.object_sha256,'after':bb.object_sha256},'resolved_data':{'before':ba.data_refs,'after':bb.data_refs},'unresolved_data':{'before':ba.unresolved_data,'after':bb.unresolved_data}},'ir_symbol_mapping':{'auxiliary_only':True,'ir_only':shared,'type_mapping':tm},'normalization_context_used':{'before':a.provenance,'after':b.provenance},'normalization_quality':quality,'normalization_compiler_checked':True,'normalization_standalone':False,'normalization_validation_scope':'restored_context_binding_and_canonical_'+va,'normalized_changed_lines':change_count(np),'canonical_changed_lines':change_count(cp),'canonical_identity_pair_hash':neutral_hash,'canonical_restored_pair_hash':h(b'\x00'.join([b' '.join(tokens(ra.encode())),b' '.join(tokens(rb.encode()))])),'preprocessed_pair_hash':h(b'\x00'.join([b' '.join(tokens(a.pp[a.lo:a.hi])),b' '.join(tokens(b.pp[b.lo:b.hi]))])),'observed_layout_pair_hash':h(stable_json([abi_layout_signature(a),abi_layout_signature(b)]).encode())}
    finally:
        if a:a.close()
        if b:b.close()

def recover(task):
    try:
        from patchdec_pipeline.resources import resource_slot
    except ImportError:
        resource_slot=lambda _:contextlib.nullcontext()
    with resource_slot('normalize'):
        return _recover(task)


def _recover(task):
    sid,row,cfg=task
    try:
        result=normalize(row,cfg);result['stage_metrics']={**cfg.get('_assembly_metrics',{}),'source_normalization_success':cfg.get('_source_verified',False)}
        return sid,result
    except R as e:return sid,{'ok':False,'reason':e.reason,'stage':e.stage,'detail':e.detail,'stage_metrics':{**cfg.get('_assembly_metrics',{}),'source_normalization_success':cfg.get('_source_verified',False)}}
    except (OSError,UnicodeError,ValueError,KeyError,RecursionError,AssertionError,TypeError,IndexError) as e:return sid,{'ok':False,'reason':'processing_error','detail':repr(e)[:1800],'stage_metrics':{**cfg.get('_assembly_metrics',{}),'source_normalization_success':cfg.get('_source_verified',False)}}

# Optional structured progress for the batched runner; standalone usage stays supported.
try:
    from patchdec_pipeline.progress import emit as progress
except ImportError:
    def progress(*args, **kwargs): pass

# Stats and export use a separate immutable input snapshot and SQLite cache.
def stats(args):
    paths=v2.input_paths(args.inputs);snap=v2.snapshot(paths);digests={str(x):capture.file_sha(x) for x in paths}
    clang=shutil.which(args.clang);fmt=shutil.which(args.clang_format) if args.clang_format else None;objdump=shutil.which(args.objdump);readelf=shutil.which(args.readelf)
    if not clang or not objdump or not readelf or (args.clang_format and not fmt):raise RuntimeError('Required compiler/formatter/binutils not found')
    version=subprocess.check_output([clang,'--version'],text=True).splitlines()[0];major=int(re.search(r'clang version (\d+)',version)[1]);
    if major!=18:raise RuntimeError('Clang 18 is required for the new assembly protocol')
    lib=sem.api(args.libclang,major);print('Compiler:',version,'; libclang:',lib.version,flush=True)
    cfg={'clang':clang,'clang_version':version,'major':major,'libclang':args.libclang,'formatter':fmt,'objdump':objdump,'readelf':readelf,'timeout':args.timeout,'max_bytes':args.max_mb*1024*1024,'allow_stdlib':args.allow_stdlib,'allow_volatile':args.allow_volatile_macros,'verify_ir':args.verify_ir,'historical_implicit':args.verify_ir,'source_diff_mode':args.source_diff_mode,'source_diff_version':SOURCE_DIFF_VERSION,'source_diff_parser_versions':source_diff_parser_versions(),'symbol_mode':args.symbol_mode,'assembly_mode':args.assembly_mode,'assembly_format':args.assembly_format,'assembly_data_mode':args.assembly_data_mode,'store':str(Path(args.context_store).resolve()),'v2':{'units':{'root':os.getcwd(),'maps':[]}}}
    cfg['source_diff_code_sha256']=h((Path(__file__).resolve().parents[2]/'patchdec_pipeline'/'source_diff.py').read_bytes())
    cfg['code_fingerprint']=h(b''.join(Path(__file__).with_name(x).read_bytes() for x in ('filter_normalize_patchdec_v3_2_3.py','semantic32.py','binary32.py','function_only.py','filter_normalize_patchdec_v3_1.py','filter_normalize_patchdec_v2.py','patchdec_context_v31.py')))
    from patchdec_assembly import ASSEMBLY_PROTOCOL
    asmroot=Path(__file__).resolve().parents[2]/'patchdec_assembly'
    cfg['assembly_protocol']=ASSEMBLY_PROTOCOL
    cfg['assembly_code_sha256']=h(b''.join(p.read_bytes() for p in sorted(asmroot.glob('*.py'))))
    cfg['libclang_version']=lib.version
    selection={'projects':args.projects,'limit_pairs':args.limit_pairs}
    run_signature={'version':VERSION,'inputs':snap,'input_digests':digests,'options':cfg,'selection':selection}
    cache=Path(args.cache).resolve();cache.parent.mkdir(parents=True,exist_ok=True)
    if cache.exists():
        if not args.resume:raise FileExistsError(cache)
        # A crash after publishing the immutable cache but before its report or
        # coordinator checkpoint is recoverable without repeating AST analysis.
        finished=old.readonly(cache)
        try:
            if v2.get_meta(finished,'run_signature')!=run_signature:
                raise ValueError('completed cache config/input fingerprint mismatch')
            report=v2.get_meta(finished,'report')
            if not report or report.get('version')!=VERSION:
                raise ValueError('completed normalization cache lacks final report')
            Path(str(cache)+'.report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
            print('Resumed completed normalization cache:',cache,flush=True)
            return
        finally:finished.close()
    tmp=Path(str(cache)+'.tmp');resuming=tmp.exists()
    if resuming and not args.resume:raise FileExistsError(str(tmp)+' (use --resume for an interrupted matching run)')
    if not resuming:
        fd=os.open(tmp,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    db=sqlite3.connect(tmp)
    if not resuming:
        db.executescript('CREATE TABLE result(sample_id TEXT PRIMARY KEY,pair_key TEXT,project TEXT,opt TEXT,split TEXT,payload TEXT NOT NULL); CREATE INDEX result_pair ON result(pair_key); CREATE TABLE pair_quality(pair_key TEXT PRIMARY KEY,status TEXT,detail TEXT); CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT NOT NULL); CREATE TABLE input_conflict(sample_id TEXT PRIMARY KEY,reason TEXT); CREATE TABLE input_signature(sample_id TEXT PRIMARY KEY,input_hash TEXT,label_hash TEXT,split TEXT); CREATE INDEX signature_hash ON input_signature(input_hash); CREATE TABLE source_signature(sample_id TEXT PRIMARY KEY,payload_hash TEXT NOT NULL);')
        v2.put_meta(db,'run_signature',run_signature);db.commit()
    elif v2.get_meta(db,'run_signature')!=run_signature:
        db.close();raise ValueError('interrupted cache config/input fingerprint mismatch')
    seen=set();total=0;reuse_counts=C()
    def tasks():
        for key,split,r in v2.rows(paths):
            if args.projects and r['project'] not in args.projects:continue
            if key not in seen:
                if args.limit_pairs and len(seen)>=args.limit_pairs:continue
                seen.add(key)
            yield key,split,r
    source_cache=None
    if args.reuse_cache:
        source_cache=old.readonly(args.reuse_cache);prior=v2.get_meta(source_cache,'report')
        if not prior or any(prior.get(k)!=run_signature[k] for k in ('version','options','selection')):
            raise ValueError('reuse requires the same version, selection and semantic options')
        if any(not Path(p).is_file() or capture.file_sha(p)!=digest for p,digest in prior.get('input_digests',{}).items()):
            raise ValueError('reuse source input snapshot changed')
        source_has_signatures=bool(source_cache.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='source_signature'").fetchone())
    shared_maps={}
    if args.symbol_mode=='pair-shared':
        # First pass: gather only ELF symbol evidence. Source text is never used
        # to choose names. All selected variants are included, not just successes.
        evidence=collections.defaultdict(list);incomplete=set()
        for key,split,r in tasks():
            try:evidence[key].extend([(fo.evidence if args.assembly_mode=='function-only' else binary.symbol_evidence)(binary.Binary(r,z,cfg)) for z in SIDES])
            except (ValueError,OSError,KeyError,subprocess.TimeoutExpired,struct.error):incomplete.add(key)
        for k,v in evidence.items():
            if k in incomplete:continue
            try:shared_maps[k]=fo.allocate(v,cfg['allow_stdlib'],shared=True) if args.assembly_mode=='function-only' else binary.shared_pair(v,cfg['allow_stdlib'])
            except ValueError:incomplete.add(k)
        seen.clear()
    expected=sum(1 for _ in tasks()); seen.clear(); progress('normalize',0,expected)
    try:
        with (concurrent.futures.ProcessPoolExecutor(max_workers=args.jobs,mp_context=__import__('multiprocessing').get_context('spawn')) if args.jobs>1 else contextlib.nullcontext(None)) as pool:
            for batch in v2.chunks(tasks(),max(8,args.jobs*2)):
                pending=[];cached={}
                for key,split,r in batch:
                    sid=r['sample_id'];hit=db.execute('SELECT payload FROM result WHERE sample_id=? AND pair_key=?',(sid,key)).fetchone() if resuming else None
                    if not hit and source_cache and source_has_signatures:
                        signature=source_cache.execute('SELECT payload_hash FROM source_signature WHERE sample_id=?',(sid,)).fetchone()
                        if signature and signature[0]==h(stable_json(r).encode()):
                            hit=source_cache.execute('SELECT payload FROM result WHERE sample_id=? AND pair_key=?',(sid,key)).fetchone()
                    previous=json.loads(hit[0]) if hit else None
                    if previous and (not previous['ok'] or cfg['symbol_mode']!='pair-shared' or (shared_maps.get(key) and previous['binary_symbol_mapping']['symbols']==shared_maps[key][0])) and cache_usable(previous,r,cfg,args.retry_rejected):
                        cached[sid]=previous;reuse_counts['reused']+=1
                    else:
                        pending.append((sid,r,{**cfg,'shared_map':shared_maps.get(key)}));reuse_counts['computed']+=1
                calculated=dict(cached)
                progress('normalize',total+len(calculated),expected)
                if pool:
                    futures=[pool.submit(recover,task) for task in pending]
                    for future in concurrent.futures.as_completed(futures):
                        sid,result=future.result(); calculated[sid]=result
                        progress('normalize',total+len(calculated),expected)
                else:
                    for task in pending:
                        sid,result=recover(task); calculated[sid]=result
                        progress('normalize',total+len(calculated),expected)
                for key,split,r in batch:
                    sid=r['sample_id'];res=calculated[sid]
                    if sid!=r['sample_id']:raise RuntimeError('worker result mismatch')
                    db.execute('INSERT OR REPLACE INTO result VALUES (?,?,?,?,?,?)',(sid,key,r['project'],r['optimization'],split,json.dumps(res,ensure_ascii=False)))
                    db.execute('INSERT OR REPLACE INTO source_signature VALUES (?,?)',(sid,h(stable_json(r).encode())));total+=1
                db.commit()
                if total%1024<len(batch):print(f'Scanned {total:,} variants / {len(seen):,} pairs',flush=True)
        if v2.snapshot(paths)!=snap or any(capture.file_sha(x)!=digests[str(x)] for x in paths):raise RuntimeError('Input changed during scan')
        for table in ('pair_quality','input_signature','input_conflict'):db.execute('DELETE FROM '+table)
        detect_conflicts(db)
        report=quality_report(db);report.update({**run_signature,'pilot':bool(args.limit_pairs or args.projects),'export_policy_counts':policy_counts(db),'cache_usage':dict(reuse_counts)})
        v2.put_meta(db,'report',report);db.commit();db.close();os.replace(tmp,cache)
        Path(str(cache)+'.report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
        print(json.dumps(report['total'],indent=2,ensure_ascii=False));print('Export policy counts:',json.dumps(report['export_policy_counts'],ensure_ascii=False));print('Cache usage:',json.dumps(report['cache_usage']));print('Report:',str(cache)+'.report.json')
    finally:
        db.close()
        if source_cache:source_cache.close()
        # Retain committed rows in .tmp for explicit --resume.

def artifacts_match(res,row,cfg):
    try:
        for side in SIDES:
            rec=capture.load_side(cfg['store'],row,side)
            prov=res['normalization_context_used'][side]
            if any(rec[k]!=prov[k] for k in ('command_id','preprocessed_sha256','plain_sha256','macro_trace_sha256','source_sha256','ir_sha256')):return False
            if capture.file_sha(row['metadata']['object_'+side])!=res['binary_symbol_mapping']['object_sha256'][side]:return False
        return True
    except (ValueError,OSError,KeyError):return False

def cache_usable(res,row,cfg,retry_rejected):
    if not res['ok']:return not retry_rejected
    try:
        for side in SIDES:
            rec=capture.load_side(cfg['store'],row,side)
            prov=res['normalization_context_used'][side]
            if any(rec[k]!=prov[k] for k in ('command_id','preprocessed_sha256','plain_sha256','macro_trace_sha256','source_sha256','ir_sha256')):return False
            # Check the actual bytes of the relevant capture and object.
            for k in ('plain_sha256','preprocessed_sha256','macro_trace_sha256','source_sha256'):capture.get(cfg['store'],rec[k],cfg['max_bytes'])
            if capture.file_sha(row['metadata']['object_'+side])!=res['binary_symbol_mapping']['object_sha256'][side]:return False
        return True
    except (ValueError,OSError,KeyError):return False

def detect_conflicts(db):
    # Hash precisely the two inputs used by the proposed SFT task, never raw
    # source. Equal token sequences of labels are treated as same target.
    for sid,split,payload in db.execute('SELECT sample_id,split,payload FROM result'):
        r=json.loads(payload)
        if not r['ok']:continue
        ih=h(stable_json([r['assembly_normalized_before'],r['assembly_normalized_after']]).encode())
        lh=h(b'\0\0'.join(b'\0'.join(tokens(r['source_canonical_'+side].encode())) for side in SIDES))
        db.execute('INSERT INTO input_signature VALUES (?,?,?,?)',(sid,ih,lh,split))
    for ih,nlabels,nsplits in db.execute('SELECT input_hash,COUNT(DISTINCT label_hash),COUNT(DISTINCT split) FROM input_signature GROUP BY input_hash HAVING COUNT(DISTINCT label_hash)>1 OR COUNT(DISTINCT split)>1'):
        why=','.join((['identical_input_conflicting_labels'] if nlabels>1 else [])+(['identical_input_cross_split'] if nsplits>1 else []))
        db.execute('INSERT INTO input_conflict SELECT sample_id,? FROM input_signature WHERE input_hash=?',(why,ih))

def policy_counts(db):
    out={k:{'variants':0,'pairs':0} for k in ('variant_local_eligible','consistent_eligible')};pairs={k:set() for k in out};conf=C();fallback=C()
    for sid,key,payload,status in db.execute('SELECT r.sample_id,r.pair_key,r.payload,p.status FROM result r JOIN pair_quality p ON r.pair_key=p.pair_key'):
        r=json.loads(payload)
        if not r['ok']:continue
        q=r['normalization_quality'];fallback[str(q.get('fallback_level',3))]+=1
        hit=db.execute('SELECT reason FROM input_conflict WHERE sample_id=?',(sid,)).fetchone()
        if hit:conf.update(hit[0].split(','))
        if hit or q['flags']:continue
        for k in out:
            if k=='consistent_eligible' and status not in ('consistent','single_variant','alpha_equivalent_binary_renumbering'):continue
            out[k]['variants']+=1;pairs[k].add(key)
    for k in out:out[k]['pairs']=len(pairs[k])
    return {**out,'input_conflict_flags':dict(conf),'fallback_levels':dict(fallback),'scope':'before optional unit-existence check; export manifest gives final counts'}

def quality_report(db):
    projects={};allp={'input_pairs':0,'retained_pairs':0,'training_pairs':0,'input_variants':0,'retained_variants':0,'training_variants':0,'rejected_variants_by_reason':C(),'rejected_pairs_by_reason':C(),'fully_rejected_pairs_by_reason':C(),'quality_flags':C(),'quality_flags_pairs':C(),'quality_flag_combinations':C(),'source_symbol_categories':C(),'source_path_classes':C(),'layout_impact_categories':C(),'transformations':C(),'checks':C(),'cross_opt':C(),'changed_lines':C(),'tokens':C(),'failure_examples':{}}
    def blank():return {k:(C() if isinstance(v,C) else {} if isinstance(v,dict) else 0) for k,v in allp.items()}
    for key,project in db.execute('SELECT pair_key,MIN(project) FROM result GROUP BY pair_key ORDER BY pair_key'):
        p=projects.setdefault(project,blank());rows=[(sid,opt,json.loads(payload)) for sid,opt,payload in db.execute('SELECT sample_id,opt,payload FROM result WHERE pair_key=? ORDER BY opt,sample_id',(key,))];good=[r for _,_,r in rows if r['ok']];train=[r for r in good if r['normalization_quality']['training_eligible']]
        hs={h(r['source_canonical_diff'].encode()) for r in good};ps={r['canonical_restored_pair_hash'] for r in good};ids={r['canonical_identity_pair_hash'] for r in good};rawps={r['preprocessed_pair_hash'] for r in good};maps={stable_json(r['binary_symbol_mapping']['symbols']) for r in good};layouts={r['observed_layout_pair_hash'] for r in good}
        status='no_retained_variant' if not good else 'single_variant' if len(good)==1 else 'consistent' if len(hs)==len(ps)==len(ids)==len(layouts)==1 else 'alpha_equivalent_binary_renumbering' if len(ps)==len(ids)==len(layouts)==1 else 'preprocessed_context_differs' if len(rawps)>1 or len(layouts)>1 else 'canonical_policy_or_mapping_differs'
        detail={'retained_opts':sorted(set(opt for _,opt,r in rows if r['ok'])),'canonical_hash_count':len(hs),'preprocessed_hash_count':len(rawps),'canonical_restored_hash_count':len(ps),'canonical_identity_hash_count':len(ids),'binary_mapping_count':len(maps),'observed_layout_hash_count':len(layouts),'all_opts':sorted(set(opt for _,opt,_ in rows))}
        db.execute('INSERT INTO pair_quality VALUES (?,?,?)',(key,status,json.dumps(detail)))
        p['input_pairs']+=1;p['retained_pairs']+=bool(good);p['training_pairs']+=bool(train);p['input_variants']+=len(rows);p['retained_variants']+=len(good);p['training_variants']+=len(train);p['cross_opt'][status]+=1
        p['rejected_pairs_by_reason'].update(set(r['reason'] for _,_,r in rows if not r['ok']));
        if not good:p['fully_rejected_pairs_by_reason'].update(set(r['reason'] for _,_,r in rows if not r['ok']))
        p['quality_flags_pairs'].update({f for r in good for f in r['normalization_quality']['flags']})
        for sid,opt,r in rows:
            if not r['ok']:
                why=r['reason'];p['rejected_variants_by_reason'][why]+=1;p['failure_examples'].setdefault(why,{'sample_id':sid,'detail':r.get('detail')});continue
            q=r['normalization_quality'];p['quality_flag_combinations'][' + '.join(sorted(set(q['flags']))) or '(none)']+=1;p['source_symbol_categories'].update(z['category'] for z in q.get('source_symbol_analysis',[]));p['source_path_classes'][q.get('source_path_class','unknown')]+=1;p['layout_impact_categories'].update(z.get('impact','unknown') for z in q['layout_analysis']['changes']);p['quality_flags'].update(q['flags']);p['transformations'].update(q['counts']);p['checks'].update({'binding_ast_pass':1,'canonical_syntax_pass':1,'whole_module_ir_equal':int(all(v=='whole_module_ir_equal' for v in q['canonical_validation'].values())),'observable_variants':int(q['binary_observability']=='instruction_or_relocation_difference'),'local_identities_matched':q['local_identities_matched'],'before_local_identities':q['before_local_identities'],'after_local_identities':q['after_local_identities'],'local_renames_matched':q['local_renames_matched'],'external_renames_matched':q['external_renames_matched'],'environment_removed_paths':q['before']['removed_environment_paths']+q['after']['removed_environment_paths']});p['checks'].update({'binary_boundary_pass':int(all(q['binary_validation'][z]['instruction_bytes_verified'] for z in SIDES)),'ignored_outside_function_relocations':sum(q['binary_validation'][z]['ignored_other_function_relocations'] for z in SIDES),'negative_relative_relocation':sum(q['binary_validation'][z]['negative_relative_relocation'] for z in SIDES),'relocation_out_of_function':sum(q['binary_validation'][z]['relocation_out_of_function'] for z in SIDES),'aligned_declaration_identity_conflicts':q['local_alignment_audit']['aligned_declaration_identity_conflicts'],'aligned_reference_identity_conflicts':q['local_alignment_audit']['aligned_reference_identity_conflicts'],'external_record_layout_change_variants':int('external_record_layout_change' in q['flags'])});p['changed_lines'].update({k:q[k] for k in ('raw_changed_lines','normalized_changed_lines','canonical_changed_lines')});p['tokens'].update({k:q[k] for k in ('normalized_tokens','canonical_tokens')})
    for p in projects.values():
        for k,v in p.items():
            if isinstance(v,C):allp[k].update(v)
            elif isinstance(v,dict):
                for key,val in v.items():allp[k].setdefault(key,val)
            else:allp[k]+=v
    for p in [*projects.values(),allp]:
        p['normalization_success_rate']=p['retained_variants']/p['input_variants'] if p['input_variants'] else 0;p['normalization_pair_success_rate']=p['retained_pairs']/p['input_pairs'] if p['input_pairs'] else 0;p['training_pair_eligible_rate']=p['training_pairs']/p['input_pairs'] if p['input_pairs'] else 0;p['training_eligible_rate']=p['training_variants']/p['input_variants'] if p['input_variants'] else 0
        p['token_reduction_rate']=1-p['tokens']['canonical_tokens']/p['tokens']['normalized_tokens'] if p['tokens']['normalized_tokens'] else None
        # No fictitious ground truth: these are measured counts, not semantic accuracy rates.
        p['quality_metric_scope']='observed transformations and checks; no ground-truth spurious-edit or identity accuracy estimate'
    stages=C()
    for payload, in db.execute('SELECT payload FROM result'):
        result=json.loads(payload)
        stages.update({k:int(v) for k,v in result.get('stage_metrics',{}).items()})
    return {'projects':projects,'total':allp,'pipeline_stages':dict(stages)}

def export(args):
    db=old.readonly(args.cache);report=v2.get_meta(db,'report')
    if report['version']!=VERSION:raise ValueError('V3.2.3 cache required; rerun stats from raw V3.1')
    paths=[Path(x['path']) for x in report['inputs']]
    if v2.snapshot(paths)!=report['inputs'] or any(capture.file_sha(x)!=report['input_digests'][str(x)] for x in paths):raise ValueError('Input snapshot changed')
    out=Path(args.out).resolve();out.parent.mkdir(parents=True,exist_ok=True)
    if out.exists():raise FileExistsError(out)
    stage=Path(tempfile.mkdtemp(prefix=out.name+'.tmp-',dir=out.parent));files={};counts=C();pairs=collections.defaultdict(set);quarantine=C();quarantine_rows=0;rejected_rows=0
    try:
        files={s:(stage/(s+'.jsonl')).open('w',encoding='utf-8') for s in v2.SPLITS};fail=(stage/'rejected.jsonl').open('w',encoding='utf-8');unc=(stage/'quarantine.jsonl').open('w',encoding='utf-8')
        for key,split,r in v2.rows(paths):
            row=db.execute('SELECT payload,pair_key FROM result WHERE sample_id=?',(r['sample_id'],)).fetchone()
            if not row:
                if report['pilot']:continue
                raise ValueError('missing cached result')
            if row[1]!=key:raise ValueError('pair key mismatch')
            q=json.loads(row[0]);status,detail=db.execute('SELECT status,detail FROM pair_quality WHERE pair_key=?',(key,)).fetchone()
            if not q['ok']:
                rejected_rows+=1;fail.write(json.dumps({'sample_id':r['sample_id'],'patch_id':r['patch_id'],'project':r['project'],'optimization':r['optimization'],**q},ensure_ascii=False)+'\n');continue
            issues=list(q['normalization_quality']['flags'])
            if args.exclude_test_code and q['normalization_quality'].get('source_path_class')=='test_example_or_benchmark_candidate':issues.append('excluded_test_example_or_benchmark')
            if args.require_consistent and status not in ('consistent','single_variant','alpha_equivalent_binary_renumbering'):issues.append('cross_opt_'+status)
            hit=db.execute('SELECT reason FROM input_conflict WHERE sample_id=?',(r['sample_id'],)).fetchone()
            if hit:issues.extend(hit[0].split(','))
            if args.require_units:
                if v2.unit_status(r,report['options']['v2']['units']):issues.append('missing_units')
                elif not artifacts_match(q,r,report['options']):issues.append('artifact_hash_or_context_mismatch')
            q['normalization_quality']['cross_opt']={'status':status,**json.loads(detail)};q['normalization_quality']['export_flags']=issues
            extra={k:v for k,v in q.items() if k!='ok'}
            if any(k in r and r[k]!=v for k,v in extra.items() if k not in ('assembly_raw_before','assembly_raw_after')):raise ValueError('field collision; pass raw V3.1 export, not normalized dataset: '+r['sample_id'])
            r.update(extra);r.pop('assembly_diff',None);r.pop('assembly_normalized_diff',None);r['normalization_version']=VERSION;r['original_split']=split;r['split']='train' if args.all_train else split
            if issues:
                quarantine_rows+=1;unc.write(json.dumps(r,ensure_ascii=False)+'\n');quarantine.update(issues)
                if not args.include_uncertain:continue
            pairs[key].add(r['split']);files[r['split']].write(json.dumps(r,ensure_ascii=False)+'\n');counts[r['split']]+=1
        if any(len(v)>1 for v in pairs.values()):raise ValueError('pair crosses splits')
        for f in [*files.values(),fail,unc]:f.close()
        (stage/'manifest.json').write_text(json.dumps({'version':VERSION,'variants':dict(counts),'unique_pairs':len(pairs),'quarantine_flags':dict(quarantine),'quarantine_rows':quarantine_rows,'rejected_rows':rejected_rows,'include_uncertain':args.include_uncertain,'exclude_test_code':args.exclude_test_code,'require_consistent':args.require_consistent,'stats':report},indent=2,ensure_ascii=False)+'\n')
        if v2.snapshot(paths)!=report['inputs'] or any(capture.file_sha(x)!=report['input_digests'][str(x)] for x in paths):raise ValueError('Input snapshot changed')
        stage.rename(out);print(f'Saved {sum(counts.values()):,} rows / {len(pairs):,} pairs to {out}; quarantine flags: {dict(quarantine)}')
    finally:
        for f in files.values():f.close()
        for name in ('fail','unc'):
            if name in locals():locals()[name].close()
        db.close()
        if stage.exists():shutil.rmtree(stage)

def main():
    p=argparse.ArgumentParser(description=__doc__);subs=p.add_subparsers(dest='cmd',required=True)
    s=subs.add_parser('stats');s.add_argument('--source-diff-mode',choices=('ast','line'),default='ast');s.add_argument('--inputs',nargs='+',required=True);s.add_argument('--context-store',required=True);s.add_argument('--cache',required=True);s.add_argument('--clang',default='clang-18');s.add_argument('--clang-format');s.add_argument('--libclang');s.add_argument('--objdump',default='llvm-objdump-18');s.add_argument('--readelf',default='readelf');s.add_argument('--jobs',type=int,default=4);s.add_argument('--timeout',type=int,default=120);s.add_argument('--max-mb',type=int,default=256);s.add_argument('--limit-pairs',type=int,default=0);s.add_argument('--projects',nargs='+');s.add_argument('--allow-stdlib',action='store_true');s.add_argument('--allow-volatile-macros',action='store_true');s.add_argument('--assembly-format',choices=('compact','addressed'),default='compact');s.add_argument('--assembly-data-mode',choices=('none','referenced-constants'),default='referenced-constants');s.add_argument('--assembly-mode',choices=['function-only','full-semantic'],default='function-only');s.add_argument('--symbol-mode',choices=['variant-local','pair-shared'],default='variant-local');s.add_argument('--reuse-cache');s.add_argument('--resume',action='store_true');s.add_argument('--retry-rejected',action='store_true');s.add_argument('--verify-ir',action='store_true',help='Offline whole-module LLVM equality check on restored canonical source (expensive)')
    e=subs.add_parser('export');e.add_argument('--cache',required=True);e.add_argument('--out',required=True);e.add_argument('--require-units',action='store_true');e.add_argument('--all-train',action='store_true');e.add_argument('--require-consistent',action='store_true');e.add_argument('--include-uncertain',action='store_true');e.add_argument('--exclude-test-code',action='store_true')
    a=p.parse_args()
    if a.cmd=='stats':
        if min(a.jobs,a.timeout,a.max_mb)<1 or a.limit_pairs<0:p.error('invalid numeric options')
        lock=Path(a.cache).resolve().with_name(Path(a.cache).name+'.lock');lock.parent.mkdir(parents=True,exist_ok=True)
        with lock.open('a') as f:
            try:fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            except BlockingIOError:raise RuntimeError('another stats process holds this cache lock')
            stats(a)
    else:export(a)
if __name__=='__main__':main()
