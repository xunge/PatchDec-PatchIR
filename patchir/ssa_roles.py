"""Extra SSA naming evidence. No instruction is rewritten or declared equivalent."""
from collections import Counter


def freeze_origin(name,definitions,refs):
    """Origin for correspondence only: freeze remains explicit in native output.

    Removing/inserting freeze changes poison semantics. Looking through it may
    identify the *edited user's role*, never permit folding either definition.
    """
    seen=set()
    while name in definitions and name not in seen:
        seen.add(name);n=definitions[name]
        if n['opcode']!='freeze' or len(n['operand_refs'])!=1:break
        parent=refs.get(n['operand_refs'][0]['text'])
        if parent is None:break
        name=parent
    return name


def feedback_pairs(left,right,mapping,old_refs,new_refs,old_blocks,new_blocks):
    """An edited recurrence needs two independently matched PHI users and input.

    Exact (consumer identity, predecessor identity) roles include loop backedge
    and exit merge uses. Duplicate edges to one PHI count as one consumer.
    Unknown values/blocks never contribute support. Mutual unique best only.
    """
    def roles(nodes,refs,after):
        result={}
        for n in nodes:
            if n['opcode']!='phi':continue
            consumer=refs.get(n['ref'])
            if after:consumer=mapping.get(consumer)
            if consumer is None:continue
            for p in n['phi_incoming']:
                value=refs.get(p['value']['text']);pred=(new_blocks if after else old_blocks).get(p['block']['text'])
                if after:pred=mapping.get(pred)
                if value is not None and pred is not None:result.setdefault(value,set()).add((consumer,pred))
        return result
    lr,rr=roles(left,old_refs,False),roles(right,new_refs,True)
    def inputs(n,refs,after):
        vals=[]
        for r in n['operand_refs']:
            if r['kind'] not in ('instruction','argument'):continue
            name=refs.get(r['text'])
            if after:name=mapping.get(name)
            if name is not None:vals.append(name)
        return Counter(vals)
    used=set(mapping.values());scores={}
    for i,a in enumerate(left):
        if not a['name'] or a['name'] in used or a['opcode'] not in ('add','sub','mul','and','or','xor'):continue
        for j,b in enumerate(right):
            if not b['name'] or b['name'] in mapping or (a['opcode'],a['type'])!=(b['opcode'],b['type']):continue
            common=lr.get(a['name'],set())&rr.get(b['name'],set())
            if len({consumer for consumer,pred in common})<2:continue
            shared=sum((inputs(a,old_refs,False)&inputs(b,new_refs,True)).values())
            if shared:scores[i,j]=(len(common),shared)
    result=[]
    for (i,j),score in scores.items():
        row=[s for (x,y),s in scores.items() if x==i];col=[s for (x,y),s in scores.items() if y==j]
        if score==max(row)==max(col) and row.count(score)==col.count(score)==1:result.append((i,j,score))
    return result
