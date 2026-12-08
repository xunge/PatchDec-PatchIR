"""A C diff-only refresh may reuse PIR only for identical verified endpoints."""
import copy
import unittest
from unittest.mock import patch
from patchdec_pipeline.common import full_diff

class DiffCacheReuseTests(unittest.TestCase):
    def test_representation_only_diff_change_reuses_after_both_roundtrips(self):
        from patchdec_pipeline.refresh import reuse_patchir_for_source_diff
        old={'source_canonical_before':'a\n}\n','source_canonical_after':'a\nb\n}\n'}
        old['source_canonical_diff']=' a\n+b\n }\n'
        new=copy.deepcopy(old);new['source_canonical_diff']=' a\n-}\n+b\n+}\n'
        with patch('patchdec_pipeline.upgrade.reusable_patchir',return_value={'verified':True}) as verify:
            result=reuse_patchir_for_source_diff(old,new,{'existing':True},{'plugin':'same'},{'plugin':'same'})
        self.assertEqual(result,{'verified':True})
        self.assertEqual(verify.call_args.args[1]['source_canonical_diff'],old['source_canonical_diff'])
        self.assertEqual(new['source_canonical_diff'],' a\n-}\n+b\n+}\n')
    def test_changed_source_or_invalid_diff_never_uses_old_result(self):
        from patchdec_pipeline.refresh import reuse_patchir_for_source_diff
        old={'source_canonical_before':'a\n','source_canonical_after':'b\n','source_canonical_diff':'-a\n+b\n'}
        for field,value in [('source_canonical_before','z\n'),('source_canonical_diff','-x\n+b\n')]:
            new={**old,field:value}
            with patch('patchdec_pipeline.upgrade.reusable_patchir',side_effect=AssertionError('must not reuse')):
                with self.assertRaises(ValueError):reuse_patchir_for_source_diff(old,new,{}, {}, {})
