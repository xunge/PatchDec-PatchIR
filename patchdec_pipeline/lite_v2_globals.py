"""Evidence-only IR alias/ELF global correlation. Never writes or renders ASM."""
import json
from pathlib import Path
import sqlite3
import subprocess
from .common import file_sha


def audit_global_references(cache,layout_helper,objdump='llvm-objdump-18'):
    from patchdec_assembly import extract_function
    from patchdec_assembly.core import model
    evidence=[]
    with sqlite3.connect(Path(cache).resolve().as_uri()+'?mode=ro',uri=True) as db:
        for payload,result in db.execute("SELECT payload,result FROM rows WHERE status='ok'"):
            row=json.loads(payload);pir=json.loads(result)
            mapping=pir.get('patchir_symbol_mapping',{})
            for side,names in mapping.get('ir_only_unmapped',{}).items():
                if side not in ('before','after'):continue
                for name in names:
                    e={'sample_id':row['sample_id'],'function':row['function_name'],'optimization':row['optimization'],'side':side,
                       'ir_alias':mapping[side].get(name),'native_global':name,'reliable_object_identity':False,'assembly_modified':False}
                    try:
                        module=Path(row['metadata']['module_ir_'+side]);obj=Path(row['metadata']['object_'+side])
                        if file_sha(module)!=row['normalization_context_used'][side]['ir_sha256'] or file_sha(obj)!=row['binary_symbol_mapping']['object_sha256'][side]:raise ValueError('artifact hash mismatch')
                        proc=subprocess.run([str(layout_helper),str(module)],input=json.dumps({'global':name}),text=True,capture_output=True,timeout=30)
                        if proc.returncode:raise ValueError('unsupported native global initializer/layout')
                        native=json.loads(proc.stdout)
                        binary=extract_function(obj,row['function_name'],objdump)
                        symbol=binary.elf.sym.get(name)
                        if not symbol or symbol['type']!='OBJECT' or symbol['section'] is None:raise ValueError('no unambiguous ELF OBJECT symbol')
                        initializer=binary.elf.object_data(symbol)
                        if not initializer:raise ValueError('unresolved ELF initializer')
                        expected=[(x['offset'],x['symbol']) for x in native['initializer_references']]
                        actual=[(x['offset'],x['symbol']) for x in initializer['initializer_relocations'] if x['kind']=='64' and x['addend']==0]
                        if native['size']!=symbol['size'] or expected!=actual or len(actual)!=len(initializer['initializer_relocations']):raise ValueError('IR/ELF initializer layout mismatch')
                        refs=[]
                        for ins in binary.ins:
                            for relocation in ins['elf_relocations']:
                                s=relocation['symbol']
                                if s['section']!=symbol['section']:continue
                                from patchdec_assembly import binary32 as b
                                kind=b.RELOCATION_TYPES.get(relocation['type'],('UNKNOWN',0))[0]
                                if relocation['addend'] is None:continue
                                if kind in ('PC32','PC64'):
                                    if 'rip' not in ins['text']:continue
                                    address=s['value']+relocation['addend']+ins['end']-relocation['offset']
                                elif kind in ('64','32','32S'):address=s['value']+relocation['addend']
                                else:continue
                                if symbol['value']<=address<symbol['value']+symbol['size']:
                                    refs.append({'instruction_offset':ins['off'],'kind':kind,'relocation_symbol':s['name'],'offset_in_object':address-symbol['value']})
                        if not refs:raise ValueError('no target-function relocation proves object reference')
                        e.update(reliable_object_identity=True,elf_section=binary.elf.sections[symbol['section']]['name'],elf_symbol=symbol,
                                 native_layout=native,initializer=initializer,code_references=refs,artifact_sha256={'module':file_sha(module),'elf':file_sha(obj)},
                                 note='Object-file identity and initializer only; mutable global runtime values not proved. Keep pir_only alias and original ASM unchanged.')
                    except (ValueError,KeyError,OSError,subprocess.SubprocessError) as exc:e['reason']=str(exc)
                    evidence.append(e)
    return {'scope':'read-only IR/ELF object correlation; no source-derived or label-derived ASM injection','evidence':evidence}
