"""Conservative lexical attribute projection of aligned model Full PIR.

This abstract training view does not assert LLVM semantic equivalence. No native
module, block, instruction, operand, or identity is rewritten.
"""
from collections import Counter
import hashlib
import json
import re
from .minimal_diff import minimal_diff, edit_distance

PROFILE_VERSION = '1.0'
PROJECTION_RULE_VERSION = '1'
_LINKAGE = {'internal', 'private', 'unnamed_addr', 'local_unnamed_addr', 'dso_local'}
_INFERRED = {'nocapture', 'readonly', 'writeonly', 'readnone', 'nonnull', 'noundef', 'returned', 'nofree', 'nosync', 'willreturn', 'mustprogress', 'dereferenceable', 'dereferenceable_or_null'}
_HINTS = {'alwaysinline', 'noinline', 'inlinehint', 'optnone', 'optsize', 'minsize', 'cold', 'hot'}
REMOVED_ATTRIBUTES = tuple(sorted(_LINKAGE | _INFERRED | _HINTS))
# Symbols, quoted strings, comments, and metadata identifiers are indivisible.
_TOKEN = re.compile(r';[^\n]*|(?:[%@!]?(?:"(?:\\.|[^"\\])*"))|[%@!#][-a-zA-Z$._0-9]+|[-a-zA-Z$._][-a-zA-Z$._0-9]*|\d+|[^\s]')


def _tokens(text):
    result = list(_TOKEN.finditer(text))
    # A lone quote indicates an unterminated lexical string.
    if any(t.group() == '"' for t in result):
        raise ValueError('unterminated quoted string')
    return result


def _pairs(tokens):
    stack, pairs = [], {}
    for i,t in enumerate(tokens):
        s=t.group()
        if s in ('(', '[', '{', '<'): stack.append((s,i))
        elif s in (')',']','}','>'):
            if not stack or {'(':')','[':']','{':'}','<':'>'}[stack[-1][0]] != s:
                raise ValueError('unbalanced delimiters')
            _,j=stack.pop(); pairs[j]=i
    if stack: raise ValueError('unbalanced delimiters')
    return pairs


# Explicit supported LLVM/PIR opcode grammar. Unknown instructions fail closed;
# this is model-text validation, never a substitute for LLVM Verifier.
_OPCODES=set("ret br switch indirectbr invoke callbr resume catchswitch catchret cleanupret unreachable fneg add fadd sub fsub mul fmul udiv sdiv fdiv urem srem frem shl lshr ashr and or xor extractelement insertelement shufflevector extractvalue insertvalue alloca load store fence cmpxchg atomicrmw getelementptr trunc zext sext fptrunc fpext fptoui fptosi uitofp sitofp ptrtoint inttoptr bitcast addrspacecast icmp fcmp phi select freeze call va_arg landingpad catchpad cleanuppad addr addr.inbounds".split())
_MEMORY={'alloca','load','store','fence','cmpxchg','atomicrmw','getelementptr','addr','addr.inbounds'}


def _structure(text, ignored=()):
    functions=[]; function=None; block=None; pending=None; pending_depth=0; position=0
    def finish():
        nonlocal pending
        if pending is not None:
            block['instructions'].append(pending); pending=None
    for line in text.splitlines(keepends=True):
        raw=_tokens(line)
        # Offsets are supplied relative to the complete immutable source.
        words=[t.group() for t in raw if not any(lo <= position+t.start() < hi for lo,hi,_ in ignored)]
        position_next=position+len(line)
        if not words or words[0].startswith(';'):
            position=position_next; continue
        if function is None:
            if words[0] in ('define','declare'):
                if words[0]=='declare':
                    functions.append({'header':words,'blocks':[]}); position=position_next; continue
                if '{' not in words or words[-1]!='{':
                    raise ValueError('unsupported function body header')
                function={'header':words,'blocks':[]}; functions.append(function)
                block=None
            elif ((words[0].startswith(('@','!')) or words[0].startswith('%') and 'type' in words) and '=' in words): pass
            elif words[0] in ('attributes','source_filename','target','module','uselistorder','uselistorder_bb'): pass
            else: raise ValueError('unsupported top-level text: '+words[0])
        elif words==['}']:
            if pending_depth: raise ValueError('unfinished instruction continuation')
            finish(); function=None; block=None
        elif len(words)==2 and words[-1]==':':
            if pending_depth: raise ValueError('block begins inside instruction')
            finish(); block={'name':words[0],'instructions':[]}; function['blocks'].append(block)
        else:
            if block is None:
                block={'name':'<entry>','instructions':[]}; function['blocks'].append(block)
            if pending_depth:
                pending.extend(words)
                pending_depth+=sum(w in ('[','(') for w in words)-sum(w in (']',')') for w in words)
                if pending_depth<0: raise ValueError('invalid instruction continuation')
            else:
                finish()
                i=2 if len(words)>1 and words[1]=='=' else 0
                if i and not words[0].startswith('%'): raise ValueError('invalid SSA definition')
                if i<len(words) and words[i] in ('tail','musttail','notail'): i+=1
                if i>=len(words) or words[i] not in _OPCODES:
                    raise ValueError('unsupported instruction opcode: '+(words[i] if i<len(words) else '<missing>'))
                pending=words
                pending_depth=sum(w in ('[','(') for w in words)-sum(w in (']',')') for w in words)
                if pending_depth<0: raise ValueError('invalid instruction delimiter depth')
        position=position_next
    if function is not None: raise ValueError('unterminated function body')
    # Metrics preserve occurrence order and multiplicity, including duplicate CFG
    # and PHI edges. Hashes cover every remaining token, not only these categories.
    for f in functions:
        for b in f['blocks']:
            instructions=b.pop('instructions'); opcodes=[]; defs=[]; refs=[]; edges=[]; phi=[]; calls=[]; memory=[]; constants=[]
            for w in instructions:
                i=2 if len(w)>1 and w[1]=='=' else 0
                if i: defs.append(w[0])
                if w[i] in ('tail','musttail','notail'): i+=1
                op=w[i]; opcodes.append(op)
                refs.extend(t for j,t in enumerate(w) if t.startswith('%') and not (j==0 and i>=2))
                edges.extend(w[j+1] for j,t in enumerate(w[:-1]) if t=='label')
                if op=='phi':
                    phi.append([w[j+1:k] for j,t in enumerate(w) if t=='[' for k in range(j+1,len(w)) if w[k]==']' and ']' not in w[j+1:k]])
                if op in ('call','invoke','callbr'):
                    calls.extend(w[j] for j in range(i+1,len(w)-1) if w[j].startswith(('@','%')) and w[j+1]=='(')
                if op in _MEMORY: memory.append(w)
                constants.extend(t for t in w if re.fullmatch(r'(?:[0-9].*|null|true|false|undef|poison|zeroinitializer)',t) or '"' in t or t.startswith('@'))
            b.update(instruction_count=len(instructions),opcodes=opcodes,ssa_definitions=defs,ssa_references=dict(sorted(Counter(refs).items())),cfg_edges=edges,phi_inputs=phi,calls=calls,memory_operations=memory,constants=constants,
                     token_signature=hashlib.sha256(json.dumps(instructions,separators=(',',':')).encode()).hexdigest())
    return {'functions':functions}

def _project(text):
    tokens = _tokens(text)
    _pairs(tokens)  # Entire input must be lexically balanced, including multiline switches.
    edits, counts = [], Counter()
    function_count = 0
    offset = 0
    for line in text.splitlines(keepends=True):
        ts = _tokens(line)
        words=[t.group() for t in ts]
        if not words:
            offset += len(line); continue
        is_header=words[0] in ('define','declare')
        # Opcode recognition excludes strings, comments, names and metadata.
        op=1 if len(words)>1 and words[1]=='=' else 0
        if op and len(words)>2: op=2
        if op<len(words) and words[op] in ('tail','musttail','notail'): op+=1
        is_call=op<len(words) and words[op] in ('call','invoke','callbr')
        if not (is_header or is_call):
            offset+=len(line); continue
        if is_header: function_count+=1
        start=1 if is_header else op+1
        # Named direct or indirect callee followed immediately by argument list.
        candidates=[i for i in range(start,len(words)-1) if words[i].startswith(('@','%')) and words[i+1]=='(']
        if not candidates:
            raise ValueError('unsupported multiline or expression function/call signature')
        callee=candidates[0]
        opening=callee+1
        depth=0; closing=None
        for i in range(opening,len(words)):
            if words[i]=='(': depth+=1
            elif words[i]==')':
                depth-=1
                if depth==0: closing=i; break
        if closing is None: raise ValueError('unsupported multiline argument list')
        if is_header and words[0]=='define' and '{' not in words[closing+1:]:
            raise ValueError('function definition lacks same-line body opening')
        allowed={}
        depth=0
        for i in range(start,callee):
            if words[i] in ('(', '[', '{', '<'):depth+=1
            elif words[i] in (')',']','}','>'):depth-=1
            elif depth==0:allowed[i]=_INFERRED | (_LINKAGE|_HINTS if is_header else set())
        # Only the top level of parameters is an attribute slot: nested type and
        # constant-expression payloads are never projected.
        depth=0
        for i in range(opening+1,closing):
            if words[i] in ('(', '[', '{', '<'): depth+=1
            elif words[i] in (')',']','}','>'): depth-=1
            elif depth==0: allowed[i]=_INFERRED
        # Stop at body, operand bundles, metadata, or exception destinations.
        depth=0
        for i in range(closing+1,len(words)):
            if depth==0 and (words[i] in ('{','[',',','to','unwind') or words[i].startswith(('!',';'))): break
            if words[i] in ('(', '[', '{', '<'):depth+=1
            elif words[i] in (')',']','}','>'):depth-=1
            elif depth==0:allowed[i]=_INFERRED | _HINTS | (_LINKAGE if is_header else set())
        skip=set()
        for i, accepted in allowed.items():
            if i in skip or words[i] not in accepted: continue
            end=i
            if words[i].startswith('dereferenceable'):
                if words[i+1:i+2]!=['('] or i+3>=len(words) or not words[i+2].isdigit() or words[i+3]!=')':
                    raise ValueError('malformed dereferenceable attribute')
                end=i+3; skip.update(range(i+1,end+1))
            lo,hi=ts[i].start(),ts[end].end()
            # Delete just the attribute and one adjacent horizontal separator.
            if hi<len(line) and line[hi] in ' \t': hi+=1
            elif lo>0 and line[lo-1] in ' \t': lo-=1
            edits.append((offset+lo,offset+hi,words[i])); counts[words[i]]+=1
        offset+=len(line)
    if text.strip() and not function_count:
        raise ValueError('no supported function definition or declaration')
    # Adjacent final attributes can share their separating whitespace. Merge
    # these deletion intervals before applying offsets to the immutable input.
    merged=[]
    for lo,hi,_ in sorted(edits):
        if merged and lo <= merged[-1][1]:
            merged[-1]=(merged[-1][0],max(merged[-1][1],hi))
        else: merged.append((lo,hi))
    merged=[(lo-1 if lo>0 and text[lo-1] in ' \t' and (hi==len(text) or text[hi] in '\r\n') else lo,hi) for lo,hi in merged]
    out=text
    for lo,hi in reversed(merged): out=out[:lo]+out[hi:]
    # The certificate records every deletion. Nondeleted token sequence is
    # identical, preserving types/constants/CFG/SSA/PHI multiedges by construction.
    original_tokens=[t.group() for t in tokens if not any(lo<=t.start()<hi for lo,hi,_ in edits)]
    if original_tokens != [t.group() for t in _tokens(out)]:
        raise ValueError('non-attribute token sequence changed')
    structure=_structure(text, edits)
    if structure != _structure(out): raise ValueError('structural metrics changed')
    return out, counts, function_count, structure


def project_lite(text: str):
    report={'success':False,'errors':[], 'removed_attributes':{},'removed_attribute_count':0,
            'function_count':0,'profile_version':PROFILE_VERSION,'projection_rule_version':PROJECTION_RULE_VERSION,
            'checks':{'whitelist_only':False,'structure_preserved':False,'idempotent':False}}
    try:
        out, counts, functions, structure = _project(text)
        if _project(out)[0] != out: raise ValueError('projection is not idempotent')
        report['structural_metrics']=structure
        report.update(success=True, removed_attributes=dict(sorted(counts.items())), removed_attribute_count=sum(counts.values()),function_count=functions)
        report['checks']={k:True for k in report['checks']}
        return out, report
    except ValueError as exc:
        report['errors'].append(str(exc))
        return text, report


def project_pair(before: str, after: str):
    a,ra=project_lite(before); b,rb=project_lite(after)
    patch=minimal_diff(a,b)
    lines=patch.splitlines(keepends=True)
    reconstruction=(''.join(l[1:] for l in lines if not l.startswith('+'))==a and ''.join(l[1:] for l in lines if not l.startswith('-'))==b)
    minimum=sum(l.startswith(('+','-')) for l in lines)==edit_distance(a,b)
    quality={'success':ra['success'] and rb['success'] and reconstruction and minimum,'before':ra,'after':rb,
             'checks':{'diff_reconstruction':reconstruction,'minimal_diff':minimum},'errors':ra['errors']+rb['errors']}
    return {'patchir_lite_before':a,'patchir_lite_after':b,'patchir_lite_diff':patch,'projection_quality':quality,'empty_lite_diff':a==b}
