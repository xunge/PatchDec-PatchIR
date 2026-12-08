"""Conservative graph correspondence. Hints only; never semantic equivalence."""
from collections import Counter
from difflib import SequenceMatcher
from functools import lru_cache
import re
from .match_features import use_padding_addresses
from .control_context import ControlContext
from .ssa_roles import freeze_origin, feedback_pairs

# A lexer protects quoted strings. Actual operand classes and IDs are supplied
# by LLVM; no assumptions about vN/rN/aN spelling are made.
TOKEN = re.compile(r'[%@]"[^"]*"|[%@][-\w.$]+|"[^"]*"|!\d+|#\d+')

def prepare(function):
    import copy
    f=copy.deepcopy(function)
    for b in f['regions']:
        for n in b['instructions']:
            # LLVM supplies a clone with metadata attachments removed. Use it
            # only for correspondence; the original module retains contracts.
            text=n.get('model_text', n['text']).strip()
            if n['name']:
                text=text[len(n['ref'])+3:]
            locals={r['text'] for r in n['operand_refs'] if r['kind']!='constant'}
            constants={r['text']:r['match_constant'] for r in n['operand_refs'] if 'match_constant' in r}
            def token(m):
                word=m.group()
                if word in locals: return '%ref'
                if word in constants: return constants[word]
                # Numbering is not metadata/attribute identity. Preserve all of
                # it in actual LLVM output; this lexer is for matching only.
                if word.startswith('!'): return '!metadata'
                if word.startswith('#'): return '#attributes'
                return word
            n['match_shape']=TOKEN.sub(token,text)
            if 'phi_incoming' in n:
                # LLVM PHI operands omit predecessor blocks. Use explicit
                # incoming pairs, not printed label spelling or pair order.
                incoming=sorted(constant_key(p['value']) if p['value']['kind']=='constant' else '%ref'
                                for p in n['phi_incoming'])
                n['match_shape']='phi '+n['type']+' '+repr(incoming)
    return f

def constant_key(ref):
    return ref.get('match_constant',ref['text'])


def dependency_order(node, keys):
    # Incoming list order is not execution order. Values and predecessor edges
    # remain paired and untouched in the executable module.
    return tuple(sorted(keys,key=repr)) if 'phi_incoming' in node else tuple(keys)


def shape(node):
    return node['match_shape']


def _unique_pairs(left, right, key):
    lc, rc = Counter(map(key, left)), Counter(map(key, right))
    index = {key(v): i for i, v in enumerate(left) if lc[key(v)] == 1}
    return [(index[key(v)], j) for j, v in enumerate(right)
            if rc[key(v)] == 1 and key(v) in index]


def context_keys(function):
    nodes=[n for b in function['regions'] for n in b['instructions']]
    defs={n['uid']:n for n in nodes}
    by_id={n['id']:n for n in nodes}
    users={uid:[] for uid in defs}
    for n in nodes:
        for r in n['operand_refs']:
            if r['uid'] in users: users[r['uid']].append(shape(n))
    result={}
    for b in function['regions']:
        control=(b['loop_depth'],len(b['successors']),b['reachable'])
        for n in b['instructions']:
            data=dependency_order(n,(shape(defs[r['uid']]) if r['kind']=='instruction' else
                       '%region' if r['kind']=='block' else
                       r['uid'] if r['kind']=='argument' else constant_key(r)
                       for r in n['operand_refs']))
            clobber=n.get('memory_clobber')
            memory=shape(by_id[clobber]) if clobber in by_id else (
                'memory_phi' if clobber and clobber.endswith('.memory_phi') else clobber)
            result[n['id']]=(shape(n),data,tuple(sorted(users[n['uid']])),control,memory)
    return result


def expression_keys(function):
    nodes=[n for b in function['regions'] for n in b['instructions'] if n['name']]
    defs={n['uid']:n for n in nodes}
    @lru_cache(None)
    def key(uid,depth):
        n=defs[uid]
        if not depth: return (n['type'],shape(n))
        deps=dependency_order(n,(key(r['uid'],depth-1) if r['kind']=='instruction' else
                   '%region' if r['kind']=='block' else
                   r['uid'] if r['kind']=='argument' else constant_key(r)
                   for r in n['operand_refs']))
        return (n['type'],shape(n),deps)
    return {n['id']:key(n['uid'],2) for n in nodes}


def extend_region_pairs(left, right, pairs, control=None):
    """Resolve duplicate regions using already matched control-flow neighbors."""
    lp = {b['name']:set() for b in left}
    rp = {b['name']:set() for b in right}
    for b in left:
        for successor in b['successors']: lp[successor].add(b['name'])
    for b in right:
        for successor in b['successors']: rp[successor].add(b['name'])
    while True:
        used_l,used_r = {i for i,_ in pairs},{j for _,j in pairs}
        names = {right[j]['name']:left[i]['name'] for i,j in pairs}
        scores = {}
        for i,a in enumerate(left):
            if i in used_l: continue
            for j,b in enumerate(right):
                if j in used_r: continue
                if control and not control.compatible(i,j,pairs):continue
                exact=tuple(map(shape,a['instructions']))==tuple(map(shape,b['instructions']))
                def join(bb):
                    ns=bb['instructions']
                    return (tuple(n['type'] for n in ns[:-1]),shape(ns[-1])) if (
                        bb['loop_depth']>0 and len(ns)>1 and ns[-1]['opcode']=='br'
                        and all(n['opcode']=='phi' for n in ns[:-1])) else None
                relaxed=(a['loop_depth']==b['loop_depth'] and join(a) is not None and join(a)==join(b))
                if not exact and not relaxed: continue
                pred = len(lp[a['name']] & {names.get(p) for p in rp[b['name']]})
                succ = sum(x==names.get(y) for x,y in zip(a['successors'],b['successors']))
                if pred+succ and (exact or (pred>=2 and succ>=1)):
                    scores[i,j] = pred+succ
        added = False
        for (i,j),score in sorted(scores.items(),key=lambda x:(-x[1],x[0])):
            row = [s for (ii,_),s in scores.items() if ii==i]
            col = [s for (_,jj),s in scores.items() if jj==j]
            if (i not in used_l and j not in used_r and score==max(row)==max(col)
                    and row.count(score)==col.count(score)==1
                    and (control is None or control.compatible(i,j,pairs))):
                pairs.append((i,j));used_l.add(i);used_r.add(j);added=True
        if not added: return


def extend_edge_pairs(left, right, pairs, control=None):
    """Anchor edited regions by corresponding outgoing edges of matched blocks.

    Only same-shaped br/switch terminators provide edge roles. Candidates need
    shared non-PHI, non-terminator instructions and mutual unique support. This
    is correspondence evidence, not permission to rewrite a condition or edge.
    """
    li={b['name']:i for i,b in enumerate(left)}
    ri={b['name']:i for i,b in enumerate(right)}
    body=lambda b: Counter(assertion_anchor(n) for n in b['instructions'][:-1] if n['opcode']!='phi')
    lb,rb=list(map(body,left)),list(map(body,right))
    added_pairs=set()
    while True:
        used_l,used_r={i for i,_ in pairs},{j for _,j in pairs}
        support=Counter()
        for i,j in pairs:
            a,b=left[i],right[j]
            ta,tb=a['instructions'][-1],b['instructions'][-1]
            if ta['opcode'] not in ('br','switch') or shape(ta)!=shape(tb):
                continue
            if len(a['successors'])!=len(b['successors']):
                continue
            for x,y in zip(a['successors'],b['successors']):
                u,v=li[x],ri[y]
                if u in used_l or v in used_r or (control is None and left[u]['loop_depth']!=right[v]['loop_depth']):
                    continue
                if control and not control.compatible(u,v,pairs):continue
                shared=bool(lb[u] & rb[v])
                # A switch group is identified by all of its case positions
                # (including default) in the same-shaped terminator. Distinct
                # forwarding blocks can therefore be paired without guessing
                # among identical 'br label' bodies. Preserve edge multiplicity.
                # A return may become a forwarding edge to a shared cleanup
                # exit. It is still a corresponding case region; ret -> br
                # remains an explicit instruction change in the final diff.
                forwarding=lambda bb: len(bb['instructions'])==1 and (
                    bb['instructions'][0]['opcode']=='ret' or
                    (bb['instructions'][0]['opcode']=='br' and len(bb['successors'])==1))
                exits=(not left[u]['successors'] and not right[v]['successors']
                    and left[u]['instructions'][-1]['opcode']=='ret'
                    and shape(left[u]['instructions'][-1])==shape(right[v]['instructions'][-1]))
                group=(ta['opcode']=='switch' and ((forwarding(left[u]) and forwarding(right[v])) or exits)
                    and [k for k,z in enumerate(a['successors']) if z==x]==[k for k,z in enumerate(b['successors']) if z==y])
                if shared or group: support[u,v]+=1
        scores={(u,v):(votes,sum((lb[u]&rb[v]).values())) for (u,v),votes in support.items()}
        added=False
        for (u,v),score in sorted(scores.items(),key=lambda item:(-item[1][0],-item[1][1],item[0])):
            row=[s for (x,_),s in scores.items() if x==u]
            col=[s for (_,y),s in scores.items() if y==v]
            if (u not in used_l and v not in used_r and score==max(row)==max(col)
                    and row.count(score)==col.count(score)==1
                    and (control is None or control.compatible(u,v,pairs))):
                pairs.append((u,v));added_pairs.add((u,v))
                used_l.add(u);used_r.add(v);added=True
        if not added: return added_pairs


def argument_pairs(old, new):
    """Type/use-role anchors followed by unambiguous positional gaps.

    This is naming correspondence only. ABI positions are never reordered.
    Unequal ambiguous same-type gaps remain unmatched.
    """
    def profiles(f):
        uses={a['uid']:[] for a in f['arguments']}
        for b in f['regions']:
            for n in b['instructions']:
                for index,r in enumerate(n['operand_refs']):
                    if r['kind']=='argument':
                        # The role of an existing direct-call operand survives an
                        # appended parameter or a changed tail marker. Keep the
                        # complete call untouched in emitted IR.
                        refs=n['operand_refs']
                        role=(('direct-call',n['type'],refs[-1]['text'])
                              if n['opcode']=='call' and refs[-1]['kind']=='constant'
                              and refs[-1]['text'].startswith('@') else ('shape',shape(n)))
                        uses[r['uid']].append((role, index))
        return [(a['type'], tuple(sorted(uses[a['uid']]))) for a in f['arguments']]
    left,right=old['arguments'],new['arguments']
    lp,rp=profiles(old),profiles(new)
    pairs=[(i,j) for i,j in _unique_pairs(lp,rp,lambda x:x) if lp[i][1]]
    ul,ur={i for i,j in pairs},{j for i,j in pairs}
    # Inlining/unrolling changes use counts without changing argument roles.
    # Exact multiset anchors win first; then require unique nonempty role sets
    # on BOTH sides. Unused or same-role ambiguous arguments remain unmatched.
    role_set=lambda profile:(profile[0],tuple(sorted(set(profile[1]))))
    a=[(i,role_set(p)) for i,p in enumerate(lp) if i not in ul and p[1]]
    b=[(j,role_set(p)) for j,p in enumerate(rp) if j not in ur and p[1]]
    for i,j in _unique_pairs(a,b,lambda x:x[1]):
        x,y=a[i][0],b[j][0]
        pairs.append((x,y));ul.add(x);ur.add(y)
    # A sole remaining argument of a type has no competing candidate.
    a=[(i,x) for i,x in enumerate(left) if i not in ul]
    b=[(j,x) for j,x in enumerate(right) if j not in ur]
    for i,j in _unique_pairs(a,b,lambda x:x[1]['type']):
        pairs.append((a[i][0],b[j][0]))
    anchors=sorted(pairs)
    if [j for i,j in anchors]==sorted(j for i,j in anchors):
        bounds=[(-1,-1),*anchors,(len(left),len(right))]
        for (i,j),(k,l) in zip(bounds,bounds[1:]):
            if [a['type'] for a in left[i+1:k]]==[a['type'] for a in right[j+1:l]]:
                pairs.extend(zip(range(i+1,k),range(j+1,l)))
    return pairs


def phi_edge_pairs(left, right, mapping, old_refs, new_refs):
    """Match PHI results by preserved (predecessor, value) pairs, not arity.

    Duplicate edges count independently. Unknown values do not acquire an
    identity from their spelling. This only allocates names; all PHI inputs
    are subsequently emitted and verified by LLVM.
    """
    def edges(n, refs, after):
        def identity(r):
            if r['kind']=='constant': return ('constant',constant_key(r))
            name=refs.get(r['text'])
            if name is None: return ('unknown-after' if after else 'unknown-before',r['uid'])
            if after: return ('local',mapping[name]) if name in mapping else ('unmatched',name)
            return ('local',name)
        return Counter((identity(p['block']),identity(p['value'])) for p in n['phi_incoming'])
    scores={}
    for i,a in enumerate(left):
        if a['opcode']!='phi': continue
        for j,b in enumerate(right):
            if b['opcode']!='phi' or a['type']!=b['type']: continue
            common=sum((edges(a,old_refs,False)&edges(b,new_refs,True)).values())
            # A singleton PHI of this type in an already matched block
            # may anchor a cyclic PHI web through one confirmed incoming edge.
            # Same-type competitors still require two edges and mutual uniqueness.
            singleton=(sum(n['opcode']=='phi' and n['type']==a['type'] for n in left)==1
                       and sum(n['opcode']=='phi' and n['type']==b['type'] for n in right)==1)
            if common>=2 or (common==1 and singleton):scores[i,j]=common
    pairs=[]
    for (i,j),score in sorted(scores.items()):
        row=[s for (x,_),s in scores.items() if x==i]
        col=[s for (_,y),s in scores.items() if y==j]
        if score==max(row)==max(col) and row.count(score)==col.count(score)==1:
            pairs.append((i,j))
    return pairs


def assertion_anchor(node):
    # Diagnostic arguments are executable data, not LLVM metadata. Only this
    # matching hint ignores them; text, dependencies and emitted calls retain
    # every argument. Restrict to a known direct ABI and constant assertion.
    refs=node['operand_refs']
    if (node['opcode']=='call' and len(refs)==5
            and refs[-1]['text']=='@__assert_fail'
            and node['type']=='void'
            and all(r['kind']=='constant' for r in refs[:4])
            and (refs[0].get('match_constant') or
                 (refs[0].get('global_content')=='unavailable'
                  and refs[3].get('global_content')=='unavailable'))):
        # Known condition contents remain the strongest anchor even when a
        # source-level signature changes (e.g. an inserted function argument).
        # External symbols without contents require additional signature support.
        if refs[0].get('match_constant'):
            return ('assertion', constant_key(refs[0]))
        return ('external-assertion', constant_key(refs[0]), constant_key(refs[3]))
    return shape(node)


def align(before, after):
    """Return complete injective local name maps and auditable evidence."""
    maps, evidence = {}, []
    bf = {f['name']: prepare(f) for f in before['functions']}
    for original in after['functions']:
        af=prepare(original)
        if af['name'] not in bf:
            continue
        old = bf[af['name']]
        # Keep cached before functions pristine across calls/preparation.
        import copy
        old = copy.deepcopy(old)
        records = use_padding_addresses(old, af)
        if records:
            evidence.append({'function': af['name'], 'kind': 'layout_hint',
                'records': records, 'reason': 'padding-only record edit; byte-address correspondence, not equivalence'})
        mapping = {}
        ap=argument_pairs(old,af)
        arg_ids={}
        for i,j in ap:
            a,b=old['arguments'][i],af['arguments'][j]
            mapping[b['name']]=a['name'];arg_ids[b['uid']]=a['uid']
            evidence.append({'function':af['name'],'kind':'argument',
                'before':a['name'],'after':b['name'], 'before_index':i,'after_index':j,
                'reason':'type/use-role and sequence correspondence; ABI order preserved'})
        # Use aligned argument identities in expression keys. Unmatched new
        # arguments must not alias an old positional UID (e.g. inserted arg.3).
        for bb in af['regions']:
            for n in bb['instructions']:
                for r in n['operand_refs']:
                    if r['kind']=='argument': r['uid']=arg_ids.get(r['uid'],'after.'+r['uid'])
        left, right = old['regions'], af['regions']
        old_context, new_context = context_keys(old), context_keys(af)
        blockshape = lambda b: tuple(shape(n) for n in b['instructions'])
        control=ControlContext(left,right)
        # The executable entry cannot be stolen by a moved instruction shape.
        pairs = [(0,0)] if left and right else []
        used_l,used_r={i for i,j in pairs},{j for i,j in pairs}
        for i,j in _unique_pairs(left,right,blockshape):
            if i not in used_l and j not in used_r and control.compatible(i,j,pairs):
                pairs.append((i,j));used_l.add(i);used_r.add(j)
        edge_pairs=extend_edge_pairs(left,right,pairs,control)
        used_l,used_r={i for i,_ in pairs},{j for _,j in pairs}
        # Only mutual unambiguous best candidates become region hints.
        scores = {}
        for i, a in enumerate(left):
            if i in used_l:
                continue
            for j, b in enumerate(right):
                if j in used_r:continue
                context=control.assess(i,j,pairs)
                if not context['compatible']:continue
                sa, sb = blockshape(a), blockshape(b)
                score = SequenceMatcher(None, sa, sb, autojunk=False).ratio()
                if len(a['successors']) == len(b['successors']):
                    score += .1
                # Edited PHI joins can retain their control role independently
                # of a changed state type or number of incoming edges.
                join_support=(context['shared_phis']>=1 and context['succ']>=1 and context['pred']>=2)
                if score >= .6 or join_support:
                    scores[i, j] = score+context['support']
        for (i, j), score in sorted(scores.items(), key=lambda v: (-v[1], v[0])):
            row = [s for (ii, _), s in scores.items() if ii == i]
            col = [s for (_, jj), s in scores.items() if jj == j]
            if (i not in used_l and j not in used_r and score == max(row) == max(col)
                    and row.count(score) == col.count(score) == 1
                    and all(score-s>=.06 for s in row+col if s!=score)
                    and control.compatible(i,j,pairs)):
                pairs.append((i, j)); used_l.add(i); used_r.add(j)
        extend_region_pairs(left,right,pairs,control)
        edge_pairs.update(extend_edge_pairs(left,right,pairs,control))
        # Every accepted stage is revalidated against the complete anchor set.
        # Reject inconsistent hints instead of exporting confidence:false names.
        while True:
            valid=[(i,j) for i,j in pairs if control.compatible(i,j,[(x,y) for x,y in pairs if x!=i and y!=j])]
            if len(valid)==len(pairs):break
            pairs=valid
        for i, j in pairs:
            a, b = left[i], right[j]
            mapping[b['name']] = a['name']
            evidence.append({'function': af['name'], 'kind': 'region',
                             'before': a['name'], 'after': b['name'],
                             'confidence':control.assess(i,j,[(u,v) for u,v in pairs if u!=i and v!=j]),
                             'reason': ('matched predecessor edge and common instructions; not equivalence'
                                        if (i,j) in edge_pairs else 'structural correspondence; not equivalence')})
        # Match unique expressions across region boundaries before a local
        # opcode fallback can assign their names to newly inserted guards.
        old_keys,new_keys = expression_keys(old),expression_keys(af)
        all_old=[n for b in left for n in b['instructions'] if n['name']]
        all_new=[n for b in right for n in b['instructions'] if n['name']]
        old_locals={v['ref']:v['name'] for v in old['arguments']+all_old}
        new_locals={v['ref']:v['name'] for v in af['arguments']+all_new}
        old_definitions={n['name']:n for n in all_old}
        old_origin=lambda name:freeze_origin(name,old_definitions,old_locals)
        def operand_conflict(a,b):
            # PHIs have edge-paired rules; calls have explicit callee anchors
            # and may legitimately edit arguments. For ordinary SSA values,
            # a confirmed different definition vetoes weak spelling/order hints.
            if a['opcode'] in ('phi','call') or b['opcode'] in ('phi','call'):return False
            local=lambda r:r['kind'] in ('instruction','argument')
            ar,br=a['operand_refs'],b['operand_refs']
            if len(ar)!=len(br):return False
            if a['opcode'] in ('add','mul','and','or','xor') and a['opcode']==b['opcode']:
                ax=[old_origin(old_locals.get(r['text'])) for r in ar if local(r)]
                bx=[old_origin(mapping.get(new_locals.get(r['text']))) for r in br if local(r)]
                if len(ax)==len(bx) and ax and all(ax) and all(bx):return Counter(ax)!=Counter(bx)
            for x,y in zip(ar,br):
                if not local(x) or not local(y):continue
                before_name=old_locals.get(x['text']);after_name=new_locals.get(y['text'])
                if before_name is not None and after_name in mapping and old_origin(mapping[after_name])!=old_origin(before_name):return True
            return False
        global_pairs=_unique_pairs([(n,old_keys[n['id']]) for n in all_old],
                                   [(n,new_keys[n['id']]) for n in all_new],lambda item:item[1])
        used_old,used_new=set(),set()
        for x,y in global_pairs:
            a,b=all_old[x],all_new[y]
            if a['opcode']=='phi' or b['opcode']=='phi' or operand_conflict(a,b) or not control.nodes_compatible(a,b,pairs):continue
            mapping[b['name']]=a['name'];used_old.add(a['id']);used_new.add(b['id'])
            evidence.append({'function':af['name'],'kind':'instruction',
                'before':a['id'],'after':b['id'],'same_shape':True,
                'reason':'unique bounded SSA dependency key across regions; not equivalence'})
        # A block split can move one of several reads of the same address.
        # Preserve uniquely supported address/use/memory neighborhoods before
        # local shape matching assigns that read's name to an inserted guard.
        # This is only naming: neither loads nor memory effects are moved.
        def memory_key(n,keys,context):
            c=context[n['id']]
            # A newly inserted check can change successor count. Keep loop
            # depth/reachability, address, uses and memory-clobber support.
            return (keys[n['id']],c[:3],(c[3][0],c[3][2]),c[4])
        ac=[(n,memory_key(n,old_keys,old_context)) for n in all_old
            if n['opcode']=='load' and n['id'] not in used_old]
        bc=[(n,memory_key(n,new_keys,new_context)) for n in all_new
            if n['opcode']=='load' and n['id'] not in used_new]
        old_values={v['ref']:v['name'] for v in old['arguments']+all_old}
        new_values={v['ref']:v['name'] for v in af['arguments']+all_new}
        def pointer_correspondence(a,b):
            ar,br=a['operand_refs'][0],b['operand_refs'][0]
            # Bounded expressions can truncate different address roots. A use
            # role alone must not override an already established pointer pair.
            # Leave unanchored pointers to local/sequence matching below.
            if ar['kind']=='constant' or br['kind']=='constant':
                return ar['kind']==br['kind'] and constant_key(ar)==constant_key(br)
            old_pointer=old_values.get(ar['text'])
            new_pointer=new_values.get(br['text'])
            if old_pointer is None or new_pointer not in mapping: return None
            return mapping[new_pointer]==old_pointer
        for x,y in _unique_pairs(ac,bc,lambda item:item[1]):
            a,b=ac[x][0],bc[y][0]
            if pointer_correspondence(a,b) is not True or not control.nodes_compatible(a,b,pairs): continue
            mapping[b['name']]=a['name'];used_old.add(a['id']);used_new.add(b['id'])
            evidence.append({'function':af['name'],'kind':'instruction',
                'before':a['id'],'after':b['id'],'same_shape':True,
                'reason':'anchored pointer and unique load use/control/memory neighborhood across regions; not equivalence'})
        # Unique direct-call sites remain useful correspondence anchors
        # after a block split or edited arguments. Never infer equivalence
        # or move a call: all arguments, attributes and ordering survive.
        def direct_calls(nodes):
            return [n for n in nodes if n['opcode']=='call'
                and n['operand_refs'] and n['operand_refs'][-1]['kind']=='constant'
                and n['operand_refs'][-1]['text'].startswith('@')]
        ac,bc=direct_calls(all_old),direct_calls(all_new)
        call_key=lambda n:(n['type'],n['operand_refs'][-1]['text'],len(n['operand_refs']))
        for x,y in _unique_pairs(ac,bc,call_key):
            a,b=ac[x],bc[y]
            if a['id'] in used_old or b['id'] in used_new or not control.nodes_compatible(a,b,pairs): continue
            mapping[b['name']]=a['name'];used_old.add(a['id']);used_new.add(b['id'])
            evidence.append({'function':af['name'],'kind':'instruction',
                'before':a['id'],'after':b['id'],'same_shape':shape(a)==shape(b),
                'reason':'unique direct callee/result type/operand count; changed call retained, not equivalence'})
        def refs(f):
            values=f['arguments']+f['regions']+[n for bb in f['regions'] for n in bb['instructions'] if n['name']]
            return {v['ref']:v['name'] for v in values}
        old_refs,new_refs=refs(old),refs(af)
        for i, j in sorted(pairs):
            an=[n for n in left[i]['instructions'] if n['id'] not in used_old]
            bn=[n for n in right[j]['instructions'] if n['id'] not in used_new]
            nodepairs = _unique_pairs([(n,old_context[n['id']]) for n in an],
                                      [(n,new_context[n['id']]) for n in bn], lambda item:item[1])
            nodepairs=[(x,y) for x,y in nodepairs if an[x]['opcode']!='phi' and bn[y]['opcode']!='phi' and not (
                an[x]['opcode']==bn[y]['opcode']=='load'
                and pointer_correspondence(an[x],bn[y]) is False)]
            ul, ur = {i for i, _ in nodepairs}, {j for _, j in nodepairs}
            for x,y in phi_edge_pairs(an,bn,mapping,old_refs,new_refs):
                if x not in ul and y not in ur:
                    nodepairs.append((x,y));ul.add(x);ur.add(y)
            for x,y in _unique_pairs(an,bn,shape):
                if an[x]['opcode']=='phi' or bn[y]['opcode']=='phi':continue
                if x not in ul and y not in ur:
                    nodepairs.append((x,y)); ul.add(x); ur.add(y)
            # Repeated operations need order and already matched operand context.
            for block in SequenceMatcher(None, list(map(shape, an)), list(map(shape, bn)),
                                         autojunk=False).get_matching_blocks():
                for k in range(block.size):
                    x, y = block.a+k, block.b+k
                    if an[x]['opcode']=='phi' or bn[y]['opcode']=='phi':continue
                    if x not in ul and y not in ur:
                        nodepairs.append((x,y)); ul.add(x); ur.add(y)
            for x,y in nodepairs:
                a,b = an[x],bn[y]
                if operand_conflict(a,b) or not control.nodes_compatible(a,b,pairs):continue
                used_old.add(a['id']);used_new.add(b['id'])
                if a['name'] and b['name'] and a['type'] == b['type']:
                    mapping[b['name']] = a['name']
                evidence.append({'function': af['name'], 'kind':'instruction',
                    'before':a['id'], 'after':b['id'],
                    'same_shape':shape(a)==shape(b),
                    'data_operands_before':a['operands'], 'data_operands_after':b['operands'],
                    'memory_before':a.get('memory_clobber'), 'memory_after':b.get('memory_clobber'),
                    'reason':'data/use/control/memory neighborhood, shape and sequence; not equivalence'})
        # Local anchors (especially loop PHIs) distinguish expressions
        # whose bounded recursive shapes were ambiguous. Propagate exact
        # operand correspondence before edited-opcode fallback can steal
        # a moved comparison's name for a new guard.
        def eligible(n):
            return (n['name'] and n['opcode'] not in ('phi','alloca','freeze')
                    and not n['reads_memory'] and not n['writes_memory'] and not n['side_effects'])
        def anchored_key(n, refs, after):
            operands=[]
            for r in n['operand_refs']:
                if r['kind']=='constant': operands.append(('constant',constant_key(r)))
                else:
                    name=refs.get(r['text'])
                    if name is None or (after and name not in mapping): return None
                    operands.append(('local',mapping[name] if after else name))
            return (n['type'],shape(n),tuple(operands))
        while True:
            phi_progress=False
            for i,j in sorted(pairs):
                an=[n for n in left[i]['instructions'] if n['id'] not in used_old]
                bn=[n for n in right[j]['instructions'] if n['id'] not in used_new]
                for x,y in phi_edge_pairs(an,bn,mapping,old_refs,new_refs):
                    a,b=an[x],bn[y]
                    if a['id'] in used_old or b['id'] in used_new:continue
                    mapping[b['name']]=a['name'];used_old.add(a['id']);used_new.add(b['id']);phi_progress=True
                    evidence.append({'function':af['name'],'kind':'instruction','before':a['id'],
                        'after':b['id'],'same_shape':shape(a)==shape(b),
                        'reason':'iterated same-type PHI with preserved predecessor/value pairs; not equivalence'})
            an=[(n,anchored_key(n,old_refs,False)) for n in all_old if n['id'] not in used_old and eligible(n)]
            bn=[(n,anchored_key(n,new_refs,True)) for n in all_new if n['id'] not in used_new and eligible(n)]
            an=[x for x in an if x[1] is not None];bn=[x for x in bn if x[1] is not None]
            extra=[(x,y) for x,y in _unique_pairs(an,bn,lambda item:item[1]) if control.nodes_compatible(an[x][0],bn[y][0],pairs)]
            if not extra and not phi_progress: break
            for x,y in extra:
                a,b=an[x][0],bn[y][0]
                if operand_conflict(a,b) or not control.nodes_compatible(a,b,pairs):continue
                mapping[b['name']]=a['name'];used_old.add(a['id']);used_new.add(b['id'])
                evidence.append({'function':af['name'],'kind':'instruction',
                    'before':a['id'],'after':b['id'],'same_shape':True,
                    'reason':'unique exact operands anchored by matched SSA definitions; not equivalence'})
        # Two confirmed PHI consumer/edge roles identify an edited recurrence
        # even when one digit-producing expression has genuinely changed.
        for x,y,score in feedback_pairs(all_old,all_new,mapping,old_refs,new_refs,
                {b['ref']:b['name'] for b in left},{b['ref']:b['name'] for b in right}):
            a,b=all_old[x],all_new[y]
            if a['id'] in used_old or b['id'] in used_new or not control.nodes_compatible(a,b,pairs):continue
            mapping[b['name']]=a['name'];used_old.add(a['id']);used_new.add(b['id'])
            evidence.append({'function':af['name'],'kind':'instruction','before':a['id'],'after':b['id'],
                'same_shape':shape(a)==shape(b),'feedback_support':list(score),
                'reason':'two matched PHI feedback/exit roles and shared SSA input; changed operands retained, not equivalence'})
        # Edited integer operations can retain their result names without
        # pretending that sext/zext or overflow flags are equivalent. Restrict
        # to matched blocks and uniquely corresponding full operands/types.
        def edited_integer_key(n, refs, after):
            if n['opcode'] not in ('sext','zext','add','sub','mul','shl'): return None
            skeleton=re.sub(r'^(sext|zext) ', 'integer_extend ', shape(n))
            skeleton=re.sub(r'^(add|sub|mul|shl) (?:(?:nuw|nsw) )*',r'\1 ',skeleton)
            operands=[]
            for r in n['operand_refs']:
                if r['kind']=='constant': operands.append(('constant',constant_key(r)))
                else:
                    name=refs.get(r['text'])
                    if name is None or (after and name not in mapping): return None
                    operands.append(('local',mapping[name] if after else name))
            if n['opcode'] in ('add','mul'): operands.sort()
            return (n['type'],skeleton,tuple(operands))
        for i,j in sorted(pairs):
            while True:
                an=[(n,edited_integer_key(n,old_refs,False)) for n in left[i]['instructions'] if n['name'] and n['id'] not in used_old]
                bn=[(n,edited_integer_key(n,new_refs,True)) for n in right[j]['instructions'] if n['name'] and n['id'] not in used_new]
                an=[x for x in an if x[1] is not None];bn=[x for x in bn if x[1] is not None]
                extra=_unique_pairs(an,bn,lambda item:item[1])
                if not extra: break
                for x,y in extra:
                    a,b=an[x][0],bn[y][0]
                    mapping[b['name']]=a['name'];used_old.add(a['id']);used_new.add(b['id'])
                    evidence.append({'function':af['name'],'kind':'instruction',
                        'before':a['id'],'after':b['id'],'same_shape':shape(a)==shape(b),
                        'reason':'local integer edit with corresponding operands; opcode/flags retained, not equivalence'})
        # Weak edited-opcode correspondence is deliberately last, after all
        # shared computations have had a chance to retain their names.
        for i,j in sorted(pairs):
            an=[n for n in left[i]['instructions'] if n['id'] not in used_old]
            bn=[n for n in right[j]['instructions'] if n['id'] not in used_new]
            for x,y in _unique_pairs(an,bn,lambda n:(n['opcode'],n['type'])):
                a,b=an[x],bn[y]
                if a['opcode']=='phi' or operand_conflict(a,b) or not control.nodes_compatible(a,b,pairs):continue
                if a['name'] and b['name']:
                    mapping[b['name']]=a['name'];used_old.add(a['id']);used_new.add(b['id'])
                    evidence.append({'function':af['name'],'kind':'instruction',
                        'before':a['id'],'after':b['id'],'same_shape':shape(a)==shape(b),
                        'reason':'remaining unique local opcode/type; not equivalence'})
        for (i,j),conflicts in sorted(control.rejected.items()):
            evidence.append({'function':af['name'],'kind':'region_rejected','before':left[i]['name'],
                'after':right[j]['name'],'reason':'; '.join(conflicts)})
        names = [a['name'] for a in af['arguments']]
        for b in right:
            names.append(b['name'])
            names.extend(n['name'] for n in b['instructions'] if n['name'])
        for name in names:
            if name not in mapping:
                target='new_' + name
                while target in mapping.values(): target='new_'+target
                mapping[name] = target
        if len(set(mapping.values())) != len(mapping):
            raise ValueError('alignment produced duplicate names')
        maps[af['name']] = mapping
    return maps, evidence


def region_layout(before, after, maps):
    """Pair-dependent presentation order; no edges or instructions change.

    Matched blocks keep before order. New blocks follow their nearest matched
    dominator, in after traversal order; new shared return exits go after the
    matched regions. Disconnected/ambiguous blocks go last.
    Always keep the actual after entry first regardless of matching quality.
    """
    old = {f['name']: f for f in before['functions']}
    orders = {}
    for f in after['functions']:
        if f['name'] not in maps or not f['regions']:
            continue
        mapping = maps[f['name']]
        ranks = {b['name']: i for i,b in enumerate(old[f['name']]['regions'])}
        blocks = {b['name']: b for b in f['regions']}
        predecessors={name:set() for name in blocks}
        for b in f['regions']:
            for successor in b['successors']: predecessors[successor].add(b['name'])

        def position(b):
            name = b['name']
            if mapping[name] in ranks:
                return ranks[mapping[name]], 0
            # New shared exits read more clearly after existing caller regions,
            # not beside an early common dominator. Never reorder matched blocks.
            shared_return=(len(predecessors[name])>1 and b['instructions'][-1]['opcode']=='ret')
            assertion_exit=(b['instructions'][-1]['opcode']=='unreachable' and
                any(n['opcode']=='call' and len(n['operand_refs'])==5 and
                    n['operand_refs'][-1]['text']=='@__assert_fail' and
                    n['operand_refs'][0].get('match_constant') for n in b['instructions']))
            if not b['successors'] and (shared_return or assertion_exit):
                return len(ranks), 1
            seen = {name}
            parent = b.get('dominator')
            while parent in blocks and parent not in seen:
                seen.add(parent)
                if mapping[parent] in ranks:
                    return ranks[mapping[parent]], 1
                parent = blocks[parent].get('dominator')
            return len(ranks), 1

        entry, *rest = f['regions']
        ordered = [entry, *sorted(rest, key=position)]
        orders[f['name']] = [mapping[b['name']] for b in ordered]
    return orders
