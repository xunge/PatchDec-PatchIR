"""Real LLVM18 analysis: identities are checked by roles, never diff size."""
import json
from pathlib import Path
from patchir.align import align

FIXTURE=Path(__file__).parent/'fixtures/context_parse_object'

def analyses():
    return [json.loads((FIXTURE/(s+'.json')).read_text()) for s in ('before','after')]

def blocks(f):return {b['name']:b for b in f['regions']}

def call_block(f,callee):
    return next(b for b in f['regions'] if any(n['opcode']=='call' and
        n['operand_refs'][-1]['text']=='@'+callee for n in b['instructions']))

def test_real_join_keeps_pointer_phis_despite_changed_third_type():
    a,b=analyses();old,new=a['functions'][0],b['functions'][0]
    join=lambda f:next(x for x in f['regions'] if [n['type'] for n in x['instructions'] if n['opcode']=='phi']==['ptr','ptr','i32' if f is old else 'i1'])
    x,y=join(old),join(new);m,e=align(a,b);m=m['parse_object']
    assert m[y['name']]==x['name']
    for p,q in zip(x['instructions'][:2],y['instructions'][:2]):assert m[q['name']]==p['name']
    assert m[y['instructions'][2]['name']].startswith('new_')

def test_repeated_whitespace_guard_cannot_cross_parse_calls():
    a,b=analyses();old,new=a['functions'][0],b['functions'][0]
    old_call=call_block(old,'parse_value');new_call=call_block(new,'parse_string')
    old_guard=next(blocks(old)[s] for s in old_call['successors'] if blocks(old)[s]['instructions'][0]['opcode']=='load')
    predecessors=[q for q in new['regions'] if new_call['name'] in q['successors']]
    guard=next(q for q in predecessors if any(n['opcode']=='load' and n['type']=='ptr' for n in q['instructions']))
    m,e=align(a,b);m=m['parse_object']
    assert m[guard['name']]!=old_guard['name']
    assert m[guard['instructions'][-3]['name']]!=old_guard['instructions'][0]['name']
    assert any(x['kind']=='region_rejected' for x in e)

def test_phi_without_preserved_inputs_is_not_named_by_remaining_opcode():
    a,b=analyses()
    f=b['functions'][0]
    join=next(x for x in f['regions'] if [n['type'] for n in x['instructions'] if n['opcode']=='phi']==['ptr','ptr','i1'])
    phi=join['instructions'][0]
    null={'kind':'constant','text':'null','uid':'null'}
    for p in phi['phi_incoming']:p['value']=dict(null)
    phi['operand_refs']=[dict(null) for _ in phi['operand_refs']]
    m,e=align(a,b)
    assert m['parse_object'][phi['name']].startswith('new_')

def test_control_paths_cut_loop_backedges_without_hiding_calls():
    from patchir.control_context import ControlContext
    def block(name,succ,dom=None,call=None):
        node={'opcode':'br','type':'void','operand_refs':[],'id':name+'.term'}
        nodes=[node]
        if call:nodes.insert(0,{'opcode':'call','type':'i32','operand_refs':[{'kind':'constant','text':'@'+call}],'id':name+'.call'})
        return dict(name=name,successors=succ,dominator=dom,loop_depth=1,instructions=nodes)
    bs=[block('entry',['head']),block('head',['pre'],'entry'),block('pre',['invoke'],'head'),
        block('invoke',['post'],'pre','work'),block('post',['head'],'invoke')]
    c=ControlContext(bs,bs)
    assert not c.compatible(4,2)  # after and before work in one iteration
    assert c.compatible(4,4)
    # A missing or repeated call cannot be invented as a unique anchor.
    import copy
    other=copy.deepcopy(bs);other[2]['instructions'].insert(0,dict(other[3]['instructions'][0],id='other'))
    assert ControlContext(bs,other).anchors==[]

def test_dominator_anchor_reversal_rejected_but_inserted_parent_allowed():
    from patchir.control_context import ControlContext
    import copy
    a,b=analyses();left,right=a['functions'][0]['regions'],b['functions'][0]['regions']
    c=ControlContext(left,right)
    anchor=(0,0)
    # Entry versus a proper descendant is allowed when there is no reversal.
    assert c.assess(1,1,[anchor])['compatible']
    assert not c.assess(0,1,[(1,0)])['compatible']

def test_ambiguous_regions_remain_new_instead_of_tie_break_numbering():
    import copy
    a,b=analyses()
    # Disconnected identical cloned guards have no distinct control context.
    for data in (a,b):
        f=data['functions'][0];prototype=copy.deepcopy(f['regions'][0])
        for k in range(2):
            z=copy.deepcopy(prototype);z.update(name='isolated'+str(k),ref='%isolated'+str(k),uid='isolated'+str(k),successors=[],reachable=False)
            z.pop('dominator',None);z.pop('postdominator',None)
            z['instructions']=[dict(z['instructions'][-1],id=z['name']+'.term',name='',opcode='unreachable',text='unreachable',model_text='unreachable',operand_refs=[],operands=[])]
            f['regions'].append(z)
    m,_=align(a,b)
    assert m['parse_object']['isolated0'].startswith('new_')
    assert m['parse_object']['isolated1'].startswith('new_')

def test_changed_confirmed_operand_does_not_inherit_remaining_opcode_identity():
    import test_pipeline
    old='declare void @sink(i32)\ndefine i32 @f(i32 %a, i64 %b) { %q=trunc i64 %b to i32\ncall void @sink(i32 %q)\n%v=add i32 %a, 1\nret i32 %v }'
    helper=test_pipeline.PipelineTests()
    _,a=helper.norm(old)
    _,b=helper.norm(old.replace('add i32 %a, 1','add i32 %q, 2'))
    node=lambda data:next(n for f in data['functions'] for bb in f['regions'] for n in bb['instructions'] if n['opcode']=='add')
    x,y=node(a),node(b);m,_=align(a,b)
    assert m['f'][y['name']].startswith('new_')
    # Editing a constant while retaining the confirmed operand is still an edit
    # to the same computation, not a forced loss of identity.
    _,c=helper.norm(old.replace('add i32 %a, 1','add i32 %a, 2'))
    m,_=align(a,c);assert m['f'][node(c)['name']]==x['name']

def test_ssa_context_uses_matched_dominance_anchors():
    from patchir.control_context import ControlContext
    a,b=analyses();left,right=a['functions'][0]['regions'],b['functions'][0]['regions']
    c=ControlContext(left,right)
    # Without calls, only established dominance anchors distinguish reversal.
    c.anchors=[]
    old_node=left[0]['instructions'][0];new_node=right[1]['instructions'][0]
    assert not c.nodes_compatible(old_node,new_node,[(1,0)])

def test_unique_shapes_cannot_steal_entry_or_reverse_dominance():
    import test_pipeline
    source='''define void @f(ptr %p) {
e: store volatile i32 1, ptr %p
br label %middle
middle: store volatile i32 2, ptr %p
br label %exit
exit: ret void
}'''
    changed=source.replace('i32 1,','i32 999,').replace('i32 2,','i32 1,').replace('i32 999,','i32 2,')
    helper=test_pipeline.PipelineTests()
    _,a=helper.norm(source,'patchir-emit');_,b=helper.norm(changed,'patchir-emit')
    m,e=align(a,b)
    old=a['functions'][0]['regions'];new=b['functions'][0]['regions']
    assert m['f'][new[0]['name']]==old[0]['name']
    assert all(x['confidence']['compatible'] for x in e if x['kind']=='region')
