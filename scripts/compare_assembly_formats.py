#!/usr/bin/env python3
"""Compare matched old/new ASM with a local tokenizer; never execute model code."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path


def rows(root):
    root=Path(root)
    paths=[root] if root.is_file() else [root/(s+'.jsonl') for s in ('train','validation','test')]
    result={}
    for p in paths:
        with p.open() as stream:
            for line in stream:
                r=json.loads(line);result[r['sample_id']]=r
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for flag in ('old-input','new-input','tokenizer','out'):p.add_argument('--'+flag,required=True)
    a=p.parse_args();from tokenizers import Tokenizer
    tokpath=Path(a.tokenizer)
    if tokpath.is_dir():tokpath=tokpath/'tokenizer.json'
    tokenizer=Tokenizer.from_file(str(tokpath));old=rows(a.old_input);new=rows(a.new_input)
    ids=sorted(old.keys()&new.keys())
    if not ids:raise ValueError('no common sample_id values')
    out=Path(a.out);out.mkdir(parents=True,exist_ok=False);examples=out/'examples';examples.mkdir()
    stats=[]
    for sid in ids:
        before=old[sid];after=new[sid]
        x='Before assembly:\n'+before['assembly_normalized_before']+'\nAfter assembly:\n'+before['assembly_normalized_after']
        y='Before assembly:\n'+after['assembly_normalized_before']+'\nAfter assembly:\n'+after['assembly_normalized_after']
        n=len(tokenizer.encode(x,add_special_tokens=False).ids);m=len(tokenizer.encode(y,add_special_tokens=False).ids)
        stats.append({'sample_id':sid,'function':before['function_name'],'optimization':before['optimization'],
                      'old_tokens':n,'new_tokens':m,'change':m-n,'reduction':1-m/n if n else None})
        (examples/(sid+'.old.asm')).write_text(x);(examples/(sid+'.new.asm')).write_text(y)
    oldsum=sum(r['old_tokens'] for r in stats);newsum=sum(r['new_tokens'] for r in stats)
    report={'tokenizer':str(tokpath),'tokenizer_sha256':hashlib.sha256(tokpath.read_bytes()).hexdigest(),
            'special_tokens':False,'samples':len(ids),'old_tokens':oldsum,'new_tokens':newsum,
            'weighted_reduction':1-newsum/oldsum,'rows':stats,
            'scope':'identical sample_ids, complete before/after normalized ASM; old format has no data payload, new referenced-constants adds verified bytes, so difference includes both formatting and extra binary data'}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    lines=['# Matched assembly comparison','',report['scope'],'',
           '| Function | Opt | Old tokens | New tokens | Change |','|---|---|---:|---:|---:|']
    lines.extend(f'| {r["function"]} | {r["optimization"]} | {r["old_tokens"]} | {r["new_tokens"]} | {r["change"]:+d} |' for r in stats)
    lines.extend(['',f'Total: {oldsum} → {newsum}; weighted reduction {report["weighted_reduction"]:.2%}.',
                  '',f'Tokenizer: `{tokpath}` (no special tokens).'])
    (out/'report.md').write_text('\n'.join(lines)+'\n');print(json.dumps(report,indent=2))

if __name__=='__main__':main()
