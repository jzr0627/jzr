"""Check invariants that matter for reuse rather than mirroring text formatting."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from compile_style import compile_bundle,load_json,fingerprint

class StyleReuseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base=ROOT/'06-通用视觉风格克隆系统'
        cls.profile=load_json(base/'风格库/STYLE-0001/风格档案.json')
        cls.subjects=[load_json(p) for p in (base/'主题配置').glob('*.json')]

    def test_topic_changes_preserve_fixed_style_and_bilingual_tokens(self):
        before=copy.deepcopy(self.profile)
        hashes=set()
        for s in self.subjects:
            bundle=compile_bundle(self.profile,s)
            zh=json.loads(bundle['01-中文JSON.json']);en=json.loads(bundle['02-English-JSON.json'])
            hashes.add(zh['metadata']['style_fingerprint'])
            self.assertEqual(zh['fixed_style']['tokens'],en['fixed_style']['tokens'])
            self.assertEqual(zh['metadata']['style_fingerprint'],fingerprint(self.profile['fixed_style']))
            self.assertEqual(len(zh['fixed_style']['dimensions']),13)
        self.assertEqual(len(hashes),1)
        self.assertEqual(before,self.profile)

    def test_recompilation_is_deterministic(self):
        self.assertEqual(compile_bundle(self.profile,self.subjects[0]),compile_bundle(self.profile,self.subjects[0]))

    def test_subject_cannot_override_style(self):
        s=copy.deepcopy(self.subjects[0]);s['fixed_style']={'palette':'red'}
        with self.assertRaises(ValueError):compile_bundle(self.profile,s)

    def test_invalid_palette_and_missing_dimension_are_rejected(self):
        p=copy.deepcopy(self.profile);p['fixed_style']['tokens']['palette'][0]['ratio']=1
        with self.assertRaises(ValueError):compile_bundle(p,self.subjects[0])
        p=copy.deepcopy(self.profile);del p['fixed_style']['dimensions']['edge_control']
        with self.assertRaises(ValueError):compile_bundle(p,self.subjects[0])

    def test_missing_adaptation_and_invalid_aspect_are_rejected(self):
        s=copy.deepcopy(self.subjects[0]);del s['adaptation']['en']['focus_mapping']
        with self.assertRaises(ValueError):compile_bundle(self.profile,s)
        s=copy.deepcopy(self.subjects[0]);s['aspect_ratio']='0:3'
        with self.assertRaises(ValueError):compile_bundle(self.profile,s)

if __name__=='__main__':unittest.main()
