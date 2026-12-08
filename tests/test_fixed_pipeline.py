"""Fixed pipeline contracts, including audit traceability after simplification."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from test_pipeline import ROOT, PLUGIN
from patchir.driver import Toolchain, compare, function_diff, normalize


class FixedPipelineTests(unittest.TestCase):
    def test_normal_commands_reject_experiment_options(self):
        for option in ('--disable-pass', '--experiment-report'):
            p = subprocess.run([sys.executable, '-m', 'patchir', 'function-diff',
                                'a.ll', 'b.ll', '-o', 'out.diff', option, 'cfg'],
                               cwd=ROOT, capture_output=True, text=True)
            self.assertEqual(p.returncode, 2, p.stderr)
            self.assertIn('unrecognized arguments', p.stderr)

    def test_only_full_native_modes_are_registered(self):
        p = subprocess.run(['opt', '-load-pass-plugin', str(PLUGIN),
                            '-passes=patchir-ssa', '-disable-output', '-'],
                           input='define void @f() { ret void }', capture_output=True, text=True)
        self.assertNotEqual(p.returncode, 0)

    def test_audit_records_inputs_without_experiment_framework(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp); a, b = d/'a.ll', d/'b.ll'
            a.write_text('define i32 @f() { ret i32 1 }')
            b.write_text('define i32 @f() { ret i32 2 }')
            result = function_diff(Toolchain(PLUGIN), a, b, d/'out.diff', audit=d/'audit')
            self.assertEqual(result['changed_lines'], 2)
            self.assertFalse((d/'audit/experiment.json').exists())
            self.assertTrue((d/'audit/run.json').is_file())
            report = json.loads((d/'audit/run.json').read_text())
            self.assertEqual(report['input_sha256']['before'], hashlib.sha256(a.read_bytes()).hexdigest())
            self.assertTrue(report['projection_applied'])
            self.assertNotIn('configuration', report)
            self.assertEqual((d/'audit/before.original.ll').read_bytes(), a.read_bytes())
            analysis = json.loads((d/'audit/before.pir.json').read_text())
            self.assertNotIn('native_stages', analysis)

    def test_raw_retains_stack_and_exact_expression(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp); p = d/'in.ll'
            p.write_text('define i32 @f(i32 %x) { %p = alloca i32\nstore i32 %x, ptr %p\n%v = load i32, ptr %p\n%r = add i32 %v, 0\nret i32 %r }')
            for raw in (False, True):
                output=d/str(raw)
                normalize(Toolchain(PLUGIN), p, output, raw=raw)
                self.assertEqual('alloca' in output.read_text(), raw)
                self.assertEqual('add i32' in output.read_text(), raw)
