"""Non-executable browsing projection of LLVM-printer output.

Never used for normalization, matching, verification or semantic metrics.
The lossless function view retains native instructions; the model
view is intentionally lossy. Module context remains in the complete .pir file.
"""


def diff_body(text):
    """Drop unified-diff framing, preserving every prefixed function line."""
    if not text:
        return ''
    lines=text.splitlines(keepends=True)
    if len(lines)<3 or not lines[0].startswith('--- ') or not lines[1].startswith('+++ '):
        raise ValueError('expected unified diff with file headers')
    return ''.join(line for line in lines[2:] if not line.startswith('@@ '))


def functions_view(text):
    lines = ['; Function browsing view, NOT a complete module.',
             '; Types, globals, declarations, attributes and metadata: see full .pir.',
             '; Use patch.diff for the authoritative comparison, including context.']
    inside = False
    for line in text.splitlines():
        # Input is exclusively writeModule's LLVM printer output. Literal
        # newlines in names/strings are escaped by that printer.
        if line.startswith('define '):
            inside = True
        if inside:
            lines.append(line)
        if inside and line == '}':
            inside = False
    if inside:
        raise ValueError('incomplete LLVM-printer function definition')
    return '\n'.join(lines)+'\n'


def main_function(analysis, requested=None):
    """Select by explicit name, unique LLVM retention marker, or sole definition."""
    functions=analysis['functions']
    if requested is not None:
        candidates=[f for f in functions if f['name']==requested]
    else:
        candidates=[f for f in functions if f.get('retained')]
        if not candidates and len(functions)==1:
            candidates=functions
    if len(candidates)!=1:
        raise ValueError('cannot uniquely select main function; specify --function NAME')
    return candidates[0]


def function_text(function):
    """LLVM-printed definition without lexical comments; retain quoted semicolons."""
    result=[]
    for line in function['definition'].splitlines():
        quoted=False
        for i,c in enumerate(line):
            if c=='"': quoted=not quoted
            if c==';' and not quoted:
                line=line[:i]
                break
        line=line.rstrip()
        if line.strip(): result.append(line)
    return '\n'.join(result)+'\n'


def model_function_text(function, diagnostic_policy=None, hidden_diagnostics=None):
    """Lossy model projection; never executable IR or an equivalence oracle."""
    import re
    from .diagnostics import project_arguments
    hidden = hidden_diagnostics if hidden_diagnostics is not None else []
    types=function.get('model_types',{})
    constants={r['text']:r['model_constant'] for b in function['regions']
               for n in b['instructions'] for r in n['operand_refs'] if 'model_constant' in r}
    local_names={a['ref'] for a in function['arguments']}
    local_names.update(b['ref'] for b in function['regions'])
    local_names.update(n['ref'] for b in function['regions'] for n in b['instructions'] if n['name'])
    if local_names & types.keys():
        raise ValueError('model type/value name collision; use --lossless')
    def clean(text, keep_alignment=False, replace_types=True, overrides=None):
        parts=re.split(r'([%@]"[^"]*"|[%@][-\w.$]+|"[^"]*")',text)
        for i,part in enumerate(parts):
            if part.startswith('%'):
                if replace_types: parts[i]=types.get(part,part)
            elif part.startswith('@'):
                parts[i]=(overrides or {}).get(part,constants.get(part,part))
            elif not part.startswith('"'):
                part=re.sub(r',?\s+![\w.]+\s+!\d+','',part)
                part=re.sub(r'\bnoundef\s+|\btail\s+|\s+#-?\d+\b|\baddrspace\(0\)\s*','',part)
                if not keep_alignment:
                    part=re.sub(r',?\s*\balign\s+\d+\b','',part)
                parts[i]=part
        return ''.join(parts)
    def address(a):
        flag='.inbounds' if a['inbounds'] else ''
        # Fixed language defaults, not assumptions about the input target.
        # The LLVM-derived values are always explicit when nondefault.
        args=[constants.get(a['base'],a['base']),str(a['offset'])]
        if a['index_bits'] != 64:
            args.append(f"index_bits={a['index_bits']}")
        if a['address_space'] != 0:
            args.append(f"as={a['address_space']}")
        return f"addr{flag}({', '.join(args)})"
    header=next(line for line in function_text(function).splitlines() if line.startswith('define '))
    lines=[clean(header)]
    for block in function['regions']:
        lines.append(block['ref'][1:]+':')
        folded={}
        for node in block['instructions']:
            if node.get('model_fold_into'):
                folded[node['model_fold_into']]=node
                continue
            if node['id'] in folded:
                gep=folded[node['id']]
                ty=node['model_value_type']
                text=f"{node['ref']} = load {ty}, {address(gep['model_address'])}"
            elif 'model_address' in node:
                text=f"{node['ref']} = {address(node['model_address'])}"
            else:
                overrides={}
                refs=node['operand_refs']
                if (node['opcode']=='call'
                        and node['type']=='void' and len(refs)==5
                        and refs[-1]['text']=='@__assert_fail'
                        and 'model_constant' in refs[1]
                        and ', as=' not in refs[1]['model_constant']
                        and sum(r['text']==refs[1]['text'] for r in refs)==1):
                    # LLVM-classified constant operand, scoped to this call.
                    # Do not rewrite the global, conditions, other uses, or
                    # ambiguous calls that reuse this operand in another slot.
                    overrides[refs[1]['text']]='const.bytes(c"<source-file>\\00")'
                text=project_arguments(node,node['model_text'].strip(),diagnostic_policy or [],hidden)
                text=clean(text,
                           node.get('model_keep_alignment',False),overrides=overrides)
            lines.append('  '+text)
    lines.append('}')
    return '\n'.join(lines)+'\n'
