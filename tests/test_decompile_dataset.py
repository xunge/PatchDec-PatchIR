import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'scripts/build_decompile_dataset.py'


class DecompileDatasetTests(unittest.TestCase):
    def test_project_split_filter_target_and_reproducibility(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            objects = root / 'c'
            objects.mkdir()
            db = root / 'v.db'
            conn = sqlite3.connect(db)
            conn.execute('CREATE TABLE vulnerabilities(id INTEGER, repo_name TEXT, func_before TEXT, func TEXT)')
            for key in range(1, 11):
                project = 'short' if key <= 2 else 'long' if key <= 6 else f'other{key}'
                code = '\n'.join([f'int f{key}() {{'] + ['work();'] * (key * 10) + ['}'])
                conn.execute('INSERT INTO vulnerabilities VALUES(?,?,?,?)', (key, project, code, code + '\n'))
                d = objects / str(key)
                d.mkdir()
                (d / f'patchir_o1_{0 if key == 10 else 2}.diff').write_text('patch')
                (d / 'before_clang_o1.asm').write_text(f'<f{key}>\nmov $1,%eax\nret\n')
                (d / 'after_clang_o1.asm').write_text(f'<f{key}>\nmov $2,%eax\nret\n')
                (d / 'source_norm.diff').write_text(f'-return {key};\n+return {key+1};\n')
                (d / 'source_val_norm.diff').write_text('WRONG TARGET')
            # A missing ASM and a stale conflicting zero patch must be skipped.
            (objects / '9/after_clang_o1.asm').unlink()
            (objects / '8/patchir_o1_0.diff').write_text('')
            conn.commit()
            conn.close()
            output = root / 'out/data.jsonl'
            command = [sys.executable, '-B', str(SCRIPT), '--root', str(objects), '--db', str(db),
                       '--output', str(output), '--validation-ratio', '0.3']
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            rows = [json.loads(s) for s in output.read_text().splitlines()]
            self.assertEqual(len(rows), 7)
            self.assertEqual(set(rows[0]), {'source', 'target', 'category'})
            self.assertEqual(rows[0]['source'], 'Given the before and after assembly, reconstruct and output the complete C source code unified diff.\n[BEFORE ASM]\n<f1>\nmov $1,%eax\nret\n\n[AFTER ASM]\n<f1>\nmov $2,%eax\nret\n')
            self.assertEqual(rows[0]['target'], '-return 1;\n+return 2;\n')
            self.assertEqual(rows[0]['category'], 'decompile')
            train = json.loads(output.with_name('data.train_ids.json').read_text())
            val = json.loads(output.with_name('data.validation_ids.json').read_text())
            self.assertEqual(val, [1, 2])
            self.assertEqual(train, [3, 4, 5, 6, 7])
            original = output.read_bytes()
            result = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0)
            result = subprocess.run([*command, '--overwrite'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(output.read_bytes(), original)

    def test_duplicate_inputs_cannot_cross_projects(self):
        self.assertTrue(SCRIPT.exists(), 'dataset builder missing')
        from scripts.build_decompile_dataset import assign_splits
        rows = [dict(id=i, project=f'p{i}', lines=i, source_hash=f's{i}', asm_hash='shared' if i<3 else 'unique')
                for i in range(1, 4)]
        train, val = assign_splits(rows, 0.5)
        self.assertEqual(1 in val, 2 in val)
        self.assertFalse(set(train) & set(val))
        self.assertEqual(set(train) | set(val), {1, 2, 3})
