import json
from pathlib import Path
import tempfile
import unittest

import test_cli


IR = '''@condition = external constant [4 x i8]
@file = external constant [8 x i8]
@func = external constant [4 x i8]
declare void @__assert_fail(ptr, ptr, i32, ptr)
define void @f() {
call void @__assert_fail(ptr @condition, ptr @file, i32 10, ptr @func)
unreachable
}'''


class DiagnosticViewTests(unittest.TestCase):
    run_cli = test_cli.CLITests.run_cli

    def test_opt_in_hides_only_line_and_preserves_full_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp); a = d/'a.ll'; b = d/'b.ll'
            a.write_text(IR); b.write_text(IR.replace('i32 10', 'i32 11'))
            r = self.run_cli('function-diff', a, b, '-o', d/'diff', '--diagnostic-lines', '--audit-dir', d/'audit')
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual((d/'diff').read_text(), '')
            self.assertIn('i32 11', (d/'audit/after.pir').read_text())
            policy = json.loads((d/'audit/model-policy.json').read_text())
            self.assertEqual(policy['hidden_diagnostic_operands']['before'][0]['value'], '10')
            self.assertEqual(policy['hidden_diagnostic_operands']['after'][0]['value'], '11')
            b.write_text(IR.replace('ptr @condition,', 'ptr @func,'))
            r = self.run_cli('function-diff', a, b, '-o', d/'diff', '--diagnostic-lines')
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue((d/'diff').read_text())

    def test_custom_policy_exact_argument_and_dynamic_values(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp); a = d/'a.ll'; b = d/'b.ll'
            text = 'declare void @log(i32, i32)\ndefine void @f(i32 %x) { call void @log(i32 10, i32 10)\nret void }'
            a.write_text(text); b.write_text(text.replace('i32 10)', 'i32 11)'))
            policy = d/'policy.json'
            policy.write_text(json.dumps({'rules': [{'callee': 'log', 'argument': 1, 'type': 'i32', 'arity': 2}]}))
            args = ('function-diff', a, b, '-o', d/'diff', '--diagnostic-policy', policy)
            r = self.run_cli(*args)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual((d/'diff').read_text(), '')
            b.write_text(text.replace('i32 10,', 'i32 11,'))
            r = self.run_cli(*args)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertTrue((d/'diff').read_text())
            b.write_text(text.replace('i32 10)', 'i32 %x)'))
            r = self.run_cli(*args)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn('i32 %a0', (d/'diff').read_text())

    def test_lossless_conflict_and_invalid_policy_do_not_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp); p = d/'in.ll'; p.write_text(IR)
            out = d/'diff'; out.write_text('sentinel')
            policy = d/'policy.json'; policy.write_text('{"rules": [{"callee":"log","argument":2,"arity":2,"type":"i32"}]}')
            for flags in [('--lossless', '--diagnostic-lines'), ('--diagnostic-policy', policy)]:
                r = self.run_cli('function-diff', p, p, '-o', out, *flags)
                self.assertNotEqual(r.returncode, 0)
                self.assertEqual(out.read_text(), 'sentinel')

    def test_explicit_boolean_diagnostic_rule_handles_llvm_spelling(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);a=d/'a.ll';b=d/'b.ll'
            text='declare void @log(i1)\ndefine void @f() { call void @log(i1 false)\nret void }'
            a.write_text(text);b.write_text(text.replace('false','true'))
            p=d/'policy.json'
            p.write_text(json.dumps({'rules':[{'callee':'log','argument':0,'arity':1,'type':'i1'}]}))
            r=self.run_cli('function-diff',a,b,'-o',d/'diff','--diagnostic-policy',p,'--audit-dir',d/'audit')
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual((d/'diff').read_text(),'')
            policy=json.loads((d/'audit/model-policy.json').read_text())
            self.assertEqual(policy['hidden_diagnostic_operands']['after'][0]['value'],'true')

    def test_builtin_assert_rule_requires_known_abi(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);a=d/'a.ll';b=d/'b.ll'
            text='declare i32 @__assert_fail(i32,i32,i32,i32)\ndefine i32 @f() { %v=call i32 @__assert_fail(i32 1,i32 2,i32 10,i32 4)\nret i32 %v }'
            a.write_text(text);b.write_text(text.replace('i32 10','i32 11'))
            r=self.run_cli('function-diff',a,b,'-o',d/'diff','--diagnostic-lines')
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertIn('i32 11',(d/'diff').read_text())
