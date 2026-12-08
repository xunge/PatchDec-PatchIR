"""Launchers honor their documented default and explicit project locations."""
import csv
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from test_pipeline import ROOT, PLUGIN


class ProjectLocationTests(unittest.TestCase):
    def setup_inputs(self, directory):
        shadow=directory/'patchir';shadow.mkdir()
        (shadow/'__init__.py').write_text('')
        (shadow/'__main__.py').write_text('raise SystemExit(73)\n')
        samples=directory/'samples';sample=samples/'abc';sample.mkdir(parents=True)
        for level in (0,3):
            for side,value in (('before',1),('after',2)):
                (sample/f'{side}_clang_o{level}.ll').write_text(f'define i32 @f() {{ ret i32 {value} }}')
        env={k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PATCHIR_PLUGIN')}
        env['PYTHONDONTWRITEBYTECODE']='1'
        return samples,env

    def test_evaluator_uses_caller_project_unless_explicitly_overridden(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);samples,env=self.setup_inputs(d)
            for label,extra in [('caller',[]),('explicit',['--project-root',str(ROOT)])]:
                with self.subTest(project=label):
                    result=subprocess.run([sys.executable,str(ROOT/'evaluate_patchir.py'),
                        '--samples-dir','samples','--output-dir',label,'--levels','0','--jobs','1',*extra],
                        cwd=d,env=env,capture_output=True,text=True,timeout=30)
                    self.assertEqual(result.returncode,0,result.stdout+result.stderr)
                    with (d/label/'details.csv').open(encoding='utf-8-sig') as f: rows=list(csv.DictReader(f))
                    if label=='caller':
                        # The deliberately failing caller package demonstrates
                        # which project was selected; evaluation records errors.
                        self.assertEqual(rows[0]['status'],'failed')
                        self.assertEqual(rows[0]['error_type'],'patchir_exit')
                        self.assertIn('exit=73',rows[0]['error'])
                    else:
                        self.assertEqual(rows[0]['status'],'ok')
                        self.assertEqual(rows[0]['changed_lines'],'2')

    def test_selector_uses_script_project_by_default(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);samples,env=self.setup_inputs(d)
            (d/'details.csv').write_text('sample,opt,status,added,deleted,changed_lines\nabc,O0,ok,1,1,2\n')
            result=subprocess.run([sys.executable,str(ROOT/'select_top_patchir_diffs.py'),
                '--samples-dir','samples','--details','details.csv','--output-dir','out',
                '--levels','0','--jobs','1','--run'],cwd=d,env=env,capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn('+  ret i32 2',(d/'out/diffs/abc/o0.diff').read_text())

    def test_shell_wrapper_preserves_caller_relative_paths(self):
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);samples,env=self.setup_inputs(d)
            # A tiny real CMake project exercises the launcher without rebuilding
            # the full plugin recursively inside CTest. Use the verified plugin.
            project=d/'own project';(project/'scripts').mkdir(parents=True)
            shutil.copy2(ROOT/'scripts/run.sh',project/'scripts/run.sh')
            shutil.copytree(ROOT/'patchir',project/'patchir',ignore=shutil.ignore_patterns('__pycache__'))
            (project/'CMakeLists.txt').write_text('cmake_minimum_required(VERSION 3.20)\nproject(launcher NONE)\n')
            (project/'build').mkdir();shutil.copy2(PLUGIN,project/'build/PatchIR.so')
            result=subprocess.run(['bash',str(project/'scripts/run.sh'),
                'samples/abc/before_clang_o0.ll','samples/abc/after_clang_o0.ll','relative out'],
                cwd=d,env=env,capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stdout+result.stderr)
            self.assertIn('+  ret i32 2',(d/'relative out/patch.diff').read_text())
