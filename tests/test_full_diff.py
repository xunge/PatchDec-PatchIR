"""Full-context unified patches retain complete input and output texts."""
from pathlib import Path
import tempfile
import unittest
from patchir.driver import diff
from patchir.metrics import changed_lines

class FullDiffTests(unittest.TestCase):
    def check_roundtrip(self, before, after):
        with tempfile.TemporaryDirectory() as td:
            a,b=Path(td)/'a',Path(td)/'b'
            a.write_text(before);b.write_text(after)
            patch=diff(a,b)
        body=patch.splitlines(keepends=True)[2:]
        left=''.join(line[1:] for line in body if line.startswith((' ','-')))
        right=''.join(line[1:] for line in body if line.startswith((' ','+')))
        self.assertEqual(left,before)
        self.assertEqual(right,after)
        return patch

    def test_middle_edit_includes_whole_function_and_context(self):
        before='@g = global i32 1\ndefine i32 @f() {\n'+''.join(f'  %v{i} = add i32 {i}, 1\n' for i in range(50))+'  ret i32 7\n}\n'
        patch=self.check_roundtrip(before,before.replace('add i32 25, 1','add i32 25, 2'))
        self.assertEqual(changed_lines(patch),2)
        self.assertIn(' define i32 @f()',patch)
        self.assertIn('   ret i32 7',patch)

    def test_multiple_functions_and_context_only_change(self):
        before='@g = global i32 1\n'+''.join(f'define i32 @f{i}() {{\n  ret i32 {i}\n}}\n' for i in range(20))
        self.check_roundtrip(before,before.replace('@g = global i32 1','@g = global i32 2'))
        self.check_roundtrip(before,before+'define void @new() {\n  ret void\n}\n')
        self.check_roundtrip(before,'define void @replacement() {\n  ret void\n}\n')

    def test_identical_input_still_has_no_diff(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'a';p.write_text('define void @f() { ret void }\n')
            self.assertEqual(diff(p,p),'')
