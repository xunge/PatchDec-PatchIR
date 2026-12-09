"""Read-only address projection using an LLVM18 DataLayout oracle, never layout regexes."""
import json
from pathlib import Path
import re
import shlex
import subprocess
from .lite import _tokens, _pairs
from .lite_v2 import split_top
from patchdec_pipeline.common import file_sha

ROOT=Path(__file__).resolve().parents[1]


def build_helper(output,llvm_config='llvm-config-18',cxx='c++'):
    version=subprocess.check_output([llvm_config,'--version'],text=True).strip()
    if not version.startswith('18.'):raise ValueError('LLVM18 required')
    flags=shlex.split(subprocess.check_output([llvm_config,'--cxxflags','--ldflags','--system-libs','--libs','core','irreader','asmparser','support'],text=True))
    output=Path(output).resolve();output.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run([cxx,str(ROOT/'cpp/LiteLayout.cpp'),'-o',str(output),*flags],check=True,capture_output=True,text=True)
    return output


class AddressContext:
    def __init__(self,module,expected_sha,helper):
        self.module=Path(module).resolve();self.expected_sha=expected_sha;self.helper=Path(helper).resolve();self.cache={};self.proofs=[]
        self.verify()
    def verify(self):
        if not self.module.is_file() or file_sha(self.module)!=self.expected_sha:raise ValueError('LLVM module missing or hash mismatch')
        if not self.helper.is_file():raise ValueError('missing LLVM18 layout helper')
    def _expression(self,body,inbounds):
        parts=split_top(body)
        if len(parts)<3:raise ValueError('unsupported GEP operands')
        ty,base=parts[:2];indices=[]
        # Protect named type identity: model aliases cannot be resolved from
        # original native modules without an explicit retained type mapping.
        if any(t.group().startswith('%') for t in _tokens(ty)):raise ValueError('unproven named model type alias')
        bm=re.fullmatch(r'(ptr(?:\s+addrspace\(\d+\))?)\s+([%@](?:"(?:\\.|[^"\\])*"|[-\w.$]+)|null)',base)
        if not bm:raise ValueError('unsupported GEP pointer expression')
        for p in parts[2:]:
            m=re.fullmatch(r'(i\d+)\s+(-?\d+|%(?:"(?:\\.|[^"\\])*"|[-\w.$]+))',p)
            if not m:raise ValueError('unsupported vector or expression GEP index')
            indices.append({'type':m[1],'value':m[2]})
        query={'source_type':ty,'base_type':bm[1],'indices':indices}
        key=json.dumps(query,sort_keys=True)
        if key not in self.cache:
            proc=subprocess.run([str(self.helper),str(self.module)],input=key,text=True,capture_output=True,timeout=30)
            if proc.returncode:raise ValueError('LLVM DataLayout refused GEP: '+proc.stderr[:300])
            proof=json.loads(proc.stdout)
            if proof.get('llvm_major')!=18 or not proof.get('layout'):raise ValueError('invalid layout proof')
            self.cache[key]=proof
        proof=self.cache[key]
        if inbounds:
            bits=proof['index_bits']
            # A final modulo offset alone cannot encode the poison conditions
            # of an arbitrary multi-step inbounds GEP (including cancelling
            # signed overflows). Only these provable simple paths are lowered.
            byte=(ty=='i8' and len(indices)==1 and int(indices[0]['type'][1:])<=bits)
            if byte and not indices[0]['value'].startswith('%'):
                width=int(indices[0]['type'][1:]);value=int(indices[0]['value'])
                byte=-(1<<(width-1))<=value<(1<<(width-1))
            field=(ty.startswith(('{','<{')) and len(indices)==2 and indices[0]['value']=='0'
                   and not indices[1]['value'].startswith('%') and int(indices[1]['value'])>=0
                   and not proof['terms'] and bool(proof.get('struct_field_offset'))
                   and 0<=int(proof['struct_field_offset'])<(1<<(bits-1))
                   and int(proof['struct_field_offset'])==int(proof['offset']))
            if not (byte or field):raise ValueError('unproven inbounds intermediate overflow/index path; preserved original GEP')
        terms=[f"{indices[t['index']]['type']} {indices[t['index']]['value']} * {t['coefficient']}" for t in proof['terms']]
        text='addr.calc'+('.inbounds' if inbounds else '')+'('+base+', index_bits='+str(proof['index_bits'])+', offset='+proof['offset']
        if terms:text+=', terms=['+', '.join(terms)+']'
        text+=')'
        self.proofs.append({'module_sha256':self.expected_sha,'query':query,'result':proof})
        return text
    def rewrite(self,line):
        self.verify()
        try:
            ts=_tokens(line);pairs=_pairs(ts);w=[t.group() for t in ts];edits=[]
            for i,word in enumerate(w):
                if word!='getelementptr':continue
                j=i+1;inbounds=False
                if w[j:j+1]==['inbounds']:inbounds=True;j+=1
                if w[j:j+1]==['(']:
                    end=pairs[j];body=line[ts[j].end():ts[end].start()];hi=ts[end].end()
                else:
                    # Standalone assignment only; metadata and unusual flags
                    # remain raw. Constant expressions handled separately above.
                    if w[:2]!=[w[0],'='] or i!=2:raise ValueError('unsupported embedded GEP form')
                    body=line[ts[j].start():].strip();hi=len(line.rstrip('\r\n'))
                value=self._expression(body,inbounds)
                edits.append((ts[i].start(),hi,value))
            for lo,hi,text in reversed(edits):line=line[:lo]+text+line[hi:]
            return line,None
        except (ValueError,IndexError,KeyError,OSError,subprocess.SubprocessError) as exc:return line,str(exc)
