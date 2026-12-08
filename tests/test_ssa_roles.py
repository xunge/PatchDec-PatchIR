"""Real O3 SSA role correspondence, without sample-number rules."""
import json
from pathlib import Path
from patchir.align import align

FIXTURE=Path(__file__).parent/'fixtures/decode_index_o3'
def pair():return [json.loads((FIXTURE/(s+'.json')).read_text()) for s in ('before','after')]
def nodes(f):return [n for b in f['regions'] for n in b['instructions']]
def function(data):return data['functions'][0]
def accumulator(f):
    defs={n['ref']:n for n in nodes(f) if n['name']}
    return next(n for n in nodes(f) if n['opcode']=='add' and any(defs.get(r['text'],{}).get('opcode')=='mul' for r in n['operand_refs']))

def test_freeze_removed_still_corresponds_comparison_and_range_offset():
    a,b=pair();x,y=function(a),function(b);m,_=align(a,b);m=m[x['name']]
    compare=lambda f:next(n for n in f['regions'][0]['instructions'] if n['opcode']=='icmp')
    assert m[compare(y)['name']]==compare(x)['name']
    offset=lambda f:next(n for n in nodes(f) if n['opcode']=='add' and n['type']=='i8')
    # There are two After byte offsets: only the nonloop guard corresponds.
    offset=lambda f:next(n for block in f['regions'] if block['loop_depth']==0 for n in block['instructions'] if n['opcode']=='add' and n['type']=='i8')
    assert m[offset(y)['name']]==offset(x)['name']
    assert sum(n['opcode']=='freeze' for n in nodes(x))==1
    assert sum(n['opcode']=='freeze' for n in nodes(y))==0

def test_edited_accumulator_preserves_loop_and_exit_phi_role():
    a,b=pair();x,y=function(a),function(b);m,e=align(a,b)
    assert m[x['name']][accumulator(y)['name']]==accumulator(x)['name']
    assert any('PHI feedback' in q.get('reason','') for q in e)

def test_feedback_cannot_override_without_shared_input():
    a,b=pair();x,y=function(a),function(b)
    n=accumulator(y)
    # Same named PHI users alone do not identify an unrelated computation.
    n['operand_refs']=[{'kind':'constant','text':'7','uid':'7'},{'kind':'constant','text':'9','uid':'9'}]
    n['text']='  '+n['ref']+' = add i64 7, 9';n['model_text']=n['text']
    m,_=align(a,b)
    assert m[x['name']][n['name']].startswith('new_')
