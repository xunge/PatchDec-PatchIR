"""V3.2.3 binary-only input projection. No source, IR, or other variants required.
Keep every decoded instruction (including addresses, operands, and NOPs).
Only function symbol annotations and function relocation targets are renamed.
ELF-derived non-function relocation expressions are preserved; data contents are
not appended to the default model input. Internal evidence is separate.
"""
import collections,re,hashlib,json
import binary32 as b


def expr_name(expr):
    m=re.fullmatch(r'('+b.NAME+r')([+-](?:0x[0-9a-fA-F]+|\d+))?',expr)
    return (m[1],m[2] or '') if m else (None,'')



def unrelocated_function_address(side,ins):
    """Prove a same-section RIP-relative address from machine disassembly.
    ObjDump annotations alone are not enough (e.g. PC-relative placeholders).
    """
    if ins['relocs']:return None
    if 'assembly_format' in getattr(side,'cfg',{}):
        code=ins['text'].split('#',1)[0]
        disp=re.search(r'\[rip(?:\s*([+-])\s*(0x[0-9a-fA-F]+|[0-9]+))?\]',code)
        if not disp:return None
        delta=(int(disp[2],0)*(1 if disp[1]=='+' else -1)) if disp[2] else 0
        addr=ins['end']+delta
        candidates=[(n,s) for n,s in side.sym.items() if s['type'] in ('FUNC','IFUNC') and s['section']==side.sym[side.target]['section'] and s['size'] and s['value']<=addr<s['value']+s['size']]
        if len(candidates)==1:
            name,rec=candidates[0];return name,addr-rec['value'],disp.group()
        return None
    t=ins['text'];code,sep,comment=t.partition('#')
    if not sep:return None
    disp=re.search(r'(?<![A-Za-z0-9_])([+-]?(?:0x[0-9a-fA-F]+|[0-9]+))?\(%rip\)',code)
    ann=re.fullmatch(r'\s*(?:0x)?([0-9a-fA-F]+)\s+<('+b.NAME+r')([+-]0x[0-9a-fA-F]+)?>\s*',comment)
    if not disp or not ann:return None
    raw=disp[1] or '0';d=int(raw,16 if '0x' in raw.lower() else 10)
    addr=ins['end']+d;name=ann[2];rec=side.sym.get(name,{})
    if rec.get('type') not in ('FUNC','IFUNC') or rec.get('section')!=side.sym[side.target]['section'] or not rec.get('size'):return None
    if addr!=int(ann[1],16) or not rec['value']<=addr<rec['value']+rec['size']:return None
    if ann[3] and addr!=rec['value']+int(ann[3],16):return None
    if not ann[3] and addr!=rec['value']:return None
    return name,addr-rec['value'],disp.group()

def evidence(side):
    """Only code-visible function identities; do not count initializer-only refs.
    Undefined NOTYPE requires a direct control transfer or a PLT relocation.
    Objects (including function-pointer objects) are not function symbols.
    """
    refs=[];uncertain=[];globals_seen=set();resolved_objects=set();initializer_functions=set();nonfunction_names=set()
    for ins in side.ins:
        t=ins['text'].split('#',1)[0].strip()
        direct=b.DIRECT.fullmatch(t) if b.CONTROL.match(t) else None
        for rr in ins['raw_relocs']:
            off,kind,raw,resolved,typ=rr
            name,_=expr_name(resolved)
            rawname,_=expr_name(raw)
            if typ in ('FUNC','IFUNC') or (typ=='NOTYPE' and (bool(direct) or kind=='R_X86_64_PLT32')):
                if name and name in side.sym:refs.append(name)
                else:uncertain.append(resolved)
            elif typ in ('OBJECT','TLS'):
                if rawname:nonfunction_names.add(rawname)
                if rawname in side.sym and side.sym[rawname]['type'] in ('OBJECT','TLS'):globals_seen.add(rawname)
                if name:resolved_objects.add(name)
            elif typ=='NOTYPE' and name:
                uncertain.append(name);nonfunction_names.add(name)
            elif rawname:nonfunction_names.add(rawname)
        if direct and not ins['relocs'] and ins['branch'] is None:
            for m in b.ANGLE.finditer(t):
                rec=side.sym.get(m[1],{});dest=int(direct[2],16)
                if rec.get('type') in ('FUNC','IFUNC') and rec.get('section')==side.sym[side.target]['section'] and rec.get('size') and rec['value']<=dest<rec['value']+rec['size']:refs.append(m[1])
        addr=unrelocated_function_address(side,ins)
        if addr:refs.append(addr[0])
        for d in ins['data']:
            for r in d['initializer_relocations']:
                if r['symbol_type'] in ('FUNC','IFUNC'):initializer_functions.add(r['symbol'])
    refs=list(dict.fromkeys(n for n in refs if n!=side.target))
    return {'target':side.target,'refs':refs,'symbols':{n:side.sym[n] for n in refs},'raw_visible_objects':sorted(globals_seen),'resolved_objects':sorted(resolved_objects),'initializer_only_functions':sorted(initializer_functions-set(refs)),'ambiguous_references':sorted(set(uncertain)),'reserved_nonfunction_names':sorted(nonfunction_names)}


def allocate(evidences,allow_stdlib,shared=False):
    targets={e['target'] for e in evidences}
    if len(targets)!=1:raise ValueError('function target mismatch')
    target=next(iter(targets));refs=list(dict.fromkeys(n for e in evidences for n in e['refs']));records=collections.defaultdict(list)
    if shared:refs.sort()
    for e in evidences:
        for n,s in e['symbols'].items():records[n].append(s)
    reserved=set().union(*(set(e.get('reserved_nonfunction_names',[])) for e in evidences))
    if any(n in e.get('resolved_objects',[]) or n in e.get('raw_visible_objects',[]) for n in refs for e in evidences):raise ValueError('cross-side function/object identity conflict')
    if 'func0' in reserved and target!='func0':raise ValueError('raw nonfunction symbol collides with target alias func0')
    mapping={target:'func0'};kinds={};counters=collections.Counter({'func':1})
    # Reserve unchanged real names (including names resembling funcN). Standard
    # library names are preserved only if undefined in all observed ELF sides.
    for n in refs:
        if allow_stdlib and n in b.STD and all(not r['defined'] for r in records[n]):mapping[n]=n;kinds[n]='func'
    for n in refs:
        if n in mapping:continue
        while f'func{counters["func"]}' in mapping.values() or f'func{counters["func"]}' in reserved:counters['func']+=1
        mapping[n]=f'func{counters["func"]}';counters['func']+=1;kinds[n]='func'
    return mapping,kinds,counters


def pair(a,z,allow_stdlib):return allocate([evidence(a),evidence(z)],allow_stdlib)


def render(side,mapping):
    ev=evidence(side);visible=set(ev['refs'])|{side.target}
    # A name proved callable on either side can also label an address-only
    # NOTYPE reference to that same symbol on this side. No source evidence.
    visible.update(n for n in ev['ambiguous_references'] if n in mapping and side.sym.get(n,{}).get('type')=='NOTYPE')
    if not visible<=mapping.keys():raise ValueError('function mapping incomplete')
    if len(set(mapping.values()))!=len(mapping):raise ValueError('function alias collision')
    lines=['func0:'];used=set();renamed=0
    for ins in side.ins:
        t=ins['text'];code=t.split('#',1)[0].strip();dm=b.DIRECT.fullmatch(code) if b.CONTROL.match(code) else None
        frels=[]
        for off,kind,raw,resolved,typ in ins['raw_relocs']:
            n,_=expr_name(resolved)
            if n in visible and (typ in ('FUNC','IFUNC') or typ=='NOTYPE'):frels.append((n,resolved))
        # The symbolic annotation of a relocated direct call is a placeholder
        # in objdump. Replace annotation, not the actual numeric operand.
        if dm and frels:
            if len(frels)!=1:raise ValueError('ambiguous relocated control target')
            n,expr=frels[0];used.add(n);annot='<'+mapping[n]+'>'
            if b.ANGLE.search(t):t=b.ANGLE.sub(lambda m:annot,t,count=1)
            else:t=t+' '+annot
        else:
            def sub(m):
                n=m[1]
                if n not in visible:return m[0]
                used.add(n);return '<'+mapping[n]+(m[2] or '')+'>'
            t=b.ANGLE.sub(sub,t)
        # Preserve all original numeric operands, instruction text, comments and addresses.
        lines.append(f'  {ins["off"]:x}: {t}')
        for off,kind,raw,resolved,typ in ins['raw_relocs']:
            n,_=expr_name(resolved)
            if n in visible and (typ in ('FUNC','IFUNC') or typ=='NOTYPE'):
                expr=b.Binary.exprmap(resolved,mapping);used.add(n);renamed+=int(expr!=raw)
            else:expr=raw
            if not ins['off']<=off<ins['end']:raise ValueError('relocation outside instruction')
            lines.append(f'    reloc +{off-ins["off"]} {kind} {expr}')
    if not (visible-{side.target})<=used:raise ValueError('unrendered function identity')
    q={'projection':'function-only','instruction_count':len(side.ins),'relocation_count':side.quality['code_relocations'],'function_relocations_renamed':renamed,'visible_function_symbols':sorted(visible),'function_symbols_rendered':sorted(used|{side.target}),'nonfunction_relocations_preserved':True,'instruction_order_preserved':True,'numeric_operands_preserved':True,'data_payload_in_input':False}
    return '\n'.join(lines)+'\n',q


def unresolved_direct_relocation(side):
    for i in side.ins:
        t=i['text'].split('#',1)[0].strip()
        if b.CONTROL.match(t) and b.DIRECT.fullmatch(t):
            for _,k,raw,res,typ in i['raw_relocs']:
                n,_=expr_name(res)
                if typ not in ('FUNC','IFUNC','NOTYPE') or not n or n not in side.sym:return True
    return False


def fingerprint(side,include_data=False):
    """Address-independent equality evidence, not a diff or cross-version CFG match.
    Retain semantic branch targets relative to function start; exclude raw PC
    layout drift. Unknown section references stay unknown, never prove equality.
    """
    labels={i['off']:str(i['off']-side.base) for i in side.ins};items=[];unresolved=False
    for ins in side.ins:
        text=side.instruction_text(ins,{n:n for n in side.sym},labels)
        addr=unrelocated_function_address(side,ins)
        if addr:text=text.replace(addr[2],addr[0]+b.signed_add(addr[1])+'(%rip)',1)
        rs=[]
        for off,k,raw,resolved,typ in ins['raw_relocs']:
            code=ins['text'].split('#',1)[0].strip();direct=bool(b.CONTROL.match(code) and b.DIRECT.fullmatch(code))
            # Compare the same information available in the function-only
            # input. Resolved data names absent from that input are not
            # evidence of a code-level change.
            e=resolved if typ in ('FUNC','IFUNC') or (typ=='NOTYPE' and (direct or k=='R_X86_64_PLT32')) else raw
            n,_=expr_name(e)
            if n and n.startswith('.') and n not in side.sym:
                unresolved=True;e=n+'+<unresolved>'
            rs.append((off-ins['off'],k,e))
        # Strip objdump's generated symbol annotations only for this evidence.
        ds=[]
        if include_data:
            for d in ins['data']:
                ds.append((d['symbol'],d['size'],d['offset'],d['sha256'],[(r['offset'],r['kind'],r['symbol'],r['addend']) for r in d['initializer_relocations']]))
        items.append((text,rs,ds))
    return hashlib.sha256(json.dumps(items,sort_keys=True,ensure_ascii=True,separators=(',',':')).encode()).hexdigest(),unresolved


def observability(a,z):
    x,ux=fingerprint(a);y,uy=fingerprint(z);dx,_=fingerprint(a,True);dy,_=fingerprint(z,True)
    if x!=y:status='instruction_or_relocation_difference'
    elif dx!=dy:status='data_only_change_not_in_input'
    elif ux or uy or a.unresolved_data or z.unresolved_data:status='identical_instructions_unresolved_section_data'
    else:status='no_instruction_or_relocation_difference'
    return status,{'before_code_sha256':x,'after_code_sha256':y,'before_data_evidence_sha256':dx,'after_data_evidence_sha256':dy,'scope':'address-independent comparison; no assembly diff; data evidence not model input'}

# v1.1 dispatch preserves the legacy projection for historical configurations.
_legacy_render=render
_legacy_observability=observability

def render(side,mapping):
    if 'assembly_format' in getattr(side,'cfg',{}):
        from patchdec_assembly.core import render as project
        return project(side,mapping)
    return _legacy_render(side,mapping)

def render_raw(side):
    from patchdec_assembly.core import render as project
    return project(side)

def validate_pair(side,mapping):
    from patchdec_assembly.core import validate_pair as validate
    return validate(side,mapping)

def observability(a,z):
    if 'assembly_format' not in getattr(a,'cfg',{}):return _legacy_observability(a,z)
    from patchdec_assembly.core import model
    def visible(side):
        items=[];uncertain=False
        for rec,ins in zip(model(side)['records'],side.ins):
            slots=list(rec['slots']);payloads=[]
            for d in rec['data']:
                # Canonicalize only the proved readonly operand field. Pool
                # ordinals and section placement are not semantic observations.
                operand='[rip + '+d['symbol']+']'
                for idx,slot in enumerate(slots):
                    if isinstance(slot,str):
                        left,found,right=slot.partition(operand)
                        if found:slots[idx]=left+'[rip + <readonly:'+str(d['size'])+'>]'+right
                payloads.append((d['size'],d['hex'],d.get('string'),d['truncated']))
            code=ins['text'].split('#',1)[0].strip();control=re.sub(r'^(?:(?:bnd|notrack|rep|repne|lock)\s+)+','',code)
            prefix=code[:len(code)-len(control)]
            direct=b.DIRECT.fullmatch(control) if b.CONTROL.match(control) else None
            if direct and not any(not isinstance(t,str) for t in slots) and ins['branch'] is None:
                slots=[prefix+direct[1]+' <unresolved_direct_target>'];uncertain=True
            rels=[]
            for off,kind,raw,resolved,typ in rec['unresolved']:
                name,add=expr_name(raw)
                if name and name.startswith('.'):
                    raw=name+'+<unresolved>';uncertain=True
                rels.append((off-ins['off'],kind,raw))
            if any(x['instruction']==ins['off'] for x in model(side)['unresolved_data_references']):
                uncertain=True
                slots=[re.sub(r'\[rip[^\]]*\]','[rip + <unresolved_data>]',slot) if isinstance(slot,str) else slot for slot in slots]
            items.append((slots,rec['label'],payloads,rels))
        return hashlib.sha256(json.dumps(items,sort_keys=True,separators=(',',':')).encode()).hexdigest(),uncertain
    hx,ux=visible(a);hy,uy=visible(z)
    data=lambda s:[d['hex'] for r in model(s)['records'] for d in r['data']]
    changed=hx!=hy;data_changed=data(a)!=data(z)
    status='instruction_or_relocation_difference' if changed else 'identical_instructions_unresolved_section_data' if ux or uy else 'no_instruction_or_relocation_difference'
    return status,{'before_code_sha256':hx,'after_code_sha256':hy,'before_data_evidence_sha256':hashlib.sha256(json.dumps(data(a)).encode()).hexdigest(),'after_data_evidence_sha256':hashlib.sha256(json.dumps(data(z)).encode()).hexdigest(),'data_content_changed':data_changed,'unresolved_binary_evidence':ux or uy,'evidence_reason':'visible_constant_data_difference' if changed and data_changed else 'model_visible_instruction_difference' if changed else 'unresolved_binary_reference' if ux or uy else 'identical_binary_semantics','scope':'address-independent structured evidence; actual full rendered input hashes computed separately'}
