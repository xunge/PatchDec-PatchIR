"""Explicit, auditable hiding of constant diagnostic integer arguments."""
import json
import re
from pathlib import Path


ASSERT_LINE = {'callee': '__assert_fail', 'argument': 2, 'type': 'i32', 'arity': 4}


def load_policy(lines=False, path=None):
    rules = [dict(ASSERT_LINE)] if lines else []
    if path is not None:
        data = json.loads(Path(path).read_text())
        if not isinstance(data, dict) or set(data) != {'rules'} or not isinstance(data['rules'], list):
            raise ValueError('diagnostic policy must be an object containing a rules array')
        rules.extend(data['rules'])
    result = []
    for rule in rules:
        if (not isinstance(rule, dict) or set(rule) != {'callee', 'argument', 'type', 'arity'}
                or not isinstance(rule['callee'], str)
                or not re.fullmatch(r'[A-Za-z_.$][\w.$-]*', rule['callee'])
                or not isinstance(rule['type'], str) or not re.fullmatch(r'i[1-9][0-9]*', rule['type'])
                or type(rule['argument']) is not int or type(rule['arity']) is not int
                or not 0 <= rule['argument'] < rule['arity']):
            raise ValueError('diagnostic rule requires callee, integer type, arity and argument in [0, arity)')
        if rule not in result:
            result.append(dict(rule))
    return result


def argument_spans(text, callee):
    """LLVM-printed direct-call arguments, respecting strings/nested types."""
    pos = text.find(callee+'(')
    if pos < 0:
        return []
    start = pos + len(callee) + 1
    stack, quoted, spans = [], False, []
    for i in range(start, len(text)):
        c = text[i]
        if c == '"':
            quoted = not quoted
        if quoted:
            continue
        if c in '([{<':
            stack.append(c)
        elif c in ')]}>':
            if c == ')' and not stack:
                spans.append((start, i))
                return spans
            if not stack:
                return []
            stack.pop()
        elif c == ',' and not stack:
            spans.append((start, i)); start = i+1
    return []


def project_arguments(node, text, rules, hidden):
    refs = node['operand_refs']
    if node['opcode'] != 'call' or not refs or refs[-1]['kind'] != 'constant':
        return text
    callee = refs[-1]['text']
    edits = []
    for rule in rules:
        if callee != '@'+rule['callee'] or len(refs) != rule['arity']+1:
            continue
        if rule == ASSERT_LINE and (node['type'] != 'void' or
                [r.get('type') for r in refs[:-1]] != ['ptr', 'ptr', 'i32', 'ptr']):
            continue
        r = refs[rule['argument']]
        literal = bool(re.fullmatch(r'-?[0-9]+', r['text'])) or (
            rule['type'] == 'i1' and r['text'] in ('true', 'false'))
        if r['kind'] != 'constant' or r.get('type') != rule['type'] or not literal:
            continue
        spans = argument_spans(text, callee)
        if len(spans) != rule['arity']:
            continue
        start, end = spans[rule['argument']]
        arg = text[start:end]
        # Match the complete terminal integer, never another argument or a
        # digit inside a quoted string, type, attribute, or identifier.
        m = re.search(r'(?<![\w.-])'+re.escape(r['text'])+r'\s*$', arg)
        if not m:
            continue
        edit = (start+m.start(), start+m.start()+len(r['text']))
        if edit in edits:
            continue
        edits.append(edit)
        hidden.append({'instruction': node['id'], 'callee': rule['callee'],
                       'argument': rule['argument'], 'type': rule['type'], 'value': r['text']})
    for start, end in sorted(edits, reverse=True):
        text = text[:start]+'<diagnostic-line>'+text[end:]
    return text
