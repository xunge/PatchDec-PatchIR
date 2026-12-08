"""Render immutable validated instruction records through explicit symbol slots."""
import re,json,hashlib
import binary32 as b
WIDTH={'byte':1,'word':2,'dword':4,'qword':8,'tbyte':10,'xmmword':16,'ymmword':32,'zmmword':64}

def split_expr(expr):
    m=re.fullmatch('('+b.NAME+r')([+-](?:0x[0-9a-fA-F]+|\d+))?',expr)
    return (m[1],int(m[2],0) if m[2] else 0) if m else (None,0)

def function_at(side,addr):
    sec=side.sym[side.target]['section']
    xs=[(n,s) for n,s in side.sym.items() if s['type'] in ('FUNC','IFUNC') and s['section']==sec and s['size'] and s['value']<=addr<s['value']+s['size']]
    return (xs[0][0],addr-xs[0][1]['value']) if len(xs)==1 else None

def constant(side,ins,r):
    elf=side.elf;s=r['symbol'];kind,width=b.RELOCATION_TYPES[r['type']];pc=kind in ('PC32','PC64','PC16','PC8');rip=bool(re.search(r'\brip\b',ins['text']))
    if r['addend'] is None:return None,'implicit_addend'
    if not ((pc and rip) or kind in ('64','32','32S','16','8')):return None,'unsupported_data_addressing'
    if s['section'] is None:return None,'undefined_data_symbol'
    sec=elf.sections[s['section']]
    if sec['flags']&1:return None,'mutable_data'
    if sec['flags']&4:return None,'executable_reference'
    start=s['value']+r['addend']+(ins['end']-r['offset'] if pc else 0)
    if not 0<=start<sec['size']:return None,'data_address_out_of_bounds'
    if s['type']=='SECTION':
        obj=elf.object_at(sec['idx'],start,('OBJECT',))
        if obj:s=obj
    match=re.search(r'\b(byte|word|dword|qword|tbyte|xmmword|ymmword|zmmword) ptr\b',ins['text']);size=WIDTH[match[1]] if match else None
    string=False;truncated=False
    if re.match(r'\s*lea\b',ins['text']):
        if sec['flags']&0x30==0x30 and sec['entsize']==1:
            raw=elf.read(sec,start,min(4096,sec['size']-start));nul=raw.find(b'\0')
            size=nul+1 if nul>=0 else len(raw);string=nul>=0;truncated=nul<0
        elif s['size'] and s['value']<=start<s['value']+s['size']:size=min(256,s['value']+s['size']-start);truncated=s['value']+s['size']-start>size
        else:return None,'unknown_address_access_extent'
    if not size:return None,'unknown_access_width'
    if s['size'] and start+size>s['value']+s['size']:return None,'access_outside_symbol_extent'
    raw=elf.read(sec,start,size)
    if raw is None:return None,'access_outside_section'
    for rr in elf.relocs[sec['idx']]:
        rw=b.RELOCATION_TYPES.get(rr['type'],('UNKNOWN',1))[1]
        if rr['offset']<start+size and rr['offset']+max(1,rw)>start:return None,'unresolved_data_initializer_relocation'
    name=s['name']+b.signed_add(start-s['value'])
    d={'symbol':name,'section':sec['name'],'offset':start,'hex':raw.hex(),'size':size,'truncated':truncated}
    if string:
        try:d['string']=raw[:-1].decode('utf-8')
        except UnicodeDecodeError:pass
    return d,None

def model(side):
    cached=getattr(side,'assembly_model',None)
    if cached is not None:return cached
    labels={off:'L'+str(i) for i,off in enumerate(sorted({x['branch'] for x in side.ins if x['branch'] is not None}))};records=[];reasons=[]
    for ins in side.ins:
        text=re.sub(r'\s+',' ',ins['text'].split('#',1)[0].strip());dm=b.DIRECT.fullmatch(text) if b.CONTROL.match(text) else None
        slots=[];data=[];unresolved=[]
        # Tokens are plain text fragments or proven function names; rendering
        # only maps the latter, so data and register spellings stay untouched.
        if dm:
            if ins['raw_relocs']:
                rr=ins['raw_relocs'][0];name,add=split_expr(rr[3]);typ=rr[4]
                if typ in ('FUNC','IFUNC','NOTYPE') and name in side.sym:
                    actual=ins['elf_relocations'][0];kind=b.RELOCATION_TYPES[actual['type']][0]
                    add+=ins['end']-actual['offset'] if kind in ('PC32','PLT32','PC64','PC16','PC8') else 0
                    slots=[dm[1]+' ',('function',name),b.signed_add(add)]
            elif ins['branch'] is not None:slots=[dm[1]+' '+labels[ins['branch']]]
            else:
                f=function_at(side,int(dm[2],16))
                if f:slots=[dm[1]+' ',('function',f[0]),b.signed_add(f[1])]
        if not slots:slots=[b.ANGLE.sub('',text).rstrip()]
        if not dm and not ins['relocs']:
            import function_only
            address=function_only.unrelocated_function_address(side,ins)
            if address:
                name,add,operand=address;pieces=slots[0].split(operand,1)
                slots=[pieces[0]+'[rip + ',('function',name),b.signed_add(add)+']'+pieces[1]]

        for idx,r in enumerate(ins['elf_relocations']):
            rr=ins['raw_relocs'][idx];name,add=split_expr(rr[3]);kind,width=b.RELOCATION_TYPES[r['type']];rip=bool(re.search(r'\brip\b',text))
            if not dm and rr[4] in ('FUNC','IFUNC') and name in side.sym:
                effective=add+(ins['end']-r['offset'] if kind in ('PC32','PC64') and rip else 0)
                expr=['',('function',name),b.signed_add(effective)]
                if rip and kind in ('PC32','PC64','PC16','PC8'):slots=[re.sub(r'\[rip[^\]]*\]', '[rip + {symbol}]',slots[0])];parts=slots[0].split('{symbol}');slots=[parts[0],*expr,parts[1]]
                elif kind in ('64','32','32S','16','8') and len(slots)==1 and re.search(r',\s*(?:0x[0-9a-fA-F]+|[0-9]+)$',slots[0]):
                    prefix=re.sub(r'(,\s*)(?:0x[0-9a-fA-F]+|[0-9]+)$',r'\1',slots[0]);slots=[prefix,('function',name),b.signed_add(effective)]
                else:unresolved.append(rr)
            elif rr[4] not in ('FUNC','IFUNC') and not dm:
                d,reason=constant(side,ins,r)
                if d:
                    if rip and isinstance(slots[0],str):slots[0]=re.sub(r'\[rip[^\]]*\]','[rip + '+d['symbol']+']',slots[0])
                    if side.cfg.get('assembly_data_mode')=='referenced-constants':data.append(d)
                else:
                    failure={'instruction':ins['off'],'symbol':rr[2],'reason':reason}
                    if reason=='unresolved_data_initializer_relocation':
                        target=r['symbol'];offset=target['value']+r['addend']+(ins['end']-r['offset'] if kind in ('PC32','PC64','PC16','PC8') and rip else 0)
                        sec=side.elf.sections[target['section']];obj=side.elf.object_at(sec['idx'],offset,('OBJECT',));limit=obj['value']+obj['size'] if obj else offset
                        failure['initializer_relocations']=[{'offset':ir['offset']-offset,'kind':'R_X86_64_'+b.RELOCATION_TYPES.get(ir['type'],('UNKNOWN',0))[0],'symbol':ir['symbol']['name'],'symbol_type':ir['symbol']['type'],'addend':ir['addend'],'target_section':side.elf.sections[ir['symbol']['section']]['name'] if ir['symbol']['section'] is not None else None} for ir in side.elf.relocs[sec['idx']] if offset<=ir['offset']<limit]
                    reasons.append(failure);unresolved.append(rr)
        records.append({'offset':ins['off'],'bytes':ins['bytes'],'slots':slots,'label':labels.get(ins['off']),'data':data,'unresolved':unresolved,'relocations':ins['raw_relocs']})
    side.assembly_model={'records':records,'labels':labels,'unresolved_data_references':reasons};return side.assembly_model

def render(side,mapping=None):
    raw=mapping is None;mapping={} if raw else mapping
    m=model(side);lines=[(side.target if raw else mapping[side.target])+':'];used=set()
    def emit(slot):
        if isinstance(slot,str):return slot
        _,name=slot;used.add(name)
        if raw:return name
        if name not in mapping:raise ValueError('function mapping incomplete: '+name)
        return mapping[name]
    for rec in m['records']:
        if rec['label']:lines.append(rec['label']+':')
        prefix=f"{rec['offset']:x}: " if side.cfg.get('assembly_format')=='addressed' else ''
        lines.append('    '+prefix+''.join(emit(s) for s in rec['slots']))
        rels=rec['relocations'] if side.cfg.get('assembly_format')=='addressed' else rec['unresolved']
        for off,kind,original,resolved,typ in rels:
            name,add=split_expr(resolved);expr=(emit(('function',name))+b.signed_add(add)) if name and (typ in ('FUNC','IFUNC') or (typ=='NOTYPE' and name in mapping)) else original
            lines.append(f'    reloc +{off-rec["offset"]} {kind} {expr}')
        for failure in m['unresolved_data_references']:
            if failure['instruction']==rec['offset']:
                for ir in failure.get('initializer_relocations',[]):lines.append('    data_relocation: '+json.dumps(ir,sort_keys=True,separators=(',',':')))
        for d in rec['data']:
            lines.append('    data_bytes: '+d['hex'])
            if 'string' in d:lines.append('    data_string: '+json.dumps(d['string'],ensure_ascii=True))
            if d['truncated']:lines.append('    data_truncated: true')
    text='\n'.join(lines)+'\n'
    q={'protocol':'elf-intel-v1.1','instruction_count':len(m['records']),'instruction_order_preserved':True,'instruction_bytes_verified':True,'data_payload_in_input':side.cfg.get('assembly_data_mode')=='referenced-constants','data_references_resolved':sum(len(r['data']) for r in m['records']),'data_reference_failures':m['unresolved_data_references'],'data_payload_complete':side.cfg.get('assembly_data_mode')=='referenced-constants' and not m['unresolved_data_references'] and not any(d['truncated'] for r in m['records'] for d in r['data']),'visible_data_objects':sorted({d['symbol'] for r in m['records'] for d in r['data']}),'visible_function_symbols':sorted(used|{side.target})}
    complete=[]
    for name,sym in side.sym.items():
        if sym['type']!='OBJECT' or not sym['size'] or sym['section'] is None:continue
        sec=side.elf.sections[sym['section']]
        intervals=sorted((d['offset'],d['offset']+d['size']) for rec in m['records'] for d in rec['data'] if d['section']==sec['name'])
        cursor=sym['value']
        for lo,hi in intervals:
            if lo<=cursor:cursor=max(cursor,hi)
        if cursor>=sym['value']+sym['size']:complete.append(name)
    q['data_symbols_complete']=sorted(complete)
    return text,q

def validate_pair(side,mapping):
    if mapping.get(side.target)!='func0':raise ValueError('target must map to func0')
    if len(set(mapping.values()))!=len(mapping):raise ValueError('non-invertible function mapping')
    m=model(side);inverse={v:k for k,v in mapping.items()}
    if [(r['offset'],r['bytes']) for r in m['records']]!=[(i['off'],i['bytes']) for i in side.ins]:raise ValueError('instruction order or bytes changed')
    expected_labels={off:'L'+str(i) for i,off in enumerate(sorted({x['branch'] for x in side.ins if x['branch'] is not None}))}
    if m['labels']!=expected_labels or any(r['label']!=expected_labels.get(r['offset']) for r in m['records']):raise ValueError('local label target mismatch')
    for rec,ins in zip(m['records'],side.ins):
        if rec['relocations']!=ins['raw_relocs']:raise ValueError('relocation ownership changed')
    for rec in m['records']:
        if bytes.fromhex(rec['bytes'])!=side.elf.read(side.elf.sections[side.sym[side.target]['section']],rec['offset'],len(bytes.fromhex(rec['bytes']))):raise ValueError('instruction bytes changed')
        for d in rec['data']:
            section=side.elf.byname.get(d['section'])
            if not section or section['flags']&1 or side.elf.read(section,d['offset'],d['size'])!=bytes.fromhex(d['hex']):raise ValueError('data bytes or bounds changed')
            if any(rr['offset']<d['offset']+d['size'] and rr['offset']+max(1,b.RELOCATION_TYPES.get(rr['type'],('',1))[1])>d['offset'] for rr in side.elf.relocs[section['idx']]):raise ValueError('data contains unresolved relocation')
        for _,_,_,resolved,typ in rec['relocations']:
            name,_=split_expr(resolved)
            if name and typ in ('FUNC','IFUNC') and inverse.get(mapping.get(name))!=name:raise ValueError('relocation function mapping not reversible')
        for slot in rec['slots']:
            if not isinstance(slot,str) and inverse.get(mapping.get(slot[1]))!=slot[1]:raise ValueError('symbol mapping not reversible')
    return {'instruction_bytes_equal':True,'instruction_order_equal':True,'local_labels_equal':True,'data_equal':True,'function_slots_only':True,'reversible':True,'instruction_count_identical':True,'instruction_order_identical':True,'instruction_bytes_identical':True,'local_labels_identical':True,'data_contents_identical':True,'only_confirmed_function_symbols_differ':True,'reversible_symbol_mapping':True,'local_targets_valid':all(a in {r['offset'] for r in m['records']} for a in m['labels']),'relocation_instruction_binding':'passed'}

def render_pair(side,mapping):
    raw,q=render(side);normalized,nq=render(side,mapping);q.update(validate_pair(side,mapping));return raw,normalized,q


def serialize_side(side):
    """JSON-safe validation artifact; excludes ELF bulk and source/debug data."""
    return {'protocol':'elf-intel-v1.1','target':side.target,'object_sha256':side.object_sha256,'quality':dict(side.quality),'model':model(side)}
