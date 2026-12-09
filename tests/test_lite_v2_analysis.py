import json
from pathlib import Path
from patchdec_pipeline.lite_v2_analysis import compare_v2
from patchir.minimal_diff import minimal_diff


def test_missing_paired_ids_reported_and_true_token_counts(tmp_path):
    from tokenizers import Tokenizer,models
    tokenizer=tmp_path/'tokenizer.json';Tokenizer(models.WordLevel({'[UNK]':0},unk_token='[UNK]')).save(str(tokenizer))
    text='define void @f() {\nr0:\n  ret void\n}\n'
    row=dict(sample_id='s',project='p',patch_id='patch',optimization='O0',assembly_normalized_before='a',assembly_normalized_after='b',source_normalized_diff='-a\n+b\n',patchir_before=text,patchir_after=text,patchir_diff=minimal_diff(text,text))
    dirs=[]
    for profile in ('full','v1','v2'):
        d=tmp_path/profile;d.mkdir();dirs.append(d)
        for split in ('train','validation','test'):(d/(split+'.jsonl')).write_text(json.dumps(row)+'\n' if split=='train' and profile!='v2' else '')
    result=compare_v2(*dirs,tokenizer,tmp_path/'report',ablations=False)
    assert result['issues'] and result['missing_sample_ids']['v2']==['s']
