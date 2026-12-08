"""Contracts for minimal publication and isolated batch generation."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from integration_tests.test_integration import fixture, export_dir, attach_modules, fake_result
from patchdec_pipeline.store import create


class MinimalTests(unittest.TestCase):
    def row(self, d, sid='s1', **kw):
        r=attach_modules(fixture(sid=sid, **kw),d)
        r['assembly_raw_before']='0: call helper\n1: mov eax, 1'
        r['assembly_raw_after']='0: call helper\n1: mov eax, 2'
        return r

    def test_minimal_keeps_three_patchir_fields_and_no_metadata(self):
        from patchdec_pipeline.minimal import training_row
        with tempfile.TemporaryDirectory() as tmp:
            r=self.row(Path(tmp)); r.update(fake_result(r))
            out=training_row(r)
            self.assertEqual(set(out),set(('sample_id project patch_id optimization '
                'source_before source_after source_normalized_before source_normalized_after '
                'source_normalized_diff assembly_raw_before assembly_raw_after '
                'assembly_normalized_before assembly_normalized_after patchir_before patchir_after patchir_diff').split()))
            self.assertEqual(out['source_normalized_before'],r['source_canonical_before'])
            self.assertEqual(out['patchir_after'],r['patchir_after'])
            del r['assembly_raw_after']
            with self.assertRaisesRegex(ValueError,'assembly_raw_after'):training_row(r)

    def test_global_merge_blocks_conflicts_and_preserves_results(self):
        from patchdec_pipeline.merge import merge_caches
        from patchdec_pipeline.minimal import publish_minimal, audit_minimal
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp); rows=[self.row(d,'s1'),self.row(d,'s2',after_num=3),
                               self.row(d,'s3',before_num=4,after_num=5)]
            rows[1]['assembly_normalized_after']=rows[0]['assembly_normalized_after']
            inputs=[];caches=[]
            for i,r in enumerate(rows):
                inp=d/f'in{i}';export_dir(inp,[r]);inputs.append(str(inp))
                cache=d/f'b{i}.sqlite';caches.append(str(cache))
                db=create(cache,[inp],{'test':1})
                db.execute("UPDATE rows SET status='ok', result=?",(json.dumps(fake_result(r)),));db.commit();db.close()
            db=merge_caches(d/'global.sqlite',inputs,caches)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM rows WHERE status='blocked'").fetchone()[0],2)
            manifest=publish_minimal(db,d/'out');db.close()
            self.assertEqual(manifest['variants'],{'train':1,'validation':0,'test':0})
            self.assertEqual(set(p.name for p in (d/'out').iterdir()),{'train.jsonl','validation.jsonl','test.jsonl','manifest.json'})
            self.assertEqual(audit_minimal(d/'out')['issues'],[])
            (d/'out/train.jsonl').write_text('')
            self.assertTrue(audit_minimal(d/'out')['issues'])


class GenerationTests(unittest.TestCase):
    def test_batches_pin_refs_without_touching_sources_and_use_llvm18(self):
        from patchdec_pipeline.generation import partition, batch_config
        self.assertEqual(partition(['c','b','a','d','e'],2),[['a','b'],['c','d'],['e']])
        with self.assertRaises(ValueError):partition(['a'],0)
        base={'toolchain':{'major':14},'build':{'inner_jobs':16},'projects':[{'name':'a','ref':'HEAD'},{'name':'b'}], 'splits':{'test':['b']}}
        cfg=batch_config(base,['a'],{'a':'abc'}, {'clang':'/bin/clang-18','llc':'/bin/llc-18','objdump':'/bin/llvm-objdump-18'},1)
        self.assertEqual(cfg['toolchain']['major'],18)
        self.assertEqual(cfg['projects'],[{'name':'a','ref':'abc'}])
        self.assertEqual(cfg['build']['inner_jobs'],1)
        self.assertEqual(cfg['splits'],{'test':['b']})
        self.assertEqual(base['toolchain']['major'],14)

    def test_progress_reports_complete_counters(self):
        from patchdec_pipeline.progress import emit, ProgressReader
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'events'
            with patch.dict(os.environ,{'PATCHDEC_PROGRESS_FILE':str(p)}):
                emit('normalize',2,5,failed=1)
                emit('normalize',5,5,failed=2)
            reader=ProgressReader();state=reader.read(p)
            self.assertEqual(state['completed'],5);self.assertEqual(state['total'],5)
            self.assertEqual(state['failed'],2)
            self.assertEqual(reader.read(p),state)

    def test_resume_detects_changed_identity_and_artifacts(self):
        from patchdec_pipeline.generation import stage_valid, save_stage, check_identity
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);p=d/'data';p.write_text('one')
            save_stage(d,'export',[p])
            self.assertTrue(stage_valid(d,'export'))
            p.write_text('two');self.assertFalse(stage_valid(d,'export'))
            check_identity(d,{'version':18},False)
            check_identity(d,{'version':18},True)
            with self.assertRaisesRegex(ValueError,'changed'):check_identity(d,{'version':14},True)
            with self.assertRaises(FileExistsError):check_identity(d,{'version':18},False)

    def test_failed_child_is_logged_and_does_not_mark_stage_complete(self):
        from patchdec_pipeline.generation import run_stage
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp)
            with self.assertRaisesRegex(RuntimeError,'failed'):
                run_stage(d,'bad',[sys.executable,'-c','print("failure evidence");raise SystemExit(3)'],d,os.environ.copy(),[])
            self.assertFalse((d/'bad.done.json').exists())
            self.assertIn('failure evidence',(d/'bad.log').read_text())

class CaptureSetupTests(unittest.TestCase):
    def test_setup_creates_compiler_names_accepted_by_build_database(self):
        import shutil, subprocess, sys
        import yaml
        clang=shutil.which('clang-18')
        if not clang:self.skipTest('clang18 unavailable')
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);(d/'repos').mkdir()
            base=d/'base.yaml';base.write_text(yaml.safe_dump({'toolchain':{'clang':clang,'major':18},'build':{}}))
            subprocess.run([sys.executable,str(root/'scripts/patchdec_v323/patchdec_context_v31.py'),'setup',
                '--config',str(base),'--git-root',str(d/'repos'),'--root',str(d/'work'),
                '--out-config',str(d/'config.yaml'),'--real-clang',clang],check=True,capture_output=True)
            cfg=yaml.safe_load((d/'config.yaml').read_text());compiler=Path(cfg['toolchain']['clang'])
            self.assertEqual(compiler.name,'clang-18')
            cxx=Path(str(compiler).replace('clang','clang++'))
            self.assertTrue(cxx.is_file())
            version=subprocess.check_output([str(cxx),'--version'],text=True)
            self.assertIn('version 18.',version)

class NativeBatchedTests(unittest.TestCase):
    def test_two_isolated_batches_run_resume_and_reject_changed_refs(self):
        """Run the real compiler/capture/normalizer/PatchIR on disposable Git repos."""
        import shutil, subprocess
        import yaml
        py=os.environ.get('PATCHDEC_TEST_PYTHON')
        fmt=os.environ.get('PATCHDEC_TEST_FORMAT')
        if not py or not fmt:self.skipTest('set PATCHDEC_TEST_PYTHON and PATCHDEC_TEST_FORMAT for full native fixture')
        root=Path(__file__).resolve().parents[1]
        pd=root.parent/'patchdec-dataset'
        with tempfile.TemporaryDirectory(prefix='patchdec-e2e-') as tmp:
            d=Path(tmp);repos=d/'repos';repos.mkdir()
            for name,mul,old,new in [('alpha',3,1,2),('beta',7,3,4),('gamma',11,5,6)]:
                repo=repos/name;repo.mkdir()
                def git(*args):return subprocess.check_output(['git','-C',str(repo),*args],stderr=subprocess.STDOUT).decode().strip()
                git('init','-q');git('config','user.name','Fixture');git('config','user.email','fixture@example.test')
                (repo/'calc.c').write_text(f'int calc(int x) {{ return x * {mul} + {old}; }}\n')
                if name=='beta':(repo/'CMakeLists.txt').write_text('cmake_minimum_required(VERSION 3.20)\nproject(sample C CXX)\nadd_library(sample STATIC calc.c)\n')
                git('add','.');git('commit','-qm','before')
                (repo/'calc.c').write_text(f'int calc(int x) {{ return x * {mul} + {new}; }}\n')
                git('add','.');git('commit','-qm','after')
            cfg={'toolchain':{'major':14},'build':{'inner_jobs':1},
                 'mining':{'parser':'tree-sitter','min_tokens':1,'max_tokens':1000,'max_lines':100},
                 'projects':[{'name':'alpha','url':'local-alpha','ref':'HEAD','build':{'kind':'manual','flags':[]}},
                             {'name':'beta','url':'local-beta','ref':'HEAD','build':{'kind':'cmake'}},
                             {'name':'gamma','url':'local-gamma','ref':'HEAD','build':{'kind':'manual','flags':[]}}],
                 'splits':{'test':['beta']}}
            base=d/'config.yaml';base.write_text(yaml.safe_dump(cfg))
            cmd=[py,str(root/'scripts/generate_dataset.py'),'--patchdec-root',str(pd),'--git-root',str(repos),
                 '--base-config',str(base),'--work-root',str(d/'clang18_work'),'--out',str(d/'out'),
                 '--batch-size','1','--batch-processes','2','--opts','0','--clang-format',fmt,'--no-progress']
            probe=subprocess.run(cmd+['--dry-run'],text=True,capture_output=True,timeout=30)
            self.assertEqual(probe.returncode,0,probe.stderr)
            self.assertFalse((d/'clang18_work').exists())
            result=subprocess.run(cmd,text=True,capture_output=True,timeout=180)
            evidence=result.stderr+result.stdout
            if result.returncode:
                evidence+='\n'+'\n'.join(str(p)+'\n'+p.read_text()[-8000:] for p in (d/'clang18_work').glob('batch-*/*.log'))
            self.assertEqual(result.returncode,0,evidence)
            manifest=json.loads((d/'out/manifest.json').read_text())
            self.assertEqual(manifest['variants'],{'train':2,'validation':0,'test':1})
            stages=set()
            for file in (d/'clang18_work').glob('batch-*/events.jsonl'):
                events=[json.loads(line) for line in file.read_text().splitlines()]
                stages.update(e['stage'] for e in events)
                self.assertEqual(events[-1]['stage'],'done')
            self.assertTrue({'mine','compile-commits','assemble-variants','normalize','patchir'}<=stages)
            before=(d/'out/train.jsonl').read_bytes()
            result=subprocess.run(cmd+['--resume'],text=True,capture_output=True,timeout=30)
            self.assertEqual(result.returncode,0,result.stderr)
            self.assertEqual((d/'out/train.jsonl').read_bytes(),before)
            # Resume all per-batch checkpoints, not just the final-output shortcut.
            shutil.rmtree(d/'out')
            # Simulate the crash window after stats published its final SQLite.
            (d/'clang18_work/batch-01/normalize.done.json').unlink()
            (d/'clang18_work/batch-01/normalization.sqlite.report.json').unlink()
            result=subprocess.run(cmd+['--resume','--batch-processes','1'],text=True,capture_output=True,timeout=90)
            self.assertEqual(result.returncode,0,result.stderr+result.stdout)
            self.assertEqual((d/'out/train.jsonl').read_bytes(),before)
            # Retrying a completed run creates a new immutable output, reusing verified source work.
            retried=subprocess.run(cmd+['--resume','--retry-failed','--out',str(d/'retry-out')],text=True,capture_output=True,timeout=90)
            self.assertEqual(retried.returncode,0,retried.stderr+retried.stdout)
            self.assertEqual((d/'retry-out/train.jsonl').read_bytes(),before)
            repo=repos/'alpha';git('commit','--allow-empty','-qm','changed-ref')
            result=subprocess.run(cmd+['--resume'],text=True,capture_output=True,timeout=30)
            self.assertNotEqual(result.returncode,0)
            self.assertIn('identity',result.stderr)

class ResumeSafetyTests(unittest.TestCase):
    def test_completed_stage_with_damaged_output_stops_before_rerun(self):
        from patchdec_pipeline.generation import run_stage, save_stage
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);output=d/'artifact';output.write_text('good');save_stage(d,'export',[output])
            output.write_text('damaged')
            with self.assertRaisesRegex(ValueError,'damaged'):
                run_stage(d,'export',[sys.executable,'-c','raise SystemExit(5)'],d,os.environ.copy(),[output],resume=True)
            self.assertFalse((d/'export.log').exists())

    def test_cxx_only_replaces_compiler_basename(self):
        import importlib.util
        path=Path(__file__).resolve().parents[2]/'patchdec-dataset/patchdec/build.py'
        # Import through the upstream package so relative imports retain their meaning.
        import sys
        sys.path.insert(0,str(path.parents[1]))
        from patchdec.build import environment
        env=environment({'clang':'/runs/clang18_all45/work/bin/clang-18'})
        self.assertEqual(env['CXX'],'/runs/clang18_all45/work/bin/clang++-18')

class GlobalProgressTests(unittest.TestCase):
    def test_global_index_and_filter_emit_progress(self):
        from patchdec_pipeline.export import prepare_cohort
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);inp=d/'input';export_dir(inp,[fixture()]);events=d/'events'
            with patch.dict(os.environ,{'PATCHDEC_PROGRESS_FILE':str(events)}):
                db=create(d/'index.sqlite',[inp],{'test':1})
                prepare_cohort(db);db.close()
            stages={json.loads(line)['stage'] for line in events.read_text().splitlines()}
            self.assertTrue({'global-index','cohort-filter'}<=stages)

class CancellationTests(unittest.TestCase):
    def test_interrupted_stage_stops_detached_descendant(self):
        import signal, subprocess, sys, time
        root=Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);pidfile=d/'pid'
            child='import time;time.sleep(120)'
            stage='import subprocess,sys,time;from pathlib import Path;p=subprocess.Popen([sys.executable,"-c",'+repr(child)+'],start_new_session=True);Path('+repr(str(pidfile))+').write_text(str(p.pid));time.sleep(120)'
            script='from patchdec_pipeline.generation import run_stage;from pathlib import Path;import os,sys;run_stage(Path('+repr(str(d))+'),"wait",[sys.executable,"-c",'+repr(stage)+'],Path('+repr(str(d))+'),os.environ.copy(),[])'
            env={**os.environ,'PYTHONPATH':str(root)}
            process=subprocess.Popen([sys.executable,'-c',script],env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            pid=None
            try:
                deadline=time.monotonic()+10
                while not pidfile.exists() and time.monotonic()<deadline:time.sleep(.05)
                self.assertTrue(pidfile.exists());pid=int(pidfile.read_text())
                process.send_signal(signal.SIGINT);process.wait(timeout=15)
                time.sleep(.1)
                stat=Path(f'/proc/{pid}/stat')
                self.assertTrue(not stat.exists() or stat.read_text().split(') ')[1].startswith('Z '),'detached descendant survived interruption')
            finally:
                if process.poll() is None:process.kill();process.wait()
                if pid:
                    try:os.kill(pid,signal.SIGKILL)
                    except ProcessLookupError:pass

class InterruptedIndexTests(unittest.TestCase):
    def test_only_uncommitted_empty_index_can_be_restarted(self):
        from patchdec_pipeline.store import discard_empty_index
        import sqlite3
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'index.sqlite'
            db=sqlite3.connect(p)
            db.executescript('CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT);CREATE TABLE rows(sid TEXT);')
            db.close()
            self.assertTrue(discard_empty_index(p));self.assertFalse(p.exists())
            db=sqlite3.connect(p)
            db.executescript("CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT);CREATE TABLE rows(sid TEXT);INSERT INTO rows VALUES('s1');")
            db.close()
            with self.assertRaisesRegex(ValueError,'committed'):discard_empty_index(p)
            self.assertTrue(p.exists())
