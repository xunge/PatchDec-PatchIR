import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


class CompatibilityCheckTests(unittest.TestCase):
    def test_compare_ignores_only_explicit_runtime_fields(self):
        path=Path(__file__).resolve().parents[1]/'scripts/check_compatibility.py'
        self.assertTrue(path.is_file(), 'missing compatibility checker')
        spec=importlib.util.spec_from_file_location('compatibility',path)
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);a,b=d/'a.json',d/'b.json'
            a.write_text(json.dumps({'functions':[{'name':'f','seconds':1}], 'native_stages':[]}))
            b.write_text(json.dumps({'functions':[{'name':'f','seconds':1}]}))
            self.assertTrue(module.artifacts_equal(a,b,drop=('native_stages',)))
            b.write_text(json.dumps({'functions':[{'name':'f','seconds':2}]}))
            self.assertFalse(module.artifacts_equal(a,b,drop=('native_stages',)))
            a.write_text(' old\n-new\n');b.write_text(' old\n+new\n')
            self.assertFalse(module.artifacts_equal(a,b))
            b.write_bytes(a.read_bytes())
            self.assertTrue(module.artifacts_equal(a,b))

    def test_unpaired_fixture_is_not_silently_dropped(self):
        from scripts.check_compatibility import pairs
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);fixtures=root/'tests/fixtures/case';fixtures.mkdir(parents=True)
            (fixtures/'before_clang_o0.ll').write_text('before')
            rows=list(pairs(root))
            self.assertTrue(any(name=='case/before_clang_o0.ll' and not after.exists()
                                for name,before,after in rows))

    def test_orphan_after_fixture_is_not_silently_dropped(self):
        from scripts.check_compatibility import pairs
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);fixtures=root/'tests/fixtures/case';fixtures.mkdir(parents=True)
            (fixtures/'after_clang_o1.ll').write_text('after')
            rows=list(pairs(root))
            self.assertTrue(any(name=='case/before_clang_o1.ll' and not before.exists()
                                for name,before,after in rows))
