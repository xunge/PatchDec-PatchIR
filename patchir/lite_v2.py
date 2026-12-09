"""Independent, opt-in, non-executable abstraction of aligned Full PIR.

No CFG/SSA matching or native module mutation. Full and Lite V1 stay frozen.
"""
from collections import Counter
import re
from . import lite as v1
from .minimal_diff import minimal_diff, edit_distance

PROFILE_VERSION='2.0-experimental'
RULE_VERSION='1'
RULES=('strip-inferred-attributes','strip-lifetime-intrinsics','abstract-arithmetic-flags',
       'normalize-memory-intrinsics','normalize-address-expressions')
WARNING='Abstract training view: lifetime and arithmetic constraints may be omitted; not executable LLVM IR or a semantic-equivalence claim.'


def canonical_rules(rules):
    rules=tuple(rules)
    if len(set(rules))!=len(rules) or set(rules)-set(RULES):raise ValueError('unknown or duplicate V2 rules')
    return tuple(r for r in RULES if r in rules)


def split_top(text,delimiter=','):
    tokens=v1._tokens(text);v1._pairs(tokens)
    depth=0;start=0;out=[]
    for t in tokens:
        w=t.group()
        if w in ('(','[','{','<'):depth+=1
        elif w in (')',']','}','>'):depth-=1
        elif w==delimiter and depth==0:out.append(text[start:t.start()].strip());start=t.end()
    return out+[text[start:].strip()]


def _parser_view(text):
    # Only adapt the two documented custom V2 opcode spellings to the existing
    # read-only structural parser. This is never native IR or an LLVM verifier.
    lines=[]
    for line in text.splitlines(keepends=True):
        line=re.sub(r'^(\s*)(memset|memcpy|memmove)\(',r'\1call void @lite.\2(',line)
        line=re.sub(r'^(\s*%[^=]+?=\s*)addr\.calc(?=[.(])',r'\1addr',line)
        lines.append(line)
    return ''.join(lines)


def validate_graph(text):
    issues=[];counts=Counter()
    try:
        view=_parser_view(text);edits=[]
        v1._pairs(v1._tokens(view))
        # LLVM type identifiers and SSA values have separate namespaces. Mask
        # only syntactic type positions for the read-only SSA reference scan;
        # a value with the very same spelling still needs a definition.
        type_ops={'define','load','store','alloca','getelementptr','phi','ret','extractvalue','insertvalue','va_arg','to','call','invoke','callbr'}
        position=0
        for line in view.splitlines(keepends=True):
            ts=v1._tokens(line);words=[t.group() for t in ts]
            for i,w in enumerate(words):
                if not w.startswith('%'):continue
                prev=words[i-1] if i else '';following=words[i+1] if i+1<len(words) else ''
                j=i-1
                while j>=0 and words[j] in ('inbounds','volatile','atomic','noundef','nonnull','fastcc','ccc'):j-=1
                k=i+1
                while k<len(words) and words[k]=='*':k+=1
                pointer_type=(following=='*' and k<len(words) and (words[k].startswith(('%','@')) or words[k] in ('null','undef','poison')))
                typed=(following.startswith(('%','@')) or following in ('undef','poison','zeroinitializer','null') or pointer_type
                       or (j>=0 and words[j] in type_ops) or prev=='x'
                       or (prev=='(' and i>=2 and words[i-2] in ('getelementptr','inbounds','byval','byref','sret','inalloca','preallocated','elementtype')))
                # Assignment LHS is always a value identity, regardless of the
                # previous line's opcode or the name used by a type declaration.
                if typed and following!='=':edits.append((position+ts[i].start(),position+ts[i].end()))
            position+=len(line)
        for lo,hi in reversed(edits):view=view[:lo]+'i8'+view[hi:]
        structure=v1._structure(view)
        ordered=[];inside=False
        for line in view.splitlines():
            words=[t.group() for t in v1._tokens(line)]
            if not words or words[0].startswith(';'):continue
            if words[0]=='define':inside=True;continue
            if not inside:continue
            if words==['}']:inside=False;continue
            if len(words)==2 and words[1]==':':continue
            lhs=words[0] if len(words)>1 and words[1]=='=' else None
            ordered.append((lhs,[w for i,w in enumerate(words) if w.startswith('%') and not (lhs and i==0)]))
    except (ValueError,IndexError) as exc:return {'issues':[str(exc)],'counts':{}}
    for f in structure['functions']:
        if not f['blocks']:continue
        h=f['header'];callee=next((i for i,w in enumerate(h) if w.startswith('@') and h[i+1:i+2]==['(']),None)
        if callee is None:issues.append('missing function header');continue
        # Model-printer parameters are named SSA operands. Named type tokens
        # are excluded by selecting the final token of each top-level argument.
        depth=0;args=[];part=[]
        for w in h[callee+2:]:
            if w==')' and depth==0:
                args.append(part);break
            if w==',' and depth==0:args.append(part);part=[];continue
            part.append(w)
            if w in ('(','[','{','<'):depth+=1
            elif w in (')',']','}','>'):depth-=1
        defs=[a[-1] for a in args if a and a[-1].startswith('%')]
        names=[b['name'] for b in f['blocks']]
        if len(names)!=len(set(names)):issues.append('duplicate block identity')
        labels={'%'+n for n in names};incoming={n:Counter() for n in names}
        for b in f['blocks']:
            defs.extend(b['ssa_definitions']);counts['instructions']+=b['instruction_count'];counts['blocks']+=1
            for edge in b['cfg_edges']:
                name=edge[1:]
                if name not in incoming:issues.append('undefined CFG target: '+edge)
                else:incoming[name][b['name']]+=1
        if len(defs)!=len(set(defs)):issues.append('duplicate SSA definition')
        defined=set(defs)|labels
        for b in f['blocks']:
            for ref in b['ssa_references']:
                if ref not in defined:issues.append('undefined SSA reference: '+ref)
            for phi in b['phi_inputs']:
                predecessors=Counter(p[-1][1:] for p in phi if p and p[-1].startswith('%'))
                if predecessors!=incoming[b['name']]:issues.append('PHI predecessor multiplicity mismatch: '+b['name'])
            counts['phi']+=len(b['phi_inputs']);counts['cfg_edges']+=len(b['cfg_edges'])
            counts['ssa_definitions']+=len(b['ssa_definitions'])
            counts['ssa_reference_occurrences']+=sum(b['ssa_references'].values())
            for op in b['opcodes']:counts['opcode:'+op]+=1
    return {'issues':issues,'counts':dict(counts),'structure':structure,'instruction_ssa_uses':ordered}


def _call(line):
    ts=v1._tokens(line);w=[t.group() for t in ts]
    # Deliberately exclude assigned calls, tail-call constraints, invokes,
    # operand bundles and metadata. Unknown forms remain verbatim.
    if w[:2]!=['call','void'] or len(w)<5 or not w[2].startswith('@') or w[3]!='(':return None
    pairs=v1._pairs(ts);end=pairs[3]
    if end!=len(w)-1:return None
    return w[2][1:],split_top(line[ts[3].end():ts[end].start()]),line[:ts[0].start()]


def _ptr_matches(arg,space):
    tokens=[t.group() for t in v1._tokens(arg)]
    prefix=['ptr'] if space=='0' else ['ptr','addrspace','(',space,')']
    return tokens[:len(prefix)]==prefix and (space!='0' or tokens[1:2]!=['addrspace'])


def _lifetime_pointer(arg,space):
    if not _ptr_matches(arg,space):return False
    words=[t.group() for t in v1._tokens(arg)]
    i=1 if space=='0' else 5
    if not words[-1].startswith(('%','@')) and words[-1]!='null':return False
    end=len(words)-1
    while i<end:
        word=words[i]
        if word in ('dereferenceable','dereferenceable_or_null'):
            if i+3>=end or words[i+1]!='(' or not words[i+2].isdigit() or words[i+3]!=')':return False
            i+=4
        elif word=='align':
            if i+1>=end or not words[i+1].isdigit():return False
            i+=2
        elif word in v1._INFERRED:i+=1
        else:return False  # ABI and unknown attributes must survive untouched.
    return True


def _intrinsic(line,rule):
    if '@llvm.' not in line:return line,None
    call=_call(line)
    if not call:return line,'unsupported call shape'
    name,args,indent=call
    if rule=='strip-lifetime-intrinsics':
        m=re.fullmatch(r'llvm\.lifetime\.(start|end)\.p(\d+)',name)
        if not m:return line,None
        if len(args)!=2 or not re.fullmatch(r'i64 -?\d+',args[0]) or not _lifetime_pointer(args[1],m[2]):
            return line,'unsupported lifetime signature'
        return '',None  # Strictly void, unassigned: no SSA definition can disappear.
    m=re.fullmatch(r'llvm\.(memset|memcpy|memmove)\.p(\d+)(?:\.p(\d+))?\.i(\d+)',name)
    if not m:return line,'unknown or unsupported intrinsic' if name.startswith(('llvm.memset','llvm.memcpy','llvm.memmove')) else None
    op,dst,src,width=m.groups()
    good=(len(args)==4 and _ptr_matches(args[0],dst) and re.fullmatch(r'i1 (true|false)',args[3]))
    if good:
        good=bool(re.match(r'i'+width+r'\s+',args[2]))
        good=good and ((src is None and bool(re.match(r'i8\s+',args[1]))) if op=='memset' else src is not None and _ptr_matches(args[1],src))
    if not good:return line,'unsupported memory intrinsic signature'
    return indent+op+'('+', '.join(args)+')\n',None


def _flags(line):
    ts=v1._tokens(line);w=[t.group() for t in ts]
    op=2 if len(w)>2 and w[1]=='=' else 0
    if op>=len(w):return line
    allowed={'nuw','nsw'} if w[op] in ('add','sub','mul','shl') else {'nneg'} if w[op]=='zext' else set()
    edits=[]
    for i in range(op+1,len(w)):
        if w[i] not in ('nuw','nsw','nneg'):break
        if w[i] in allowed:
            lo,hi=ts[i].start(),ts[i].end()
            if hi<len(line) and line[hi] in ' \t':hi+=1
            edits.append((lo,hi))
    for lo,hi in reversed(edits):line=line[:lo]+line[hi:]
    return line


def project_v2(text,rules=(),address_context=None):
    rules=canonical_rules(rules)
    q={'success':False,'errors':[],'rules':list(rules),'rule_version':RULE_VERSION,'warning':WARNING,
       'edits':[],'skipped':[],'rule_impacts':{},'checks':{}}
    try:
        # V1 is a frozen parser/attribute projection, only its explicitly enabled
        # attribute rule changes the input. All other rules are independent.
        graph=validate_graph(text)
        if graph['issues']:raise ValueError('; '.join(graph['issues']))
        out=text;ssa_expected=graph['structure']['functions'];ordered_expected=graph['instruction_ssa_uses']
        for rule in rules:
            before=out;lines=out.splitlines(keepends=True);result=[];events=[]
            if rule=='strip-inferred-attributes':
                view=_parser_view(out)
                projected,report=v1.project_lite(view)
                if not report['success']:raise ValueError(str(report['errors']))
                restored=[]
                for original,wrapped,new in zip(lines,view.splitlines(keepends=True),projected.splitlines(keepends=True)):
                    if original!=wrapped:
                        new=re.sub(r'^(\s*)call void @lite\.(memset|memcpy|memmove)\(',r'\1\2(',new)
                        if re.match(r'^\s*%[^=]+?=\s*addr\.calc',original):
                            new=re.sub(r'^(\s*%[^=]+?=\s*)addr(?=[.(])',r'\1addr.calc',new)
                    restored.append(new)
                out=''.join(restored)
                q['removed_attributes']=report['removed_attributes']
                for n,(a,b) in enumerate(zip(lines,out.splitlines(keepends=True)),1):
                    if a!=b:events.append({'line':n,'before':a,'after':b,'rule':rule})
            else:
                for n,line in enumerate(lines,1):
                    new=line;reason=None
                    if rule in ('strip-lifetime-intrinsics','normalize-memory-intrinsics'):
                        new,reason=_intrinsic(line,rule)
                    elif rule=='abstract-arithmetic-flags':new=_flags(line)
                    elif rule=='normalize-address-expressions' and 'getelementptr' in line:
                        if address_context is None:reason='missing verified LLVM module/DataLayout context'
                        else:new,reason=address_context.rewrite(line)
                    if new!=line:events.append({'line':n,'before':line,'after':new,'rule':rule})
                    if reason:q['skipped'].append({'rule':rule,'line':n,'reason':reason})
                    result.append(new)
                out=''.join(result)
            if rule=='strip-lifetime-intrinsics':
                checked=validate_graph(out)
                ssa_expected=checked['structure']['functions'];ordered_expected=checked['instruction_ssa_uses']
            q['edits'].extend(events)
            q['rule_impacts'][rule]={'changed_input_lines':len(events),'removed_instruction_lines':sum(not e['after'] for e in events),
                'characters_before':len(before),'characters_after':len(out),'lines_before':len(before.splitlines()),'lines_after':len(out.splitlines())}
        after=validate_graph(out)
        if after['issues']:raise ValueError('; '.join(after['issues']))
        # Compare identities, PHI/CFG multiplicities and SSA reference counts.
        # Only lifetime void calls disappear; these have no SSA result, but
        # their pointer references are intentionally absent in the abstraction.
        expected=text
        for rule in rules:
            step=[e for e in q['edits'] if e['rule']==rule];lines=expected.splitlines(keepends=True)
            for e in step:
                if lines[e['line']-1]!=e['before']:raise ValueError('edit witness mismatch')
                lines[e['line']-1]=e['after']
            expected=''.join(lines)
        if expected!=out:raise ValueError('rule replay mismatch')
        fb=graph['structure']['functions'];fa=after['structure']['functions']
        identity=lambda fs:[[(b['name'],b['ssa_definitions'],b['cfg_edges'],b['phi_inputs']) for b in f['blocks']] for f in fs]
        if identity(fb)!=identity(fa):raise ValueError('CFG/PHI/SSA identities changed')
        uses=lambda fs:[[b['ssa_references'] for b in f['blocks']] for f in fs]
        if uses(ssa_expected)!=uses(fa):raise ValueError('live SSA reference multiplicity changed')
        if ordered_expected!=after['instruction_ssa_uses']:raise ValueError('per-instruction SSA dependency changed')
        removed=sum(v['removed_instruction_lines'] for v in q['rule_impacts'].values())
        if graph['counts'].get('instructions',0)-after['counts'].get('instructions',0)!=removed:raise ValueError('unexpected instruction deletion')
        q.update(success=True,structure_before=graph['counts'],structure_after=after['counts'])
        q['checks']={'rule_replay':True,'ssa_defined':True,'cfg_phi_multiplicity':True,'identities_preserved':True,'allowed_instruction_deletions':True,'live_ssa_reference_multiplicity':True}
        return out,q
    except (ValueError,IndexError) as exc:
        q['errors'].append(str(exc));return text,q


def project_pair_v2(before,after,rules=(),contexts=None):
    contexts=contexts or {}
    a,qa=project_v2(before,rules,contexts.get('before'));b,qb=project_v2(after,rules,contexts.get('after'))
    diff=minimal_diff(a,b);lines=diff.splitlines(keepends=True)
    reconstructed=(''.join(l[1:] for l in lines if not l.startswith('+'))==a and ''.join(l[1:] for l in lines if not l.startswith('-'))==b)
    minimum=sum(l.startswith(('+','-')) for l in lines)==edit_distance(a,b)
    quality={'success':qa['success'] and qb['success'] and reconstructed and minimum,'before':qa,'after':qb,
        'checks':{'diff_reconstruction':reconstructed,'minimal_diff':minimum},'errors':qa['errors']+qb['errors']}
    return {'patchir_lite_before':a,'patchir_lite_after':b,'patchir_lite_diff':diff,'projection_quality':quality,'empty_lite_diff':a==b}
