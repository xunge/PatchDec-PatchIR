import hashlib
import json
import re
import difflib
from pathlib import Path

SPLITS = ('train', 'validation', 'test')
SIDES = ('before', 'after')
VERSION = 'captured-context-paired-v3.3.0'

def dump(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(',', ':'))

def digest(x):
    return hashlib.sha256(dump(x).encode()).hexdigest()

def file_sha(p):
    with Path(p).open('rb') as f:
        h=hashlib.sha256()
        for chunk in iter(lambda:f.read(1024*1024), b''): h.update(chunk)
        return h.hexdigest()

def write_json(path, x):
    Path(path).write_text(json.dumps(x, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')

def full_diff(a,b):
    """Full context, even for an identical pair. No unified-diff headers."""
    al, bl = a.splitlines(), b.splitlines()
    out=[]
    for tag,i,j,k,l in difflib.SequenceMatcher(None,al,bl,autojunk=False).get_opcodes():
        if tag=='equal': out.extend(' '+s for s in al[i:j])
        else:
            out.extend('-'+s for s in al[i:j]); out.extend('+'+s for s in bl[k:l])
    return '\n'.join(out)+'\n' if out else ''

def restore(patch,side):
    lines=patch.splitlines()
    if not all(x and x[0] in ' +-' for x in lines): raise ValueError('invalid full-context diff')
    return ''.join(x[1:]+'\n' for x in lines if x[0]!=('+' if side=='before' else '-'))

def changed(patch): return sum(x.startswith(('+','-')) for x in patch.splitlines())

def roundtrip(patch,a,b):
    if restore(patch,'before')!=a or restore(patch,'after')!=b:
        raise ValueError('full-context diff roundtrip mismatch')

def pair_id(r):
    return digest([r[k] for k in ('project','patch_id','function_name','source_before','source_after')])

def validate_row(r, split):
    if r.get('normalization_version') != VERSION: raise ValueError('not a V3.3.0 row; use the artifact upgrade command')
    if r.get('assembly_protocol')!='elf-intel-v1.1':raise ValueError('new assembly protocol evidence required')
    if r.get('split') != split: raise ValueError('split mismatch')
    for key in ('sample_id','patch_id','project','function_name','optimization','source_before','source_after',
                'source_canonical_before','source_canonical_after','source_canonical_diff',
                'assembly_normalized_before','assembly_normalized_after', 'llvm_ir_normalized_before',
                'llvm_ir_normalized_after','llvm_ir_normalized_diff'):
        if not isinstance(r.get(key),str) or not r[key].strip(): raise ValueError('missing field: '+key)
    q=r['normalization_quality']
    if q.get('flags') or q.get('export_flags') or not q.get('training_eligible'): raise ValueError('upstream uncertain row')
    if q.get('ast_binding_validation')!='passed' or any(q['canonical_validation'].get(s)!='whole_module_ir_equal' for s in SIDES): raise ValueError('upstream source verification failed')
    if q.get('assembly_mode')!='function-only' or any(k in r for k in ('assembly_diff','assembly_normalized_diff')): raise ValueError('requires function-only without assembly diff')
    if r['assembly_normalized_before']==r['assembly_normalized_after']: raise ValueError('identical asm sides')
    for side in SIDES:
        z=q['binary_validation'][side]
        projection=q['binary_validation'].get('projection',{}).get(side,{})
        if projection.get('protocol')!='elf-intel-v1.1' or any(not projection.get(k) for k in
            ('instruction_bytes_equal','instruction_order_equal','local_labels_equal','data_equal','function_slots_only','reversible')):
            raise ValueError('new assembly protocol structural checks missing')
        if not z['instruction_bytes_verified'] or z['negative_relative_relocation'] or z['relocation_out_of_function'] or not z['relocation_section_valid'] or z['relocation_instruction_binding']!='passed': raise ValueError('upstream binary boundary failed')
    if q['binary_validation']['source_binary_symbol_agreement']['conflicts']: raise ValueError('source/binary conflicts')
    for prefix in ('source_canonical','llvm_ir_normalized'):
        roundtrip(r[prefix+'_diff'],r[prefix+'_before'],r[prefix+'_after'])
    if not changed(r['source_canonical_diff']): raise ValueError('empty C patch')

def input_files(roots):
    files=[]
    for raw in roots:
        p=Path(raw).resolve()
        m=json.loads((p/'manifest.json').read_text())
        if m.get('version')!=VERSION or m.get('include_uncertain'): raise ValueError('requires strict V3.3.0 directory: '+str(p))
        for split in SPLITS:
            f=p/(split+'.jsonl')
            if not f.is_file(): raise FileNotFoundError(f)
            files.append((str(f),split,m.get('variants',{}).get(split,0)))
    if len({x[0] for x in files})!=len(files): raise ValueError('duplicate input directory')
    return files

# LLVM identifiers are raw names in maps, escaped byte strings in text.
# Do not substitute literals or inline asm strings.
TOK=re.compile(r'[@%]"[^"\n]*"|[@%][-A-Za-z0-9_.$]+|"[^"\n]*"')
def decode_name(token):
    v=token[1:]
    if v.startswith('"'):
        b=v[1:-1].encode('utf-8'); b=re.sub(rb'\\([0-9A-Fa-f]{2})',lambda m:bytes([int(m[1],16)]),b)
        return b.decode('utf-8',errors='strict')
    return v

def symbols(text):
    return [decode_name(m.group()) for m in TOK.finditer(text) if m.group().startswith('@')]

def project_symbols(a,b,row):
    """Shared source/ASM aliases, no rewriting of quoted string contents.
    Side-specific source mappings allowed; unknown IR globals receive explicit pair-local aliases
    (same raw name not proof of identical data). Do not fabricate identities.
    """
    bm=row['function_symbol_mapping']
    if bm.get(row['function_name'])!='func0' or len(set(bm.values()))!=len(bm): raise ValueError('bad function map')
    maps={}; unresolved={}; used=set(bm.values()); known_by_side={}
    for side in SIDES:
        m=dict(bm); ids=row['identifier_mapping'][side]
        for item in ids['context_aliases']:
            if item['kind'] not in ('func','global'):continue
            name,alias=item['original'],item['normalized']
            if name in m and m[name]!=alias: raise ValueError('mapping conflict: '+name)
            m[name]=alias
        maps[side]=m; used.update(m.values()); known_by_side[side]=set(m)
    # Protect existing standard library symbols, LLVM intrinsics, and any
    # unknown IR name that would collide with a mapped source alias.
    seen_unknown={}; n=0
    for side,text in zip(SIDES,(a,b)):
        m=maps[side]; unresolved[side]=[]
        for name in dict.fromkeys(symbols(text)):
            if name in m: continue
            if name.startswith('llvm.'):
                m[name]=name; continue
            # Standard stream names are kept only if present in the corresponding
            # normalized C text; this is a projection convention, not provenance.
            if name in ('stdin','stdout','stderr') and re.search(r'\b'+name+r'\b',row['source_canonical_'+side]) and name not in used:
                seen_unknown.setdefault(name,name);used.add(name)
            if name not in seen_unknown:
                while 'pir_only'+str(n) in used:n+=1
                seen_unknown[name]='pir_only'+str(n);used.add(seen_unknown[name]);n+=1
            m[name]=seen_unknown[name];unresolved[side].append(name)
    def apply(text,m):
        def sub(match):
            t=match.group()
            if not t.startswith('@'):return t
            name=decode_name(t);v=m[name]
            if v==name:return t
            if not re.fullmatch(r'[-A-Za-z$._][-A-Za-z0-9$._]*',v): raise ValueError('unsafe alias: '+v)
            return '@'+v
        return TOK.sub(sub,text)
    for side,text in zip(SIDES,(a,b)):
        names=set(symbols(text)); rev={}
        for name in names:
            alias=maps[side][name]
            if alias in rev and rev[alias]!=name: raise ValueError('noninjective IR alias within side: '+alias)
            rev[alias]=name
    x,y=apply(a,maps['before']),apply(b,maps['after'])
    for z in (x,y):
        if not re.search(r'(?m)^define\b[^\n]*@func0\s*\(',z): raise ValueError('target alias missing')
    return x,y,{'before':maps['before'],'after':maps['after'],'ir_only_unmapped':unresolved,
               'scope':'text projection only; native verified modules retain names; no global identity proof'}
