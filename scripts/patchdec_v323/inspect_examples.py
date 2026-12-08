#!/usr/bin/env python3
"""Sample independent patch pairs and print raw, V3.2 semantic and canonical diffs."""
import argparse,collections,difflib,json,random
from pathlib import Path

def main():
    p=argparse.ArgumentParser();p.add_argument('--inputs',nargs='+',required=True);p.add_argument('--per-project',type=int,default=5);p.add_argument('--seed',type=int,default=42);p.add_argument('--project',nargs='+');p.add_argument('--patch-id');p.add_argument('--include-assembly',action='store_true');p.add_argument('--include-ir',action='store_true');p.add_argument('--include-mapping',action='store_true');a=p.parse_args();rng=random.Random(a.seed);seen=set();samples=collections.defaultdict(list);counts=collections.Counter()
    for f in a.inputs:
        path=Path(f);paths=[path] if path.is_file() else [path/(x+'.jsonl') for x in ('train','validation','test') if (path/(x+'.jsonl')).is_file()]
        for path in paths:
            with path.open(encoding='utf-8') as fp:
                for line in fp:
                    if not line.strip():continue
                    r=json.loads(line);project=r['project'];key=(project,r['patch_id'])
                    if a.project and project not in a.project or a.patch_id and r['patch_id']!=a.patch_id or key in seen:continue
                    seen.add(key);counts[project]+=1;b=samples[project]
                    if len(b)<a.per_project:b.append(r)
                    else:
                        j=rng.randrange(counts[project]);
                        if j<a.per_project:b[j]=r
    for project,rows in sorted(samples.items()):
        for r in rows:
            print('='*100);print(project,r['function_name'],r['patch_id'],r['optimization']);print('========== 原始源码补丁 ==========')
            aa=r['source_before'].splitlines();bb=r['source_after'].splitlines();print('\n'.join(list(difflib.unified_diff(aa,bb,n=max(len(aa),len(bb)),lineterm=''))[3:]))
            for key,label in [('source_normalized_diff','语义归一化补丁'),('source_canonical_diff','训练规范化补丁')]:print('========== '+label+' ==========');print(r.get(key,'(missing)'))
            if a.include_assembly:
                for z,label in [('before','修改前'),('after','修改后')]:print('========== '+label+'归一化汇编 ==========');print(r.get('assembly_normalized_'+z,'(missing)'))
            if a.include_ir:print('========== 归一化IR补丁 ==========');print(r.get('llvm_ir_normalized_diff',''))
            print('========== 质量检查 ==========');print(json.dumps(r.get('normalization_quality',{}),ensure_ascii=False,indent=2))
            if a.include_mapping:
                for key in ('identifier_mapping','type_mapping','constant_mapping','record_layout','function_symbol_mapping','binary_symbol_mapping'):
                    print('========== '+key+' ==========');print(json.dumps(r.get(key,{}),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
