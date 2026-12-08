"""The public driver facade and focused modules must work independently."""
import importlib
from pathlib import Path
import tempfile
import unittest


class ModuleBoundaryTests(unittest.TestCase):
    def test_public_workflow_through_focused_modules(self):
        from patchir import driver
        modules = {}
        for name in ('toolchain', 'artifacts', 'comparison', 'function_diff', 'batch'):
            with self.subTest(module=name):
                try:
                    modules[name] = importlib.import_module('patchir.' + name)
                except ModuleNotFoundError:
                    self.fail(f'missing workflow module: {name}')
        self.assertEqual(len(modules), 5)
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            a, b = d/'a', d/'b'
            a.write_text('old\n'); b.write_text('new\n')
            self.assertEqual(modules['comparison'].diff(a, b), driver.diff(a, b))
            modules['artifacts'].write_json(d/'data.json', {'ok': True})
            self.assertIn('true', (d/'data.json').read_text())
            self.assertIs(driver.Toolchain, modules['toolchain'].Toolchain)
            self.assertIs(driver.function_diff, modules['function_diff'].function_diff)
