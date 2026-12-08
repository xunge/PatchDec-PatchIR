"""Measure actual tokenizer lengths. Never truncate labels."""
import json
import math
from pathlib import Path
from .common import SPLITS

def analyze(root,tokenizer,limits,chat_template=False):
    from transformers import AutoTokenizer
    tok=AutoTokenizer.from_pretrained(tokenizer,local_files_only=True,trust_remote_code=False)
    result={}
    for split in SPLITS:
        measures={k:[] for k in ('input','output','total')}
        with (Path(root)/(split+'.jsonl')).open(encoding='utf-8') as f:
            for line in f:
                r=json.loads(line);prompt=r['instruction']+'\n\n'+r['input'];answer=r['output']
                inp=len(tok.encode(prompt,add_special_tokens=False));out=len(tok.encode(answer,add_special_tokens=False))
                if chat_template:
                    total=len(tok.apply_chat_template([{'role':'user','content':prompt},{'role':'assistant','content':answer}],tokenize=True,add_generation_prompt=False))
                else:total=len(tok.encode(prompt+'\n\n'+answer,add_special_tokens=True))
                for k,v in [('input',inp),('output',out),('total',total)]:measures[k].append(v)
        result[split]={}
        for k,vs in measures.items():
            vs.sort();n=len(vs)
            result[split][k]={'rows':n,'sum':sum(vs),'max':max(vs,default=0),
                              **{f'p{p}':vs[max(0,math.ceil(n*p/100)-1)] if n else 0 for p in (50,90,95,99)},
                              'exceed':{str(l):sum(v>l for v in vs) for l in limits}}
    return {'tokenizer':tokenizer,'chat_template':chat_template,'statistics':result,'note':'Plain format or tokenizer native chat template, not guaranteed to match LLaMA-Factory selected template. No truncation.'}
