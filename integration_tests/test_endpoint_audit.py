import json
from pathlib import Path
from patchdec_pipeline.common import full_diff,file_sha
from patchdec_pipeline.minimal import audit_minimal

def test_minimal_audit_detects_shared_raw_endpoint_even_with_distinct_task_inputs(tmp_path):
    a={'sample_id':'a','project':'p','patch_id':'one','optimization':'O0',
       'source_before':'shared raw endpoint','source_after':'raw after a',
       'source_normalized_before':'before a\n','source_normalized_after':'after a\n',
       'assembly_raw_before':'raw a','assembly_raw_after':'raw b',
       'assembly_normalized_before':'asm a','assembly_normalized_after':'asm b',
       'patchir_before':'PIR a\n','patchir_after':'PIR b\n'}
    a['source_normalized_diff']=full_diff(a['source_normalized_before'],a['source_normalized_after'])
    a['patchir_diff']=full_diff(a['patchir_before'],a['patchir_after'])
    b={k:v+' different' for k,v in a.items()};b.update(sample_id='b',project='p',patch_id='two',optimization='O3',source_before=a['source_before'])
    for prefix in ('source_normalized','patchir'):
        b[prefix+'_before']='different before\n';b[prefix+'_after']='different after\n';b[prefix+'_diff']=full_diff(b[prefix+'_before'],b[prefix+'_after'])
    splits={'train':[a],'validation':[b],'test':[]}
    for s,rows in splits.items():(tmp_path/(s+'.jsonl')).write_text(''.join(json.dumps(r)+'\n' for r in rows))
    (tmp_path/'manifest.json').write_text(json.dumps({'variants':{s:len(r) for s,r in splits.items()},'files':{s+'.jsonl':file_sha(tmp_path/(s+'.jsonl')) for s in splits}}))
    report=audit_minimal(tmp_path)
    assert any('raw source endpoint' in issue['error'] for issue in report['issues'])
