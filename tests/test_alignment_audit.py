import json
from pathlib import Path
import tempfile
import unittest

import test_pipeline
from patchir.driver import Toolchain, function_diff, compare


class AlignmentAuditTests(unittest.TestCase):
    def test_model_name_collision_does_not_break_lossless_workflows(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);p=d/'in.ll'
            p.write_text('%a0 = type {i32}\ndefine ptr @f(ptr %p) { store %a0 zeroinitializer, ptr %p\nret ptr %p }')
            tc=Toolchain(test_pipeline.PLUGIN)
            result=compare(tc,p,p,d/'pair')
            self.assertEqual(result['patchir_diff_lines'],0)
            result=function_diff(tc,p,p,d/'diff',lossless=True,audit=d/'audit')
            self.assertEqual(result['changed_lines'],0)
            q=json.loads((d/'audit/alignment.json').read_text())['quality']['f']
            self.assertFalse(q['model_cost_available'])
            self.assertIsNone(q['regressed'])

    def test_candidate_costs_and_missing_globals_are_audited_on_self_comparison(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            p = d/'in.ll'
            p.write_text('@g = external constant [8 x i8]\ndefine ptr @f() { ret ptr @g }')
            result = function_diff(Toolchain(test_pipeline.PLUGIN), p, p, d/'diff', audit=d/'audit')
            self.assertEqual(result['changed_lines'], 0)
            alignment = json.loads((d/'audit/alignment.json').read_text())
            self.assertIn('quality', alignment)
            q = alignment['quality']['f']
            self.assertEqual(q['model_changed_lines'], {'unaligned': 0, 'names_only': 0, 'aligned': 0, 'selected': 0})
            self.assertFalse(q['regressed'])
            self.assertEqual(q['unresolved_globals']['before'], ['@g'])
            self.assertEqual(q['unmatched_instructions'], 0)
            self.assertEqual(q['unmatched_regions'], 0)

    def test_selected_layout_is_no_worse_than_names_only_and_has_valid_edges(self):
        fixture = test_pipeline.ROOT/'tests/fixtures/read_packet'
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            function_diff(Toolchain(test_pipeline.PLUGIN), fixture/'before_clang_o2.ll',
                          fixture/'after_clang_o2.ll', d/'diff', audit=d/'audit')
            alignment = json.loads((d/'audit/alignment.json').read_text())
            self.assertIn('quality', alignment)
            for q in alignment['quality'].values():
                costs = q['model_changed_lines']
                self.assertLessEqual(costs['selected'], costs['names_only'])
                self.assertEqual(q['regressed'], costs['selected'] > costs['unaligned'])
            original = json.loads((d/'audit/after.unaligned.pir.json').read_text())
            selected = json.loads((d/'audit/after.pir.json').read_text())
            for a, b in zip(original['functions'], selected['functions']):
                mapping = alignment['maps'][a['name']]
                old_edges = {(mapping[x['name']], tuple(mapping[y] for y in x['successors'])) for x in a['regions']}
                new_edges = {(x['name'], tuple(x['successors'])) for x in b['regions']}
                self.assertEqual(old_edges, new_edges)
