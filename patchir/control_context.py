"""Control evidence for naming hints, not an equivalence test.

All relationships use LLVM block identities. Backedges are excluded only from
call-position paths so successive loop iterations do not erase phase identity.
Unknown/removed/duplicated calls never become negative evidence.
"""
from collections import Counter, deque


def calls(block):
    return [(n['type'],n['operand_refs'][-1]['text'],len(n['operand_refs']))
            for n in block['instructions'] if n['opcode']=='call' and n['operand_refs']
            and n['operand_refs'][-1]['kind']=='constant'
            and n['operand_refs'][-1]['text'].startswith('@')
            and not n['operand_refs'][-1]['text'].startswith('@llvm.')]


class Graph:
    def __init__(self, blocks):
        self.blocks=blocks
        self.index={b['name']:i for i,b in enumerate(blocks)}
        self.node_blocks={n['id']:i for i,b in enumerate(blocks) for n in b['instructions']}
        self.pred=[set() for _ in blocks]
        self.succ=[{self.index[x] for x in b['successors']} for b in blocks]
        for i,ss in enumerate(self.succ):
            for j in ss:self.pred[j].add(i)
        def ancestors(key,i):
            seen=set();p=blocks[i].get(key)
            while p in self.index and self.index[p] not in seen:
                j=self.index[p];seen.add(j);p=blocks[j].get(key)
            return seen
        self.dom=[ancestors('dominator',i) for i in range(len(blocks))]
        self.postdom=[ancestors('postdominator',i) for i in range(len(blocks))]
        self.backedges={(i,j) for i,ss in enumerate(self.succ) for j in ss if j==i or j in self.dom[i]}
        forward=[ss-{j for x,j in self.backedges if x==i} for i,ss in enumerate(self.succ)]
        self.reach=[];self.distance=[]
        for i in range(len(blocks)):
            distances={i:0};q=deque([i])
            while q:
                k=q.popleft()
                for j in forward[k]:
                    if j not in distances:distances[j]=distances[k]+1;q.append(j)
            self.distance.append(distances);self.reach.append(set(distances)-{i})
        self.call_sites={}
        for i,b in enumerate(blocks):
            for key in calls(b):self.call_sites.setdefault(key,[]).append(i)
        self.roles=[]
        for i,b in enumerate(blocks):
            self.roles.append((any(y==i for x,y in self.backedges),
                               any(x==i for x,y in self.backedges),
                               any(blocks[j]['loop_depth']<b['loop_depth'] for j in self.succ[i])))

    def relation(self,i,anchor):
        if i==anchor:return 'at'
        before=anchor in self.reach[i];after=i in self.reach[anchor]
        return 'before' if before and not after else 'after' if after and not before else 'unknown'


class ControlContext:
    def __init__(self,left,right):
        self.left=Graph(left);self.right=Graph(right)
        self.anchors=[(key,x[0],self.right.call_sites[key][0]) for key,x in self.left.call_sites.items()
                      if len(x)==1 and len(self.right.call_sites.get(key,[]))==1]
        self.rejected={}

    def assess(self,i,j,pairs=()):
        a,b=self.left,self.right;reasons=[];conflicts=[];support=0.;distance_support=0.
        for key,x,y in self.anchors:
            ra,rb=a.relation(i,x),b.relation(j,y)
            if {ra,rb}=={'before','after'}:conflicts.append('opposite control position around '+key[1])
            if ra==rb and ra in ('before','after','at'):
                distance_support+=1
                da=(a.distance[i].get(x) if ra=='before' else a.distance[x].get(i,0))
                db=(b.distance[j].get(y) if rb=='before' else b.distance[y].get(j,0))
                if da==db:support+=.025
        names={y:x for x,y in pairs}
        pred=sum(names.get(y) in a.pred[i] for y in b.pred[j])
        succ=sum(names.get(y) in a.succ[i] for y in b.succ[j])
        support+=min(pred,3)*.12+min(succ,2)*.18
        for title,aa,bb in [('dominator',a.dom,b.dom),('postdominator',a.postdom,b.postdom)]:
            agrees=sum(names.get(y) in aa[i] for y in bb[j] if y in names)
            if agrees:support+=min(agrees,2)*.04
            # Only a reversal around a confirmed anchor is contradictory;
            # immediate-parent changes from splitting a block are allowed.
            for x,y in pairs:
                if (x in aa[i] and j in bb[y]) or (i in aa[x] and y in bb[j]):
                    conflicts.append(title+' ordering reversal');break
        if a.roles[i]==b.roles[j]:support+=.04
        # Loop changes are soft evidence, never a blanket loop-depth rejection.
        types=lambda block:Counter(n['type'] for n in block['instructions'] if n['opcode']=='phi')
        shared_phis=sum((types(a.blocks[i])&types(b.blocks[j])).values())
        if shared_phis: support+=min(shared_phis,2)*.04
        if pred:reasons.append('matched predecessors:'+str(pred))
        if succ:reasons.append('matched successors:'+str(succ))
        if shared_phis:reasons.append('same-type PHIs:'+str(shared_phis))
        if distance_support:reasons.append('call-position anchors:'+str(int(distance_support)))
        if conflicts:self.rejected[i,j]=sorted(set(conflicts))
        return {'compatible':not conflicts,'support':support,'pred':pred,'succ':succ,
                'shared_phis':shared_phis,'reasons':reasons,'conflicts':sorted(set(conflicts))}

    def compatible(self,i,j,pairs=()):return self.assess(i,j,pairs)['compatible']

    def nodes_compatible(self,a,b,pairs=()):
        return self.compatible(self.left.node_blocks[a['id']],self.right.node_blocks[b['id']],pairs)
