"""Correspondence must survive presentation-only changes without hiding edits."""
import json
from pathlib import Path
import tempfile
import unittest

import test_pipeline
from patchir.driver import Toolchain, function_diff


class AlignmentFeatureTests(unittest.TestCase):
    def compare(self, before, after):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        d = Path(tmp.name)
        (d/'a.ll').write_text(before)
        (d/'b.ll').write_text(after)
        result = function_diff(Toolchain(test_pipeline.PLUGIN), d/'a.ll', d/'b.ll',
                               d/'model.diff', audit=d/'audit')
        return result, d

    def test_metadata_presence_does_not_rename_repeated_loads(self):
        before = '''define i32 @f(ptr %p, ptr %q) {
%a = load i32, ptr %p
%b = load i32, ptr %q
%c = add i32 %a, %b
ret i32 %c
}'''
        after = before.replace('ptr %p\n', 'ptr %p, !annotation !0\n').replace(
            'ptr %q\n', 'ptr %q, !annotation !0\n') + '\n!0 = !{!"retained"}'
        result, d = self.compare(before, after)
        self.assertEqual(result['changed_lines'], 0)
        self.assertIn('!annotation', (d/'audit/after.pir').read_text())
        self.assertIn('retained', (d/'audit/patch.diff').read_text())

    def test_split_block_keeps_load_with_same_address_and_use(self):
        before='''declare void @log(i32)
define i32 @f(ptr %p, ptr %counter, i1 %c) {
entry:
%v = load i32, ptr %p, !annotation !0
call void @log(i32 %v)
br label %tail
tail: %v2 = load i32, ptr %p
ret i32 %v2
end: ret i32 0
}
!0 = !{!"old load"}'''
        after=before.replace('entry:\n','''entry:
%count = load i32, ptr %counter, !annotation !0
%ok = icmp ne i32 %count, 0
br i1 %ok, label %work, label %end
work:
''')
        after=after.replace('declare void @log(i32)', 'declare void @log(i32)\ndeclare void @trace()').replace(
            'call void @log(i32 %v)', 'call void @log(i32 %v)\ncall void @trace()')
        after=after.replace('br label %tail', 'br i1 %c, label %tail, label %end')
        _,d=self.compare(before,after)
        f=lambda name:json.loads((d/'audit'/name).read_text())['functions'][0]
        old,new=f('before.pir.json'),f('after.unaligned.pir.json')
        def logged_value(fn):
            return next(n['operand_refs'][0]['text'][1:] for bb in fn['regions']
                        for n in bb['instructions'] if '@log(' in n['text'])
        mapping=json.loads((d/'audit/alignment.json').read_text())['maps']['f']
        self.assertEqual(mapping[logged_value(new)],logged_value(old))

    def test_load_use_roles_cannot_override_known_pointer_correspondence(self):
        before='''declare void @log(i32)
define i32 @f(ptr %p, ptr %q) {
%p1 = getelementptr i8, ptr %p, i64 1
%p2 = getelementptr i8, ptr %p1, i64 1
%q1 = getelementptr i8, ptr %q, i64 1
%q2 = getelementptr i8, ptr %q1, i64 1
%a = load i32, ptr %p2
%b = load i32, ptr %q2
call void @log(i32 %a)
ret i32 %b
}'''
        after=before.replace('@log(i32 %a)', '@log(i32 %b)').replace('ret i32 %b', 'ret i32 %a')
        result,d=self.compare(before,after)
        self.assertGreater(result['changed_lines'],0)
        audit=d/'audit'
        f=lambda name:json.loads((audit/name).read_text())['functions'][0]
        loads=lambda fn:[n for bb in fn['regions'] for n in bb['instructions'] if n['opcode']=='load']
        old,new=loads(f('before.pir.json')),loads(f('after.unaligned.pir.json'))
        mapping=json.loads((audit/'alignment.json').read_text())['maps']['f']
        # The address chains still refer to the same parameters. Changing the
        # consumers must not exchange the names of those two reads.
        for a,b in zip(old,new):
            self.assertEqual(mapping[b['name']],a['name'])

    def test_padding_insertion_matches_addresses_not_field_ordinals(self):
        before = '''target datalayout = "e-p:64:64-i64:64"
%S = type {i8, ptr, ptr, ptr}
define void @f(ptr %p) {
%x = getelementptr %S, ptr %p, i64 0, i32 1
store ptr null, ptr %x
%y = getelementptr %S, ptr %p, i64 0, i32 2
store ptr null, ptr %y
%z = getelementptr %S, ptr %p, i64 0, i32 3
store ptr null, ptr %z
ret void
}'''
        after = before.replace('{i8, ptr, ptr, ptr}', '{i8, i32, ptr, ptr, ptr}')
        for index in (3, 2, 1):
            after = after.replace(f'i32 {index}\n', f'i32 {index+1}\n')
        after = after.replace('ret void', '%extra = getelementptr %S, ptr %p, i64 0, i32 1\nstore i32 0, ptr %extra\nret void')
        result, d = self.compare(before, after)
        self.assertEqual(result['changed_lines'], 2)
        added = [l for l in (d/'model.diff').read_text().splitlines() if l.startswith('+')]
        self.assertIn('addr(%a0, 4)', added[0])
        self.assertIn('store i32 0', added[1])
        self.assertIn('i32 4', (d/'audit/after.pir').read_text())
        inverse, _ = self.compare(after, before)
        self.assertEqual(inverse['changed_lines'], 2)

    def test_real_layout_shift_and_access_edit_remain_visible(self):
        before = '''target datalayout = "e-p:64:64-i64:64"
%S = type {i64, ptr, ptr}
define ptr @f(ptr %p) {
%x = getelementptr %S, ptr %p, i64 0, i32 1
%v = load ptr, ptr %x
ret ptr %v
}'''
        after = before.replace('{i64, ptr, ptr}', '{i64, i64, ptr, ptr}').replace('i32 1', 'i32 2')
        result, d = self.compare(before, after)
        self.assertGreater(result['changed_lines'], 0)
        self.assertIn('addr(%a0, 8)', (d/'model.diff').read_text())
        self.assertIn('addr(%a0, 16)', (d/'model.diff').read_text())

    def test_external_assertion_line_edit_keeps_block_names(self):
        before = '''@cond1 = external hidden unnamed_addr constant [4 x i8]
@cond2 = external hidden unnamed_addr constant [4 x i8]
@file = external hidden unnamed_addr constant [8 x i8]
@func = external hidden unnamed_addr constant [4 x i8]
declare void @__assert_fail(ptr, ptr, i32, ptr)
define void @f(i1 %c, i1 %d) {
entry: br i1 %c, label %bad1, label %check
check: br i1 %d, label %bad2, label %end
bad1: call void @__assert_fail(ptr @cond1, ptr @file, i32 10, ptr @func)
unreachable
bad2: call void @__assert_fail(ptr @cond2, ptr @file, i32 20, ptr @func)
unreachable
end: ret void
}'''
        result, d = self.compare(before, before.replace('i32 10', 'i32 11').replace('i32 20', 'i32 21'))
        self.assertEqual(result['changed_lines'], 4)
        self.assertNotIn('new_r', (d/'model.diff').read_text())
        result, d = self.compare(before, before.replace('ptr @cond1,', 'ptr @cond2,'))
        self.assertGreater(result['changed_lines'], 0)
        self.assertIn('@cond2', (d/'audit/after.pir').read_text())

    def test_external_global_missing_content_is_reported(self):
        text = '@g = external constant [8 x i8]\ndefine ptr @f() { ret ptr @g }'
        _, d = self.compare(text, text)
        meta = json.loads((d/'audit/before.pir.json').read_text())
        ref = meta['functions'][0]['regions'][0]['instructions'][0]['operand_refs'][0]
        self.assertEqual(ref.get('global_content'), 'unavailable')
        self.assertNotIn('match_constant', ref)

    def test_global_inside_constant_expression_is_reported(self):
        text = '''@g = external constant [8 x i8]
define ptr @f() {
ret ptr getelementptr ([8 x i8], ptr @g, i64 0, i64 1)
}'''
        _, d = self.compare(text, text)
        q = json.loads((d/'audit/alignment.json').read_text())['quality']['f']
        self.assertEqual(q['unresolved_globals']['before'], ['@g'])
        self.assertEqual(q['unresolved_globals']['after'], ['@g'])


if __name__ == '__main__':
    unittest.main()
