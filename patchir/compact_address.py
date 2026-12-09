"""Independent compact address spelling, backed by native LLVM18 layout proofs.

Omitted defaults are AS0, pointer64/index64 and i64 dynamic indices, only
when established per original module. Other cases retain typed addr.calc.
"""
import json
from pathlib import Path
import re
import shlex
import subprocess
from .lite import _tokens
from .lite_v2 import split_top
from .lite_v2_address import AddressContext

ROOT=Path(__file__).resolve().parents[1]
VERSION='1.0-experimental'
GRAMMAR='addr[.inbounds](base, term [ + term...]); term = SSA [ * positive_scale] | signed_constant'


def build_helper(output,llvm_config='llvm-config-18',cxx='c++'):
    version=subprocess.check_output([llvm_config,'--version'],text=True).strip()
    if not version.startswith('18.'):raise ValueError('LLVM18 required')
    flags=shlex.split(subprocess.check_output([llvm_config,'--cxxflags','--ldflags','--system-libs','--libs','core','irreader','asmparser','support'],text=True))
    output=Path(output).resolve();output.parent.mkdir(parents=True,exist_ok=True)
    subprocess.run([cxx,str(ROOT/'cpp/CompactLayout.cpp'),'-o',str(output),*flags],check=True,capture_output=True,text=True)
    return output


class CompactAddressContext(AddressContext):
    def _expression(self,body,inbounds):
        parts=split_top(body)
        if len(parts)<3:raise ValueError('unsupported GEP operands')
        ty,base=parts[:2]
        if any(t.group().startswith('%') for t in _tokens(ty)):raise ValueError('unproven named model type alias')
        bm=re.fullmatch(r'(ptr(?:\s+addrspace\(\d+\))?)\s+([%@](?:"(?:\\.|[^"\\])*"|[-\w.$]+)|null)',base)
        if not bm:raise ValueError('unsupported GEP pointer expression')
        indices=[]
        for p in parts[2:]:
            m=re.fullmatch(r'(i\d+)\s+(-?\d+|%(?:"(?:\\.|[^"\\])*"|[-\w.$]+))',p)
            if not m:raise ValueError('unsupported vector or expression GEP index')
            indices.append({'type':m[1],'value':m[2]})
        query={'source_type':ty,'base_type':bm[1],'indices':indices};key=json.dumps(query,sort_keys=True)
        if key not in self.cache:
            proc=subprocess.run([str(self.helper),str(self.module)],input=key,text=True,capture_output=True,timeout=30)
            if proc.returncode:raise ValueError('LLVM DataLayout refused GEP: '+proc.stderr[:300])
            proof=json.loads(proc.stdout)
            if proof.get('llvm_major')!=18 or not proof.get('layout') or 'safe_single_inbounds' not in proof:raise ValueError('invalid compact layout proof')
            self.cache[key]=proof
        proof=self.cache[key]
        if inbounds and not proof['safe_single_inbounds']:raise ValueError('unproven inbounds intermediate overflow/index path; preserved original GEP')
        compact=(proof['address_space']==0 and proof['pointer_bits']==64 and proof['index_bits']==64 and proof['default_index_bits']==64
                 and all(indices[t['index']]['type']=='i64' and int(t['coefficient'])>0 for t in proof['terms']))
        if compact:
            terms=[]
            for t in proof['terms']:
                value=indices[t['index']]['value'];scale=t['coefficient']
                terms.append(value if scale=='1' else value+' * '+scale)
            if proof['offset']!='0' or not terms:terms.append(proof['offset'])
            text='addr'+('.inbounds' if inbounds else '')+'('+bm[2]+', '+' + '.join(terms)+')'
        else:
            terms=[f"{indices[t['index']]['type']} {indices[t['index']]['value']} * {t['coefficient']}" for t in proof['terms']]
            text='addr.calc'+('.inbounds' if inbounds else '')+'('+base+', index_bits='+str(proof['index_bits'])+', offset='+proof['offset']
            if terms:text+=', terms=['+', '.join(terms)+']'
            text+=')'
        self.proofs.append({'module_sha256':self.expected_sha,'query':query,'result':proof,'compact':compact,'rendered':text})
        return text

    def rewrite(self,line):
        original=line
        line,reason=super().rewrite(line)
        if reason:return original,reason
        # Drop only the redundant typed-pointer prefix immediately attached to
        # a proven compact constant GEP; retain the load/store result type.
        line=re.sub(r'\bptr\s+(?=addr(?:\.inbounds)?\()', '',line)
        return line,None
