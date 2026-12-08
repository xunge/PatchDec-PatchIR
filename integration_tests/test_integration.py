"""Integration tests; native LLVM test is conditional, never faked as a pass."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
from patchdec_pipeline.common import VERSION,SPLITS,full_diff,roundtrip,project_symbols,changed,file_sha
from patchdec_pipeline.store import create,report
from patchdec_pipeline.augment import augment,snapshot_module
from patchdec_pipeline.export import publish,TASKS
from patchdec_pipeline.audit import audit
from patchdec_pipeline.tokens import analyze

ROOT=Path(__file__).resolve().parents[1]


def fixture(sid='s1',split='train',project='demo',variant='O0',before_num=1,after_num=2):
    a=f'int func0(int arg0) {{\n  return func1(arg0) + {before_num};\n}}\n'
    b=a.replace(f'+ {before_num};',f'+ {after_num};')
    ia=f'define i32 @func0(i32 %ssa0) {{\n  %ssa1 = add i32 %ssa0, {before_num}\n  ret i32 %ssa1\n}}\n';ib=ia.replace(f', {before_num}',f', {after_num}')
    checks={'instruction_bytes_verified':True,'negative_relative_relocation':0,'relocation_out_of_function':0,'relocation_section_valid':True,'relocation_instruction_binding':'passed'}
    projection={s:{'protocol':'elf-intel-v1.1',**{k:True for k in ('instruction_bytes_equal','instruction_order_equal','local_labels_equal','data_equal','function_slots_only','reversible')}} for s in ('before','after')}
    ids={s:{'function':{'target':'func0'},'context_aliases':[{'kind':'func','original':'helper','normalized':'func1'}]} for s in ('before','after')}
    return {'sample_id':sid,'patch_id':'p'+sid,'project':project,'function_name':'target','optimization':variant,'split':split,'normalization_version':VERSION,'assembly_protocol':'elf-intel-v1.1',
            'source_before':a.replace('func0','target').replace('func1','helper'),'source_after':b.replace('func0','target').replace('func1','helper'),
            'source_canonical_before':a,'source_canonical_after':b,'source_canonical_diff':full_diff(a,b),
            'assembly_normalized_before':f'func0:\n  0: movl ${before_num}, %eax\n','assembly_normalized_after':f'func0:\n  0: movl ${after_num}, %eax\n',
            'llvm_ir_normalized_before':ia,'llvm_ir_normalized_after':ib,'llvm_ir_normalized_diff':full_diff(ia,ib),
            'function_symbol_mapping':{'target':'func0','helper':'func1'},'identifier_mapping':ids,
            'normalization_quality':{'training_eligible':True,'flags':[],'export_flags':[],'ast_binding_validation':'passed','canonical_validation':{s:'whole_module_ir_equal' for s in ('before','after')},'assembly_mode':'function-only','binary_validation':{'projection':projection,'before':checks,'after':checks,'source_binary_symbol_agreement':{'conflicts':[]}}}}


def export_dir(path,rows):
    path.mkdir();counts={}
    for s in SPLITS:
        selected=[r for r in rows if r['split']==s];counts[s]=len(selected)
        (path/(s+'.jsonl')).write_text(''.join(json.dumps(r)+'\n' for r in selected))
    (path/'manifest.json').write_text(json.dumps({'version':VERSION,'variants':counts,'include_uncertain':False}))


def attach_modules(r,d):
    r['metadata']={};r['normalization_context_used']={}
    for side,num in [('before',1),('after',2)]:
        # LLVM 14 typed pointer input with full global context; LLVM 18 should
        # upgrade it, verify it, and keep a visible direct helper call.
        text=f'''target datalayout = "e-p:64:64-i64:64"
target triple = "x86_64-pc-linux-gnu"
@message = private unnamed_addr constant [4 x i8] c"abc\\00"
declare i32 @helper(i32)
define i32 @unrelated() {{ ret i32 42 }}
define i32 @target(i32 %x) {{
entry:
  %slot = alloca i32, align 4
  store i32 %x, i32* %slot, align 4
  %v = load i32, i32* %slot, align 4
  %call = call i32 @helper(i32 %v)
  %out = add i32 %call, {num}
  ret i32 %out
}}
'''
        p=d/(side+'.ll');p.write_text(text);r['metadata']['module_ir_'+side]=str(p);r['normalization_context_used'][side]={'ir_sha256':file_sha(p)}
    return r


def fake_result(r,changed_value=True):
    a=r['llvm_ir_normalized_before'];b=r['llvm_ir_normalized_after'] if changed_value else a
    p=full_diff(a,b);n=changed(p)
    return {'patchir_before':a,'patchir_after':b,'patchir_diff':p,'patchir_native_before':a,'patchir_native_after':b,'patchir_native_diff':p,
            'patchir_quality':{'eligible':changed_value,'flags':[] if changed_value else ['empty_patchir_with_nonempty_c_patch'],'native_full_modules_verified':True,'original_modules_verified':True,'diff_roundtrip':True,'patchir_changed_lines':n,'baseline_changed_lines':changed(r['llvm_ir_normalized_diff']),'unaligned_view_changed_lines':n,'input_modules':{s:{'sha256':r['normalization_context_used'][s]['ir_sha256']} for s in ('before','after')}}}


class IntegrationTests(unittest.TestCase):
    def test_full_context_equal_and_roundtrip(self):
        for a,b in [('a\nb\n','a\nc\nb\n'),('a\n','a\n'),('---\n','+++\n')]:
            p=full_diff(a,b);roundtrip(p,a,b)
        self.assertEqual(changed(full_diff('a\n','a\n')),0)
        with self.assertRaises(ValueError):roundtrip('+a\n','b\n','a\n')

    def test_symbol_mapping_protects_literals_and_collision(self):
        r=fixture();x='define i32 @target(i32 %a0) {\n call i32 @helper(i32 %a0)\n call void @unknown(c"@helper")\n call void @llvm.trap()\n}\n';y=x.replace('@unknown','@func1')
        a,b,m=project_symbols(x,y,r)
        self.assertIn('@func0(',a);self.assertIn('@func1(i32',a);self.assertIn('c"@helper"',a);self.assertIn('@llvm.trap()',a)
        self.assertIn('@pir_only0',a);self.assertIn('@pir_only1',b)
        self.assertNotEqual(m['after']['func1'],'func1')

    def test_path_map_and_ir_hash(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t);r=attach_modules(fixture(),d);r['metadata']['module_ir_before']='/old/root/before.ll'
            cfg={'unit_root':t,'unit_maps':[['/old/root',t]],'max_module_mb':1}
            ev=snapshot_module(r,'before',d/'copy.ll',cfg);self.assertEqual(ev['sha256'],file_sha(d/'before.ll'))
            (d/'before.ll').write_text('bad')
            with self.assertRaisesRegex(ValueError,'hash mismatch'):snapshot_module(r,'before',d/'copy.ll',cfg)

    def test_index_global_collision_and_resume(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t);a=fixture('a');b=fixture('b','test');c=fixture('c',before_num=4,after_num=5)
            export_dir(d/'input',[a,b,c]);db=create(d/'cache',[d/'input'],{'config':'same'})
            self.assertEqual(report(db)['statuses'],{'blocked':2,'pending':1});db.close()
            db=create(d/'cache',[d/'input'],{'config':'same'},resume=True);db.close()
            with self.assertRaises(ValueError):create(d/'cache',[d/'input'],{'config':'different'},resume=True)

    def test_export_cohorts_and_audit(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t);rows=[]
            for sid,n in [('ok',1),('empty',3),('fail',5)]:
                r=fixture(sid,before_num=n,after_num=n+1);r['normalization_context_used']={s:{'ir_sha256':'a'*64} for s in ('before','after')};rows.append(r)
            export_dir(d/'input',rows);db=create(d/'cache',[d/'input'],{})
            with db:
                for r in rows[:2]:db.execute("UPDATE rows SET status='ok',result=? WHERE sid=?",(json.dumps(fake_result(r,r['sample_id']=='ok')),r['sample_id']))
                db.execute("UPDATE rows SET status='failed',error='native mock failure' WHERE sid='fail'")
            result=publish(db,d/'out');db.close()
            self.assertEqual(result['cohorts']['baseline']['variants']['train'],3)
            self.assertEqual(result['cohorts']['common']['variants']['train'],1)
            self.assertEqual(audit(d/'out')['issues'],[])
            for task in TASKS:self.assertEqual(len((d/'out/sft'/task/'train.jsonl').read_text().splitlines()),1)
            # Detect a tampered training artifact.
            p=d/'out/sft/asm_to_patchir/train.jsonl';p.write_text('')
            self.assertTrue(audit(d/'out')['issues'])

    def test_ir_task_input_conflict(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t);rows=[fixture('a',before_num=1,after_num=2),fixture('b',before_num=3,after_num=4)]
            for r in rows:r['normalization_context_used']={s:{'ir_sha256':'a'*64} for s in ('before','after')}
            export_dir(d/'input',rows);db=create(d/'cache',[d/'input'],{})
            # Same PatchIR input but different source patch: both excluded from common cohort.
            same=fake_result(rows[0])
            with db:
                for r in rows:db.execute("UPDATE rows SET status='ok',result=? WHERE sid=?",(json.dumps(same),r['sample_id']))
            result=publish(db,d/'out');db.close()
            self.assertEqual(result['ir_quarantine_reasons']['conflicting_task_labels:patchir_to_c'],2)
            self.assertEqual(json.loads((d/'out/common/manifest.json').read_text())['variants']['train'],0)

    def test_real_native_llvm18_when_available(self):
        opt=shutil.which('opt-18');plugin=Path(os.environ.get('PATCHIR_PLUGIN',ROOT/'build/PatchIR.so'))
        if not opt or not plugin.is_file():self.skipTest('requires opt-18 and rebuilt native plugin')
        with tempfile.TemporaryDirectory() as t:
            d=Path(t);r=attach_modules(fixture(),d)
            cfg={'plugin':str(plugin),'opt':opt,'timeout':120,'raw':False,'view':'model','max_module_mb':4,'unit_root':t,'unit_maps':[],'scratch':None,'audit_dir':str(d/'audit')}
            result=augment(r,cfg);q=result['patchir_quality']
            self.assertTrue(q['native_full_modules_verified']);self.assertTrue(q['eligible']);self.assertIn('@func0',result['patchir_before']);self.assertIn('@func1',result['patchir_before']);self.assertNotIn('@unrelated',result['patchir_before']);self.assertGreater(changed(result['patchir_diff']),0)
            roundtrip(result['patchir_diff'],result['patchir_before'],result['patchir_after'])

if __name__=='__main__':unittest.main()
