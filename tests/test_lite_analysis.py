import pytest
from patchdec_pipeline.lite_analysis import summarize, load_tokenizer

def test_summary_weighted_reductions_and_quantiles():
    result=summarize([{'full':10,'lite':5},{'full':100,'lite':90}])
    assert result['weighted_reduction']==pytest.approx(15/110)
    assert result['reduction']['mean']==pytest.approx(.3)
    assert result['reduction']['max']==.5

def test_tokenizer_missing_fails():
    with pytest.raises(FileNotFoundError): load_tokenizer('/missing/tokenizer.json')

def test_actual_tokenizer_pair_audit_and_identity(tmp_path):
    import json
    from pathlib import Path
    from patchdec_pipeline.lite_analysis import compare_profiles
    from patchir.lite import project_lite
    from patchir.minimal_diff import minimal_diff
    token=Path('/home/jiang/share/model/Qwen2.5-Coder-14B/tokenizer.json')
    if not token.exists(): pytest.skip('local actual tokenizer unavailable')
    text='define internal i32 @func0(ptr nonnull %a0) {\nr0:\n  ret i32 1\n}\n'
    projected,quality=project_lite(text)
    assert quality['success']
    full=tmp_path/'full';lite=tmp_path/'lite';full.mkdir();lite.mkdir()
    row=dict(sample_id='s',project='p',patch_id='p1',optimization='O1',assembly_normalized_before='a',assembly_normalized_after='b',source_normalized_diff='-a\n+b\n',patchir_before=text,patchir_after=text,patchir_diff=minimal_diff(text,text))
    lr=dict(row,patchir_before=projected,patchir_after=projected,patchir_diff=minimal_diff(projected,projected))
    for d,r in [(full,row),(lite,lr)]:
        for s in ('train','validation','test'):(d/(s+'.jsonl')).write_text(json.dumps(r)+'\n' if s=='train' else '')
    report=compare_profiles(full,lite,token,tmp_path/'report')
    assert report['counts']['common_samples']==1
    assert not report['structural_failures']
    assert report['overall']['before_tokens']['total_full']>report['overall']['before_tokens']['total_lite']
    lr['project']='different';(lite/'train.jsonl').write_text(json.dumps(lr)+'\n')
    with pytest.raises(ValueError,match='identity'): compare_profiles(full,lite,token,tmp_path/'bad')
