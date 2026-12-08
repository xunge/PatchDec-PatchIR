#!/usr/bin/env python3
"""Audit exported data and optionally reconstruct binary input from original ELF."""
import argparse,collections,json,re,sys
from pathlib import Path
import binary32 as binary
import function_only as fo

def restore(diff,side):
    return ''.join(l[1:]+'\n' for l in diff.splitlines() if l and l[0]!=('+' if side=='before' else '-'))

def validate_asm(asm,mode,q):
    if not asm.startswith('func0:\n'):raise ValueError('missing target header')
    if mode=='function-only':
        instructions=re.findall(r'^  [0-9a-f]+: .+$',asm,re.M)
        if len(instructions)!=q['instruction_count']:raise ValueError('instruction count differs')
        if len(re.findall(r'^    reloc ',asm,re.M))!=q['code_relocations']:raise ValueError('relocation count differs')
        if re.search(r'^bb\d+:|^\s*data(?:_reloc)? ',asm,re.M):raise ValueError('unexpected semantic rendering in function-only mode')
        if re.search(r'^\s*reloc \+-',asm,re.M):raise ValueError('negative relocation')
        return
    labels=re.findall(r'^bb(\d+):$',asm,re.M)
    if not labels or labels[0]!='0' or len(set(labels))!=len(labels):raise ValueError('invalid basic block labels')
    if not set(re.findall(r'<bb(\d+)>',asm))<=set(labels):raise ValueError('unknown jump label')
    if re.search(r'^\s*reloc \+-',asm,re.M):raise ValueError('negative relocation')
    if any(not re.match(r'^\s*reloc \+\d+ R_X86_64_\w+ ',l) for l in asm.splitlines() if l.strip().startswith('reloc ')):raise ValueError('invalid relocation syntax')

def main():
    p=argparse.ArgumentParser();p.add_argument('--inputs',nargs='+',required=True);p.add_argument('--deep',action='store_true');p.add_argument('--objdump',default='llvm-objdump-14');p.add_argument('--readelf',default='readelf');p.add_argument('--report');a=p.parse_args();counts=collections.Counter();issues=[];splits=collections.defaultdict(set);signatures=collections.defaultdict(set)
    import hashlib
    for root in map(Path,a.inputs):
        manifest=json.loads((root/'manifest.json').read_text());cfg=dict(manifest['stats']['options']);cfg.update({'objdump':a.objdump,'readelf':a.readelf});observed=collections.Counter()
        if manifest.get('version')!='captured-context-paired-v3.2.3':raise ValueError('not a V3.2.3 export: '+str(root))
        for split in ('train','validation','test'):
            with (root/(split+'.jsonl')).open(encoding='utf-8') as f:
                for line in f:
                    r=json.loads(line);counts['rows']+=1;observed[split]+=1;sid=r['sample_id']
                    try:
                        q=r['normalization_quality'];mode=cfg.get('assembly_mode','function-only');bm=r['binary_symbol_mapping'];m=bm['symbols']
                        if q.get('export_flags') or not q.get('training_eligible'):raise ValueError('uncertain row exported to training/validation/test')
                        if 'assembly_normalized_diff' in r or 'assembly_diff' in r:raise ValueError('unexpected assembly diff')
                        if mode=='function-only' and r['function_symbol_mapping']!=m:raise ValueError('function map mismatch')
                        if len(m)!=len(set(m.values())):raise ValueError('binary alias collision')
                        if q['binary_validation']['source_binary_symbol_agreement']['conflicts']:raise ValueError('source/binary symbol mapping conflict')
                        for z in ('before','after'):
                            ids=r['identifier_mapping'][z]
                            if set(ids['function'].values())!={'func0'}:raise ValueError('source target alias mismatch')
                            for alias in ids['context_aliases']:
                                if alias['kind']=='func' and alias['original'] in m and alias['normalized']!=m[alias['original']]:raise ValueError('source visible function alias mismatch')
                            qa=q['binary_validation'][z]
                            counts['negative_relative_relocation']+=qa['negative_relative_relocation'];counts['relocation_out_of_function']+=qa['relocation_out_of_function']
                            if not qa['instruction_bytes_verified'] or qa['negative_relative_relocation'] or qa['relocation_out_of_function'] or not qa['relocation_section_valid'] or qa['relocation_instruction_binding']!='passed':raise ValueError('binary boundary check failed')
                            validate_asm(r['assembly_normalized_'+z],mode,qa);counts['code_relocations']+=qa['code_relocations'];counts['ignored_outside_function_relocations']+=qa['ignored_other_function_relocations']
                            for name in ('source_normalized','source_canonical','llvm_ir_normalized'):
                                if restore(r[name+'_diff'],z)!=r[name+'_'+z]:raise ValueError('patch roundtrip failure: '+name+'/'+z)
                        if a.deep:
                            x,y=(binary.Binary(r,z,cfg) for z in ('before','after'))
                            if cfg['symbol_mode']=='variant-local':
                                new,_,_=(fo.pair if mode=='function-only' else binary.pair)(x,y,cfg['allow_stdlib'])
                                if m!=new:raise ValueError('binary-only mapping does not reproduce stored mapping')
                            elif not (set(fo.evidence(x)['refs']+fo.evidence(y)['refs']) if mode=='function-only' else set(x.refs+y.refs))<=set(m):raise ValueError('shared mapping does not cover current ELF refs')
                            if mode=='function-only':
                                aa,_=fo.render(x,m);bb,_=fo.render(y,m)
                                for side,asm in ((x,aa),(y,bb)):
                                    instructions=[z for line in asm.splitlines() if (z:=re.fullmatch(r'  ([0-9a-f]+): (.+)',line))]
                                    if len(instructions)!=len(side.ins):raise ValueError('instruction extent mismatch')
                                    for line,ins in zip(instructions,side.ins):
                                        if int(line[1],16)!=ins['off'] or binary.ANGLE.sub('',line[2]).rstrip()!=binary.ANGLE.sub('',ins['text']).rstrip():raise ValueError('non-symbol instruction content changed')
                            else:aa,bb,_=binary.render_pair(x,y,m)
                            if aa!=r['assembly_normalized_before'] or bb!=r['assembly_normalized_after']:raise ValueError('binary-only re-render differs')
                            if x.object_sha256!=bm['object_sha256']['before'] or y.object_sha256!=bm['object_sha256']['after']:raise ValueError('ELF hash mismatch')
                            counts['deep_verified_rows']+=1
                        counts['passed_rows']+=1
                    except (ValueError,KeyError,OSError,TypeError) as e:
                        counts['failed_rows']+=1
                        if len(issues)<30:issues.append({'sample_id':sid,'reason':str(e)})
                    pair=(r['project'],r['patch_id']);splits[pair].add(split)
                    inp=hashlib.sha256(json.dumps([r['assembly_normalized_before'],r['assembly_normalized_after']],ensure_ascii=False).encode()).hexdigest();lab=hashlib.sha256(r['source_canonical_diff'].encode()).hexdigest();signatures[inp].add((split,lab))
        if any(observed[z]!=manifest.get('variants',{}).get(z,0) for z in ('train','validation','test')):issues.append({'directory':str(root),'reason':'manifest row counts differ'});counts['manifest_count_mismatch']+=1
    counts['rows']+=0;counts['failed_rows']+=0;counts['negative_relative_relocation']+=0;counts['relocation_out_of_function']+=0;counts['unique_pairs']=len(splits);counts['pairs_cross_split']=sum(len(z)>1 for z in splits.values());counts['same_input_conflicting_labels']=sum(len({lab for _,lab in z})>1 for z in signatures.values());counts['same_input_cross_split']=sum(len({split for split,_ in z})>1 for z in signatures.values())
    result={'counts':dict(counts),'issues':issues,'scope':'train/validation/test only; pair-shared deep uses stored shared map and verifies per-variant ELF coverage, not full union assignment'};text=json.dumps(result,indent=2,ensure_ascii=False)+'\n';print(text,end='')
    if a.report:Path(a.report).write_text(text)
    return int(any(counts[k] for k in ('failed_rows','manifest_count_mismatch','pairs_cross_split','same_input_conflicting_labels','same_input_cross_split')))
if __name__=='__main__':sys.exit(main())
