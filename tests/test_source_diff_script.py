import shutil
import unittest
from scripts.generate_source_diffs import source_diff, normalize_source

class SourceDiffScriptTests(unittest.TestCase):
    def test_eof_and_full_context(self):
        self.assertEqual(source_diff('int f();','int f();\n'),'')
        diff=source_diff('a\nb\nc','a\nx\nc')
        self.assertEqual(diff,' a\n-b\n+x\n c\n')
        self.assertNotIn('No newline',diff)

    @unittest.skipUnless(shutil.which('clang') and shutil.which('clang-format'), 'Clang tools unavailable')
    def test_comments_layout_literals_and_macros(self):
        before='int/**/f(){/*note*/return 1;}//end'
        after='int f() {\n return 1;\n}\n'
        self.assertEqual(normalize_source(before),normalize_source(after))
        self.assertEqual(normalize_source('int f(){\nint x=1;\n// note\n\nreturn x;}'),normalize_source('int f(){int x=1; return x;}'))
        text='const char *s = "http://a/*keep*/"; /*remove*/\n#define X /*multi\nline*/ 1\n'
        norm=normalize_source(text)
        self.assertIn('"http://a/*keep*/"',norm)
        self.assertNotIn('remove',norm)
        self.assertIn('#define X 1',norm)
        self.assertIn('return 2',normalize_source('int f(){return 2;}'))

    @unittest.skipUnless(shutil.which('clang') and shutil.which('clang-format'), 'Clang tools unavailable')
    def test_unicode_splices_and_headers_without_preprocessing(self):
        text='// 注释\n#include "missing_header.h"\nint f(){/\\\n*comment*/return 1;}\n'
        norm=normalize_source(text)
        self.assertNotIn('comment',norm)
        self.assertNotIn('注释',norm)
        self.assertIn('#include "missing_header.h"',norm)
        self.assertIn('return 1;',norm)
