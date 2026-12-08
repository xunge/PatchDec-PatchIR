"""Binary-first naming for ELF objects. No source/AST names are used to allocate input IDs.
Target name is the already selected function symbol, not inferred from a source label.
Retain section-relative relocation expressions; never guess unnamed data identity.
"""
import re,collections,subprocess,hashlib,struct,tempfile
from pathlib import Path
import filter_normalize_patchdec_v2 as v2
STD=set(v2.LIB)|set('clock time difftime mktime localtime gmtime strftime timespec_get clock_gettime ftell fseek fgetpos fsetpos rewind tmpfile tmpnam setbuf setvbuf ungetc feof ferror clearerr remove rename freopen vprintf vfprintf vsprintf vsnprintf vscanf vfscanf vsscanf gets puts getc putc signal raise setjmp longjmp bsearch atexit at_quick_exit quick_exit strcoll strxfrm strpbrk wcrtomb mbrtowc mbstowcs wcstombs open close read write lseek stat fstat lstat fstatat access unlink mkdir rmdir getpid mmap munmap mprotect poll select socket connect accept bind listen send recv pthread_mutex_lock pthread_mutex_unlock __errno_location stdin stdout stderr'.split())
NAME=r'[A-Za-z_.$][A-Za-z0-9_.$@]*'
RELOC=re.compile(r'^\s*([0-9a-fA-F]+):\s+(R_[A-Za-z0-9_]+)\s+(.+?)\s*$')
INS=re.compile(r'^\s*([0-9a-fA-F]+):\s*(.+?)\s*$')
ANGLE=re.compile(r'<('+NAME+r')([+-]0x[0-9a-fA-F]+)?>')
IRID=re.compile(r'([@%])("(?:\\[0-9a-fA-F]{2}|[^"\\])*"|[-A-Za-z$._0-9]+)')
IRLEX=re.compile(r'([@%](?:"(?:\\[0-9a-fA-F]{2}|[^"\\])*"|[-A-Za-z$._0-9]+))|"(?:\\.|[^"\\])*"|;[^\n]*',re.M)
def run(argv,cfg):
    # Spool outputs to files: capture_output would allocate arbitrary tool output
    # in RAM before enforcing max_bytes. Read bounded diagnostics after exit.
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        try:p=subprocess.run(argv,stdout=out,stderr=err,timeout=cfg['timeout'])
        except subprocess.TimeoutExpired as exc:
            err.seek(0,2);end=err.tell();err.seek(max(0,end-1500))
            raise ValueError('binary tool timeout: '+err.read(1500).decode(errors='replace')) from exc
        err.seek(0,2);end=err.tell();err.seek(max(0,end-1500));diagnostic=err.read(1500).decode(errors='replace')
        if p.returncode:raise ValueError('binary tool exit '+str(p.returncode)+': '+diagnostic)
        out.seek(0,2)
        if out.tell()>cfg['max_bytes']:raise ValueError('binary tool output too large')
        out.seek(0);return out.read(cfg['max_bytes']).decode('utf-8','replace')
def symbols(path,cfg):
    out={}
    for l in run([cfg['readelf'],'-Ws',str(path)],cfg).splitlines():
        m=re.match(r'\s*\d+:\s+([0-9a-fA-F]+)\s+(\d+)\s+(\S+)\s+(\S+)\s+\S+\s+(\S+)\s+(\S+)',l)
        if m:
            value,size,typ,bind,ndx,name=m.groups()
            if typ not in ('FILE','SECTION') and re.fullmatch(NAME,name):out[name]={'type':typ,'binding':bind,'defined':ndx!='UND','value':int(value,16),'size':int(size),'section':int(ndx) if ndx.isdigit() else None}
    return out
# ELF64 x86-64 relocation encodings. Unknown code relocations fail closed.
RELOCATION_TYPES={0:('NONE',0),1:('64',8),2:('PC32',4),3:('GOT32',4),4:('PLT32',4),9:('GOTPCREL',4),10:('32',4),11:('32S',4),12:('16',2),13:('PC16',2),14:('8',1),15:('PC8',1),16:('DTPMOD64',8),17:('DTPOFF64',8),18:('TPOFF64',8),19:('TLSGD',4),20:('TLSLD',4),21:('DTPOFF32',4),22:('GOTTPOFF',4),23:('TPOFF32',4),24:('PC64',8),25:('GOTOFF64',8),26:('GOTPC32',4),27:('GOT64',8),28:('GOTPCREL64',8),29:('GOTPC64',8),30:('GOTPLT64',8),31:('PLTOFF64',8),32:('SIZE32',4),33:('SIZE64',8),34:('GOTPC32_TLSDESC',4),35:('TLSDESC_CALL',0),36:('TLSDESC',8),41:('GOTPCRELX',4),42:('REX_GOTPCRELX',4)}
RAW_INS=re.compile(r'^\s*([0-9a-fA-F]+):\s+((?:[0-9a-fA-F]{2}[ \t]+)+)(\S.*?)\s*$')
CONTROL=re.compile(r'^(?:call\w*|j\w+|loop\w*)\b')
BRANCH=re.compile(r'^(?:j\w+|loop\w*)\b')
TERMINATOR=re.compile(r'^(?:j\w+|loop\w*|ret\w*|iret\w*|ud2|hlt)\b')
DIRECT=re.compile(r'^(\S+)\s+(?:0x)?([0-9a-fA-F]+)(?:\s+<[^>]+>)?\s*$')

def signed_add(n):return ('+'+hex(n)) if n>0 else ('-'+hex(-n)) if n<0 else ''

class ELFData:
    """Direct section/symbol/RELA reader. ET_REL x86-64 only; no source inputs."""
    def __init__(self,path,sym,max_bytes):
        self.sections=[];self.byname={};self.relocs=collections.defaultdict(list);self.tables={};self.sym={};self.objects=collections.defaultdict(list);self._object_cache={}
        with open(path,'rb') as f:self.data=f.read(max_bytes+1)
        if len(self.data)>max_bytes:raise ValueError('ELF object too large')
        if self.data[:6]!=b'\x7fELF\x02\x01':raise ValueError('only little-endian ELF64 supported')
        eh=struct.unpack_from('<16sHHIQQQIHHHHHH',self.data);typ,machine=eh[1:3];shoff,entsize,num,strings=eh[6],eh[11],eh[12],eh[13]
        if typ!=1 or machine!=62 or entsize<64 or not num or strings>=num or shoff+num*entsize>len(self.data):raise ValueError('expected bounded x86-64 relocatable ELF')
        raw=[struct.unpack_from('<IIQQQQIIQQ',self.data,shoff+i*entsize) for i in range(num)]
        ss=raw[strings];st=self.data[ss[4]:ss[4]+ss[5]]
        def string(buf,off):
            if off>=len(buf) or buf.find(b'\0',off)<0:raise ValueError('invalid ELF string table')
            return buf[off:buf.index(b'\0',off)].decode('utf-8','surrogateescape')
        for i,x in enumerate(raw):
            no,t,flags,addr,off,size,link,info,align,es=x;name=string(st,no)
            if t!=8 and off+size>len(self.data):raise ValueError('ELF section out of file')
            sec={'idx':i,'name':name,'type':t,'flags':flags,'off':off,'size':size,'entsize':es,'info':info,'link':link,'addr':addr};self.sections.append(sec);self.byname[name]=sec
        for sec in self.sections:
            if sec['type'] not in (2,11):continue
            if sec['link']>=num or sec['entsize']<24 or sec['size']%sec['entsize']:raise ValueError('invalid symbol table')
            strs=self.sections[sec['link']];buf=self.read(strs,0,strs['size']);tab=[]
            for pos in range(sec['off'],sec['off']+sec['size'],sec['entsize']):
                no,info,other,ndx,val,size=struct.unpack_from('<IBBHQQ',self.data,pos);typ={0:'NOTYPE',1:'OBJECT',2:'FUNC',3:'SECTION',4:'FILE',6:'TLS',10:'IFUNC'}.get(info&15,'OTHER');name=string(buf,no)
                if typ=='SECTION' and ndx<num:name=self.sections[ndx]['name']
                rec={'name':name,'type':typ,'binding':{0:'LOCAL',1:'GLOBAL',2:'WEAK'}.get(info>>4,'OTHER'),'defined':ndx!=0,'value':val,'size':size,'section':ndx if 0<ndx<num else None}
                tab.append(rec)
                if name and typ not in ('SECTION','FILE'):
                    if name in self.sym and self.sym[name]!=rec:raise ValueError('ambiguous ELF symbol '+name)
                    self.sym[name]=rec
                    if rec['section'] is not None and typ in ('OBJECT','FUNC','IFUNC','TLS') and size:self.objects[ndx].append(rec)
            self.tables[sec['idx']]=tab
        for sec in self.sections:
            if sec['type'] not in (4,9):continue
            if sec['info']<num and not self.sections[sec['info']]['flags']&2:continue # no debug/non-allocated relocations in input
            if sec['info']>=num or sec['link'] not in self.tables or sec['entsize']<(24 if sec['type']==4 else 16) or sec['size']%sec['entsize']:raise ValueError('invalid relocation section')
            tab=self.tables[sec['link']]
            for pos in range(sec['off'],sec['off']+sec['size'],sec['entsize']):
                offset,info=struct.unpack_from('<QQ',self.data,pos);typ=info&0xffffffff;idx=info>>32
                if idx>=len(tab):raise ValueError('invalid relocation symbol index')
                add=struct.unpack_from('<q',self.data,pos+16)[0] if sec['type']==4 else None
                self.relocs[sec['info']].append({'offset':offset,'type':typ,'symbol':tab[idx],'addend':add,'relocation_section':sec['idx']})
        for rs in self.relocs.values():rs.sort(key=lambda r:r['offset'])
    def read(self,sec,offset,size):
        if offset<0 or size<0 or offset+size>sec['size']:return None
        if sec['type']==8:return bytes(size)
        return self.data[sec['off']+offset:sec['off']+offset+size]
    def object_at(self,section,offset,types):
        cand=[s for s in self.objects[section] if s['type'] in types and s['value']<=offset<s['value']+s['size']]
        return cand[0] if len(cand)==1 else None
    def object_data(self,s):
        key=(s['section'],s['value'],s['size'],s['name'])
        if key not in self._object_cache:self._object_cache[key]=self._object_data(s)
        return self._object_cache[key]
    def _object_data(self,s):
        sec=self.sections[s['section']];lo=s['value'];size=s['size'];end=lo+size
        if size<=0 or size>1024*1024:return None
        data=self.read(sec,lo,size)
        if data is None:return None
        refs=[]
        for r in self.relocs[sec['idx']]:
            if not lo<=r['offset']<end:continue
            kind,width=RELOCATION_TYPES.get(r['type'],('UNKNOWN',0));target=r['symbol'];add=r['addend']
            if kind=='UNKNOWN' or add is None or r['offset']+width>end:return None
            # Keep explicit initializer relocation identity, not just zero bytes.
            if target['type']=='SECTION' and target['section'] is not None and kind in ('64','32','32S','16','8'):
                obj=self.object_at(target['section'],target['value']+add,('FUNC','IFUNC','OBJECT','TLS'))
                if obj:add=target['value']+add-obj['value'];target=obj
            refs.append({'offset':r['offset']-lo,'kind':kind,'symbol':target['name'],'symbol_type':target['type'],'addend':add})
        return {'symbol':s['name'],'size':size,'sha256':hashlib.sha256(data).hexdigest(),'hex':data.hex() if size<=256 else None,'kind':'object_initializer','initializer_relocations':refs}
    def resolve(self,r,text,next_ip):
        s=r['symbol'];kind,width=RELOCATION_TYPES[r['type']];add=r['addend'];off=r['offset'];name=s['name'];data=None;target=None
        if add is None:raise ValueError('SHT_REL code relocation unsupported')
        # Only absolute references and direct PC-relative instruction fields can
        # be translated to a section object address. GOT/TLS keep named identity.
        pc=kind in ('PC32','PLT32','PC64','PC16','PC8');direct=bool(CONTROL.match(text) and DIRECT.fullmatch(text.split('#',1)[0].strip()))
        effective=add+(next_ip-off if pc and (direct or ('(%rip)' in text or re.search(r'\brip\b',text))) else 0)
        if (pc and (direct or ('(%rip)' in text or re.search(r'\brip\b',text)))) or kind in ('64','32','32S','16','8'):
            if s['section'] is not None:
                sec=self.sections[s['section']];start=s['value']+effective
                if s['type'] in ('OBJECT','TLS','FUNC','IFUNC') and s['size'] and s['value']<=start<s['value']+s['size']:target=s
                elif s['type']=='SECTION':target=self.object_at(sec['idx'],start,('FUNC','IFUNC') if sec['flags']&4 else ('OBJECT','TLS'))
                if target:
                    name=target['name'];effective=start-target['value']
                    if target['type'] in ('OBJECT','TLS'):
                        data=self.object_data(target)
                        if data:data={**data,'offset':effective}
                elif s['type']=='SECTION' and not sec['flags']&4 and sec['flags']&0x30==0x30 and sec['entsize']==1:
                    raw=self.read(sec,start,min(4096,max(0,sec['size']-start)))
                    if raw is not None and b'\0' in raw:
                        raw=raw[:raw.index(b'\0')+1];data={'symbol':None,'offset':0,'size':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'hex':raw.hex() if len(raw)<=256 else None,'kind':'merge_string','initializer_relocations':[]};name='__pd322_str_'+data['sha256'];effective=0
                        if name in self.sym and self.sym[name]['type']!='MERGE_STRING':raise ValueError('synthetic symbol collision')
                        self.sym[name]={'name':name,'type':'MERGE_STRING','defined':True,'binding':'LOCAL','section':sec['idx'],'value':start,'size':len(raw)};data['symbol']=name
        # A named GOT entry can identify its object without guessing a data
        # address. Capture the object-file initializer as evidence (not a
        # guarantee of runtime symbol binding for a preemptible symbol).
        if kind in ('GOTPCREL','GOTPCRELX','REX_GOTPCRELX','GOTPCREL64') and s['type'] in ('OBJECT','TLS') and s['section'] is not None and s['size'] and ('(%rip)' in text or re.search(r'\brip\b',text)) and add+next_ip-off==0:
            target=s;d=self.object_data(s)
            if d:data={**d,'offset':0}
        # Convert back to relocation addend, relative to the resolved symbol.
        normadd=effective-(next_ip-off if pc and (direct or ('(%rip)' in text or re.search(r'\brip\b',text))) else 0)
        return name+signed_add(normadd),name,data,target

class Binary:
    def __init__(self,row,side,cfg):
        self.cfg=dict(cfg);self.target=row['function_name'];self.path=Path(row['metadata']['object_'+side]);elf=ELFData(self.path,None,cfg['max_bytes']);self.sym=elf.sym;self.elf=elf;self.object_sha256=hashlib.sha256(elf.data).hexdigest()
        sym=self.sym.get(self.target)
        if not sym or sym['type']!='FUNC' or sym['section'] is None or not sym['size']:raise ValueError('target ELF function has no nonempty defined extent: '+self.target)
        sec=elf.sections[sym['section']];base=sym['value'];end=base+sym['size'];self.base=base;self.end=end
        if not sec['flags']&4 or end>sec['size']:raise ValueError('invalid target function extent')
        if sum(x['name']==sec['name'] for x in elf.sections)!=1:raise ValueError('ambiguous executable section name')
        # No -r: relocation provenance is the ELF table, never objdump text.
        s=run([cfg['objdump'],'-d']+(['--x86-asm-syntax=intel'] if 'assembly_format' in cfg else [])+['--section='+sec['name'],'--start-address='+hex(base),'--stop-address='+hex(end),str(self.path)],cfg)
        self.ins=[];self.refs=[];self.sections=[];self.kinds={};self.used=set();self.data_refs=[];self.unresolved_data=[];self.quality={'function_section':sec['name'],'function_start':base,'function_size':sym['size'],'ignored_other_function_relocations':0,'code_relocations':0,'negative_relative_relocation':0,'relocation_out_of_function':0,'instruction_bytes_verified':False,'unresolved_branch_targets':0}
        for l in s.splitlines():
            m=RAW_INS.match(l)
            if not m:continue
            off,raw,text=m.groups();off=int(off,16);raw=bytes.fromhex(raw)
            if not base<=off<end:continue
            if off+len(raw)>end or elf.read(sec,off,len(raw))!=raw:raise ValueError('disassembly bytes outside or disagree with ELF')
            if off!=(self.ins[-1]['end'] if self.ins else base):raise ValueError('disassembly gap or overlapping instruction')
            if '(bad)' in text or '<unknown>' in text or text.startswith('.byte'):raise ValueError('undecodable instruction')
            self.ins.append({'off':off,'end':off+len(raw),'text':text,'bytes':raw.hex(),'elf_relocations':[],'relocs':[],'raw_relocs':[],'data':[]})
        if not self.ins or self.ins[-1]['end']!=end:raise ValueError('disassembly does not cover target function extent')
        self.quality['instruction_bytes_verified']=True;self.quality['instruction_count']=len(self.ins)
        i=0
        for r in elf.relocs[sec['idx']]:
            off=r['offset']
            if not base<=off<end:
                self.quality['ignored_other_function_relocations']+=1;continue
            if r['type'] not in RELOCATION_TYPES:raise ValueError('unsupported code relocation '+str(r['type']))
            kind,width=RELOCATION_TYPES[r['type']]
            if kind=='NONE':continue
            while i<len(self.ins) and off>=self.ins[i]['end']:i+=1
            if i==len(self.ins) or off<self.ins[i]['off'] or off+width>self.ins[i]['end']:raise ValueError('relocation does not fit one instruction')
            x=self.ins[i];x['elf_relocations'].append(r);expr,name,d,target=elf.resolve(r,x['text'],x['end']);k='R_X86_64_'+kind;x['relocs'].append((off,k,expr));x['raw_relocs'].append((off,k,r['symbol']['name']+signed_add(r['addend']),expr,(target or r['symbol'])['type']));self.quality['code_relocations']+=1
            self.note(expr,x['text'],k)
            if d:
                x['data'].append(d);self.data_refs.append(d)
                if d['symbol'] and d['size']==8 and d['offset']==0 and any(ir['offset']==0 and ir['kind']=='64' and ir['symbol_type'] in ('FUNC','IFUNC') for ir in d['initializer_relocations']):self.kinds[d['symbol']]={'fptr'}
                for ir in d['initializer_relocations']:
                    self.note(ir['symbol'], '', '')
                    if ir['symbol_type']=='SECTION':self.unresolved_data.append(ir['symbol']+signed_add(ir['addend']))
            elif (r['symbol']['type']=='SECTION' and not target) or (target and target['type'] in ('OBJECT','TLS')) or (r['symbol']['type'] in ('OBJECT','TLS') and r['symbol']['defined']):self.unresolved_data.append(expr)
        # Only true control transfer operands, not objdump's RIP-relative comments.
        offsets={x['off'] for x in self.ins};starts={base}
        for x in self.ins:
            t=x['text'].split('#',1)[0].strip();x['branch']=None;dm=DIRECT.fullmatch(t)
            if CONTROL.match(t) and dm and not x['relocs']:
                dest=int(dm[2],16)
                if base<=dest<end:
                    if dest not in offsets:raise ValueError('branch target is not instruction boundary')
                    x['branch']=dest;starts.add(dest)
                else:
                    candidates=[z for z in ANGLE.finditer(t) if z[1] in self.sym]
                    if candidates:
                        z=candidates[0];self.note(z[1],t,'')
                    else:self.quality['unresolved_branch_targets']+=1
            if TERMINATOR.match(t) and x['end']<end:starts.add(x['end'])
        self.blocks=[]
        for x in self.ins:
            if x['off'] in starts:self.blocks.append([])
            self.blocks[-1].append(x)
        self.quality['basic_block_count']=len(self.blocks)
        self.quality['indirect_branches']=sum(bool(re.match(r'^(?:jmp\w*|loop\w*)\s+\*',x['text'].strip())) for x in self.ins)
        self.quality['unresolved_section_or_data_refs']=len(self.unresolved_data)
        self.quality['retained_nop_instructions']=sum(bool(re.match(r'^(?:nop\w*|data16\s+nop\w*)\b',x['text'].strip())) for x in self.ins)
        self.quality['padding_policy']='exclude_outside_symbol_extent; retain_in_extent_nops'
        self.quality['relocation_instruction_binding']='passed'
        self.quality['relocation_section_valid']=True
        if "assembly_format" not in cfg:del self.elf
    def note(self,expr,text,reloc):
        m=re.fullmatch(r'('+NAME+r')(?:[+-](?:0x[0-9a-fA-F]+|\d+))?',expr);n=m[1] if m else None
        if n and n!=self.target and n in self.sym:
            typ=self.sym[n]['type'];direct=bool(CONTROL.match(text) and DIRECT.fullmatch(text.split('#',1)[0].strip()))
            kind='func' if typ in ('FUNC','IFUNC') or (typ=='NOTYPE' and direct) else 'str' if typ=='MERGE_STRING' else 'global' if typ in ('OBJECT','TLS') else 'symbol'
            if kind=='global':
                rec=self.sym[n];section=rec['section'];indirect_mem=bool(re.match(r'^\s*(?:call\w*|jmp\w*)\s+\*.*\(%rip\)',text))
                if indirect_mem:kind='fptr'
                elif section is not None and not self.elf.sections[section]['flags']&1:kind='data'
                if self.kinds.get(n)=={'fptr'}:kind='fptr'
            self.used.add(n);self.refs.append(n);self.kinds.setdefault(n,set()).add(kind);return
        if expr.startswith('.'):self.sections.append(expr)
    def block_fingerprints(self,mapping):
        return [tuple((self.instruction_text(x,mapping,{},shape=True),tuple((off-x['off'],k,self.exprmap(e,mapping)) for off,k,e in x['relocs']),tuple((d['sha256'],d['offset'],tuple((r['offset'],r['kind'],self.exprmap(r['symbol']+signed_add(r['addend']),mapping)) for r in d['initializer_relocations'])) for d in x['data'])) for x in block) for block in self.blocks]
    @staticmethod
    def exprmap(expr,mapping):
        m=re.fullmatch(r'('+NAME+r')([+-](?:0x[0-9a-fA-F]+|\d+))?',expr)
        return mapping[m[1]]+(m[2] or '') if m and m[1] in mapping else expr
    def instruction_text(self,x,mapping,labels,shape=False):
        t=re.sub(r'\s+',' ',x['text'].split('#',1)[0].strip());dm=DIRECT.fullmatch(t)
        if CONTROL.match(t) and dm:
            if x['relocs']:
                # A relocated direct operand is a placeholder. Relocation itself remains explicit.
                t=dm[1]+' <'+self.exprmap(x['relocs'][0][2],mapping)+'>'
            elif x['branch'] is not None:t=dm[1]+' <'+('local_target' if shape else labels[x['branch']])+'>'
            else:
                z=ANGLE.search(t)
                if z and z[1] in mapping:t=dm[1]+' <'+self.exprmap(z[1]+(z[2] or ''),mapping)+'>'
                elif shape:t=dm[1]+' <unresolved_target>'
        return t
    def render(self,mapping,block_ids=None):
        if block_ids is None:block_ids=list(range(len(self.blocks)))
        labels={block[0]['off']:'bb'+str(i) for i,block in zip(block_ids,self.blocks)};lines=[]
        for block in self.blocks:
            lines.append(labels[block[0]['off']]+':')
            for x in block:
                lines.append('  '+self.instruction_text(x,mapping,labels))
                for off,k,e in x['relocs']:
                    if not x['off']<=off<x['end']:raise ValueError('negative or out-of-instruction relocation')
                    lines.append(f'    reloc +{off-x["off"]} {k} {self.exprmap(e,mapping)}')
                for d in x['data']:
                    n=mapping.get(d['symbol'],d['symbol']) if d['symbol'] else 'string';payload=d['hex'] if d['hex'] is not None else 'sha256:'+d['sha256'];lines.append(f'    data {n} offset={d["offset"]} size={d["size"]} {payload}')
                    for ir in d['initializer_relocations']:
                        name=self.exprmap(ir['symbol']+signed_add(ir['addend']),mapping);lines.append(f'    data_reloc +{ir["offset"]} R_X86_64_{ir["kind"]} {name}')
        return 'func0:\n'+'\n'.join(lines)+'\n'

def render_pair(a,b,mapping):
    """Match only unambiguous exact block shapes, then order-aligned equal blocks.
    Unmatched new blocks get fresh IDs; branch targets always use their real block.
    """
    import difflib
    aa=a.block_fingerprints(mapping);bb=b.block_fingerprints(mapping);ids={0:0};used={0};ca=collections.Counter(aa);cb=collections.Counter(bb)
    for j,z in enumerate(bb):
        if j and ca[z]==cb[z]==1:
            i=aa.index(z)
            if i not in used:ids[j]=i;used.add(i)
    for i,j,n in difflib.SequenceMatcher(None,aa,bb,autojunk=False).get_matching_blocks():
        for u in range(n):
            if j+u not in ids and i+u not in used:ids[j+u]=i+u;used.add(i+u)
    # Entry is a useful structural anchor if both remain unmatched.
    if 0 not in ids and 0 not in used:ids[0]=0;used.add(0)
    nxt=len(aa)
    for j in range(len(bb)):
        if j not in ids:ids[j]=nxt;nxt+=1
    return a.render(mapping),b.render(mapping,[ids[j] for j in range(len(bb))]),{'exact_or_entry_block_matches':len(used),'before_blocks':len(aa),'after_blocks':len(bb)}

def pair(a,b,allow_stdlib):
    counters=collections.Counter({'func':1});out={a.target:'func0'}; kinds={};seen={}
    for n in dict.fromkeys(a.refs+b.refs):
        k=a.kinds.get(n,set())|b.kinds.get(n,set());kind=next(iter(k)) if len(k)==1 else 'fptr' if k=={'global','fptr'} else 'symbol';kinds[n]=kind
        # Binary-visible undefined standard symbol only; no target source used.
        records=[s.sym[n] for s in (a,b) if n in s.sym]
        if allow_stdlib and n in STD and all(not x['defined'] for x in records):out[n]=n
        else:i=counters[kind];counters[kind]+=1;out[n]=f'{kind}{i}'
    return out,kinds,counters

def symbol_evidence(b):
    return {'target':b.target,'refs':{n:sorted(b.kinds[n]) for n in b.used},'symbols':{n:b.sym[n] for n in b.used if n in b.sym}}

def shared_pair(evidence,allow_stdlib):
    targets={e['target'] for e in evidence}
    if len(targets)!=1:raise ValueError('pair-shared target mismatch')
    target=next(iter(targets));out={target:'func0'};kinds={};cs=collections.Counter({'func':1});refs=collections.defaultdict(set);records=collections.defaultdict(list)
    for e in evidence:
        for n,ks in e['refs'].items():refs[n].update(ks)
        for n,r in e['symbols'].items():records[n].append(r)
    for n in sorted(refs):
        kind=next(iter(refs[n])) if len(refs[n])==1 else 'fptr' if refs[n]=={'global','fptr'} else 'symbol';kinds[n]=kind
        if allow_stdlib and n in STD and records[n] and all(not x['defined'] for x in records[n]):out[n]=n
        else:out[n]=f'{kind}{cs[kind]}';cs[kind]+=1
    return out,kinds,dict(cs)

def ir_name(raw):
    if raw.startswith('"'):
        return re.sub(r'\\([0-9A-Fa-f]{2})',lambda m:chr(int(m[1],16)),raw[1:-1])
    return raw

def ir_normalize(text,mapping,type_map,shared,counters):
    """IR-only auxiliary representation. Lexically protect strings and comments;
    local SSA/block numbering is per function. Unknown globals receive IR-only IDs."""
    local={};types={};out=[]
    # Identify named types from a verified module declaration or canonical IR spelling.
    for l in text.splitlines():
        if re.match(r'^\s*%(?:".*?"|[-\w.$]+)\s*=\s*type\b',l):
            m=IRID.search(l);types[ir_name(m[2])]=True
    def sub(m):
        if not m[1]:return m[0]
        sign,raw=m[1][0],m[1][1:];n=ir_name(raw)
        if sign=='@':
            if n.startswith('llvm.'):return m[0]
            if n in mapping:return '@'+mapping[n]
            if n not in shared:shared[n]='ir_symbol'+str(counters['ir']);counters['ir']+=1
            return '@'+shared[n]
        if n in type_map:return '%'+type_map[n]
        if n in types or n.startswith(('struct.','union.','class.')):
            if n not in shared:shared[n]='ir_type'+str(counters['type']);counters['type']+=1
            return '%'+shared[n]
        if n not in local:local[n]='ssa'+str(len(local))
        return '%'+local[n]
    # First rewrite references and definitions; then rewrite bare basic block labels.
    # Drop comments (debug comments may expose old names); preserve string contents.
    for line in text.splitlines():
        st=line.lstrip()
        if st.startswith(('source_filename =','!','#dbg_')) or re.search(r'\b(?:call|declare)\b[^\n]*@llvm\.dbg\.',st):continue
        if st.startswith('define '):local={}
        # Remove metadata attachments only outside quoted strings. IR is an auxiliary
        # token representation, not a replacement executable module.
        line=re.sub(r'"(?:\\.|[^"\\])*"|,?\s+![A-Za-z_][\w.]*\s+!\d+',lambda z:z[0] if z[0].startswith('"') else '',line)
        def f(m):return '' if m[0].startswith(';') else sub(m)
        line=IRLEX.sub(f,line)
        m=re.match(r'^\s*("(?:\\.|[^"\\])*"|[-\w.$]+):',line)
        if m:
            n=ir_name(m[1]);local.setdefault(n,'ssa'+str(len(local)));line=local[n]+line[m.end()-1:]
        if line.strip():out.append(line.rstrip())
    return '\n'.join(out)+'\n'
