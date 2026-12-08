import shutil
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import importlib.util
import unittest

from scripts import generate_source_diffs as script


@unittest.skipUnless(shutil.which('clang') and shutil.which('clang-format'), 'Clang tools unavailable')
class VariableNormalizationTests(unittest.TestCase):
    def pair(self, before, after):
        self.assertTrue(hasattr(script, 'normalize_variable_pair'), 'joint variable normalization missing')
        return script.normalize_variable_pair(script.normalize_source(before), script.normalize_source(after))

    def test_renamed_variables_and_insertion(self):
        left, right, audit = self.pair(
            'int f(int count, int *out){int value=count+1; *out=value; return value;}',
            'int f(int count, int guard, int *out){if(guard)return 0; int value=count+1; *out=value; return value;}')
        pairs = {m['before']['original']: m for m in audit['matches']}
        for name in ('count', 'out', 'value'):
            self.assertEqual(pairs[name]['before']['normalized'], pairs[name]['after']['normalized'])
        self.assertIn('int int1, int int3, int *ptr1', right)
        self.assertIn('*ptr1 = int2;', left)
        self.assertIn('*ptr1 = int2;', right)
        self.assertTrue(audit['binding_verified'])

    def test_pure_rename_and_real_operand_change(self):
        left, right, _ = self.pair('int f(int x){int y=x+1;return y;}',
                                   'int f(int input){int output=input+1;return output;}')
        self.assertEqual(left, right)
        left, right, _ = self.pair('int f(int x,int y){return x-y;}',
                                   'int f(int x,int y){return y-x;}')
        self.assertNotEqual(left, right)

    def test_shadowing_and_nonvariable_names(self):
        source = 'struct S {int value;}; int f(int value){struct S s={value}; {int value=2; s.value+=value;} return s.value+value;}'
        left, right, audit = self.pair(source, source)
        self.assertEqual(left, right)
        self.assertIn('.value', left)
        self.assertIn('struct S', left)
        names = [v['normalized'] for v in audit['before']]
        self.assertEqual(len(names), len(set(names)))

    def test_type_categories_and_collision(self):
        source = 'int int1(int x){return x;} int f(char *buf, _Bool ok, double number, int (*cb)(int)){char *text="hello"; char bytes[4]={0}; return cb(ok)+int1(bytes[0])+buf[0]+text[0]+number;}'
        left, _, audit = self.pair(source, source)
        names = {v['original']: v['normalized'] for v in audit['before']}
        self.assertEqual(names['text'], 'str1')
        self.assertEqual(names['buf'], 'ptr1')
        self.assertEqual(names['bytes'], 'arr1')
        self.assertEqual(names['cb'], 'fnptr1')
        self.assertEqual(names['ok'], 'flag1')
        self.assertEqual(names['number'], 'float1')
        self.assertNotEqual(names['x'], 'int1')
        self.assertIn('"hello"', left)

    def test_reject_missing_types_and_macros(self):
        with self.assertRaises(ValueError):
            script.normalize_variable_pair('int f(Unknown x){return 0;}', 'int f(Unknown x){return 0;}', backend='clang')
        with self.assertRaises(ValueError):
            script.normalize_variable_pair('#define USE(x) (x)\nint f(int x){return USE(x);}',
                      '#define USE(x) (x)\nint f(int x){return USE(x);}', backend='clang')

    def test_external_global_kept(self):
        left, _, _ = self.pair('extern int global; int f(int x){return global+x;}',
                              'extern int global; int f(int x){return global+x;}')
        self.assertIn('extern int global;', left)
        self.assertIn('return global + int1;', left)

    def test_binding_verifier_rejects_capture(self):
        from scripts.source_variable_norm import normalize_pair

        def broken_formatter(source, *args):
            return script.normalize_source(source, *args).replace('return int1;', 'return int2;')

        with self.assertRaisesRegex(ValueError, 'verification failed'):
            normalize_pair('int f(int x,int y){return x;}', 'int f(int x,int y){return x;}',
                           'clang', 'clang-format', 30, script.run_tool, broken_formatter)

    def test_batch_artifacts_incremental_and_failure(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            (root / '1').mkdir()
            (root / '2').mkdir()
            db = root / 'test.db'
            with closing(sqlite3.connect(db)) as conn:
                conn.execute('CREATE TABLE vulnerabilities(id INTEGER, func TEXT, func_after TEXT)')
                conn.executemany('INSERT INTO vulnerabilities VALUES(?,?,?)', [
                    (1, 'int f(int x){return x+1;}', 'int f(int y){return y+1;}'),
                    (2, 'int f(Missing x){return 0;}', 'int f(Missing x){return 1;}')])
                conn.commit()
            command = [sys.executable, '-B', str(Path(script.__file__)), '--db', str(db), '--root', str(root), '--variable-backend', 'clang']
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertEqual((root / '1/source_val_norm.diff').read_text(), '')
            self.assertNotEqual((root / '1/source_norm.diff').read_text(), '')
            audit = json.loads((root / '1/source_val_norm.map.json').read_text())
            self.assertTrue(audit['binding_verified'])
            self.assertTrue((root / '2/source_norm.diff').exists())
            self.assertFalse((root / '2/source_val_norm.diff').exists())
            path = root / '1/before_source_val_norm.c'
            timestamp = path.stat().st_mtime_ns
            subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(path.stat().st_mtime_ns, timestamp)
            result = subprocess.run([*command, '--overwrite'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 1, result.stderr)
            self.assertNotEqual(path.stat().st_mtime_ns, timestamp)

    @unittest.skipUnless(importlib.util.find_spec('tree_sitter_c'), 'optional C syntax parser unavailable')
    def test_incomplete_function_auto_fallback(self):
        before = 'static int f(Context *ctx, int length){uint32_t size=ctx->size; return external(ctx,size+length);}'
        after = before.replace('size+length', 'size+length+1')
        left, right, audit = self.pair(before, after)
        self.assertEqual(audit['backend'], 'syntax')
        self.assertTrue(audit['binding_verified'])
        self.assertIn('Context *ptr1', left)
        self.assertIn('ctx->size'.replace('ctx', 'ptr1'), left)
        self.assertNotEqual(left, right)

    @unittest.skipUnless(importlib.util.find_spec('tree_sitter_c'), 'optional C syntax parser unavailable')
    def test_syntax_preprocessor_and_shadowing(self):
        source = 'int f(Unknown *p,int n){\n#ifdef DEBUG\nlog(p,n);\n#endif\n {int n=2; use(n);} return n+p->n;}'
        norm = script.normalize_source(source)
        left, right, audit = script.normalize_variable_pair(norm, norm, backend='syntax')
        self.assertEqual(left, right)
        self.assertIn('#ifdef DEBUG', left)
        self.assertIn('return int1 + ptr1->n;', left)
        self.assertIn('use(int2)', left)
        self.assertTrue(audit['binding_verified'])

    @unittest.skipUnless(importlib.util.find_spec('tree_sitter_c'), 'optional C syntax parser unavailable')
    def test_pointer_return_and_parameter_array_binding(self):
        source = 'static Unknown *f(int n, Unknown *a[n]) {Unknown *external(void); return a[n-1];}'
        norm = script.normalize_source(source)
        left, _, audit = script.normalize_variable_pair(norm, norm, backend='syntax')
        self.assertIn('a[', source)
        self.assertNotIn('[n]', left)
        self.assertIn('[int1]', left)
        self.assertIn('external(void)', left)
        self.assertEqual(len(audit['before']), 2)

    @unittest.skipUnless(importlib.util.find_spec('tree_sitter_c'), 'optional C syntax parser unavailable')
    def test_unsupported_macro_syntax_preserved_explicitly(self):
        before = 'int f(Unknown p){if(p) FAIL(p) else return 0;}'
        after = before.replace('return 0', 'return 1')
        pair = tuple(script.normalize_source(s) for s in (before, after))
        left, right, audit = script.normalize_variable_pair(*pair)
        self.assertEqual((left, right), pair)
        self.assertEqual(audit['backend'], 'unchanged')
        self.assertFalse(audit['binding_verified'])
        self.assertFalse(audit['normalization_applied'])
        with self.assertRaises(ValueError):
            script.normalize_variable_pair(*pair, backend='syntax')
