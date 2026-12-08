#!/usr/bin/env python3
"""Fast policy unit tests plus optional checks against a completed fixture cache."""
import argparse, collections, json, sqlite3, unittest
import binary32 as binary
import filter_normalize_patchdec_v3_2_3 as norm

class Policy(unittest.TestCase):
    def test_shared_names_are_order_independent(self):
        a={'target':'target','refs':{'foo':['func'],'bar':['func']},'symbols':{'foo':{'defined':False},'bar':{'defined':False}}}
        b={'target':'target','refs':{'baz':['global'],'bar':['func']},'symbols':{'baz':{'defined':True},'bar':{'defined':False}}}
        self.assertEqual(binary.shared_pair([a,b],True),binary.shared_pair([b,a],True))
        self.assertEqual(binary.shared_pair([a,b],True)[0],{'target':'func0','bar':'func1','baz':'global0','foo':'func2'})
    def test_conflicting_and_cross_split_inputs(self):
        db=sqlite3.connect(':memory:')
        db.executescript('CREATE TABLE result(sample_id,split,payload); CREATE TABLE input_signature(sample_id PRIMARY KEY,input_hash,label_hash,split); CREATE TABLE input_conflict(sample_id PRIMARY KEY,reason);')
        for sid,split,suffix in [('a','train','1'),('b','train','2'),('c','test','1')]:
            row={'ok':True,'assembly_normalized_before':'mov a,b','assembly_normalized_after':'mov a,c','source_canonical_before':'int f(){return 0;}','source_canonical_after':'int f(){return '+suffix+';}'}
            db.execute('INSERT INTO result VALUES(?,?,?)',(sid,split,json.dumps(row)))
        norm.detect_conflicts(db)
        hits=list(db.execute('SELECT * FROM input_conflict'))
        self.assertEqual(len(hits),3)
        self.assertTrue(all('identical_input_conflicting_labels' in x[1] and 'identical_input_cross_split' in x[1] for x in hits))
        db.close()
    def test_patch_roundtrip(self):
        self.assertEqual(norm.diff('a\n','b\n'),'-a\n+b\n')

if __name__=='__main__':unittest.main()
