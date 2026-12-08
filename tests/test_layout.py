import json
from pathlib import Path
import subprocess
import tempfile
import unittest
import test_pipeline
from patchir.driver import Toolchain, normalize, PatchIRError

class LayoutTests(unittest.TestCase):
    def test_loop_reorder_is_only_presentation_and_rejects_invalid_orders(self):
        ir='''define i32 @f(i32 %n) {
e: br label %loop
loop: %i = phi i32 [0,%e], [%next,%body]
%c = icmp ult i32 %i, %n
br i1 %c, label %body, label %exit
body: %next = add i32 %i, 1
br label %loop
exit: ret i32 %i
}'''
        with tempfile.TemporaryDirectory() as td:
            d=Path(td); (d/'in.ll').write_text(ir)
            tc=Toolchain(test_pipeline.PLUGIN)
            meta=normalize(tc,d/'in.ll',d/'in.pir')['analysis']
            f=meta['functions'][0];blocks=f['regions']
            names=[a['name'] for a in f['arguments']]
            for b in blocks:
                names.append(b['name'])
                names.extend(n['name'] for n in b['instructions'] if n['name'])
            order=[blocks[0]['name']]+[b['name'] for b in reversed(blocks[1:])]
            spec={'schema_version':2,'names':{'f':{n:n for n in names}},'region_order':{'f':order}}
            tc.transform(d/'in.pir',d/'out.pir',d/'out.json','patchir-rename',spec)
            after=json.loads((d/'out.json').read_text())['functions'][0]
            self.assertEqual([b['name'] for b in after['regions']],order)
            before_by_name={b['name']:b for b in blocks}
            for b in after['regions']:
                self.assertEqual(b['successors'],before_by_name[b['name']]['successors'])
                # UIDs are local graph coordinates, deliberately independent
                # of printed SSA names; block permutation changes these only.
                def semantic(nodes):
                    return [{k:v for k,v in n.items() if k not in ('uid','operand_refs','phi_incoming')} for n in nodes]
                self.assertEqual(semantic(b['instructions']),semantic(before_by_name[b['name']]['instructions']))
                objects=after['arguments']+after['regions']+[n for bb in after['regions'] for n in bb['instructions']]
                refs={v['uid']:v['ref'] for v in objects}
                for n in b['instructions']:
                    for pair in n.get('phi_incoming',[]):
                        for ref in pair.values():
                            if ref['kind']!='constant': self.assertEqual(refs[ref['uid']],ref['text'])
                    old_node=next(x for x in before_by_name[b['name']]['instructions'] if x['id']==n['id'])
                    incoming=lambda node:[(p['value']['text'],p['block']['text']) for p in node.get('phi_incoming',[])]
                    self.assertEqual(incoming(n),incoming(old_node))
                    for ref in n['operand_refs']:
                        if ref['kind']!='constant': self.assertEqual(refs[ref['uid']],ref['text'])
            for p in ('in.pir','out.pir'):
                (d/'run.ll').write_text((d/p).read_text()+'\ndefine i32 @main() { %r = call i32 @f(i32 7)\nret i32 %r }')
                self.assertEqual(subprocess.run(['lli',str(d/'run.ll')],capture_output=True,timeout=10).returncode,7)
            for invalid in (order[::-1],order[:-1],order+[order[-1]],['missing']+order[1:]):
                spec['region_order']['f']=invalid
                with self.assertRaises(PatchIRError):
                    tc.transform(d/'in.pir',d/'bad.pir',d/'bad.json','patchir-rename',spec)
                self.assertFalse((d/'bad.pir').exists())
