import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'skills/statistical-qc/scripts/inspect_csv.py'
EXAMPLE = ROOT / 'examples/crates.csv'
HEADER = 'crate_id,pack,damage_pct\n'


class TestQC(unittest.TestCase):
    def invoke(self, path, *options, code=0):
        result = subprocess.run([sys.executable, '-B', str(SCRIPT), str(path), *options],
                                capture_output=True, encoding='utf-8')
        self.assertEqual(result.returncode, code, result.stderr)
        return result

    def sample(self, text, *options, code=0):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / '관찰 표.csv'
            path.write_bytes(text.encode('utf-8-sig'))
            before = path.read_bytes()
            result = self.invoke(path, '--json', *options, code=code)
            self.assertEqual(path.read_bytes(), before)
            if code == 2:
                self.assertIn('입력 오류', result.stderr)
                self.assertFalse(result.stdout)
                return
            return json.loads(result.stdout)

    def test_example(self):
        data = json.loads(self.invoke(EXAMPLE, '--json').stdout)
        self.assertEqual((data['total'], data['used'], data['held']), (12, 8, 4))
        self.assertEqual([r['record'] for r in data['issues']], [5, 9, 12, 13])
        groups = data['groups']
        self.assertEqual(groups['기본']['sd'], 2)
        self.assertEqual(groups['완충']['mean'] - groups['기본']['mean'], -4)
        self.assertEqual(groups['칸막이']['median'], 6)

    def test_text_strict(self):
        self.assertIn('보류 4', self.invoke(EXAMPLE, '--strict', code=1).stdout)

    def test_boundaries_reordering_and_bom(self):
        d = self.sample('pack,damage_pct,crate_id\n"가,나",0,A\n"가,나",100,B\n', '--strict')
        self.assertEqual(d['groups']['가,나']['mean'], 50)

    def test_cross_group_duplicate(self):
        d = self.sample(HEADER + ' X ,가,14\nX,나,10\nY,나,7\n')
        self.assertEqual(d['held'], 2)
        self.assertIsNone(d['groups']['가']['mean'])
        self.assertIsNone(d['groups']['나']['sd'])

    def test_multiple_faults_count_once(self):
        d = self.sample(HEADER + ', ,NA\n')
        self.assertEqual(d['unassigned'], 1)
        self.assertEqual(d['held'], 1)
        self.assertEqual(len(d['issues'][0]['reasons']), 3)

    def test_invalid_percentages(self):
        for raw in ('-1', '101', 'NaN', 'inf', '1e900', '오류', '', 'n/a'):
            with self.subTest(raw=raw):
                d = self.sample(HEADER + 'A,가,' + raw + '\n')
                self.assertEqual(d['used'], 0)
                self.assertIsNone(d['groups']['가']['median'])

    def test_invalid_shape(self):
        for text in ('', HEADER, 'crate_id,pack,pack\nA,B,C\n', HEADER + 'A,B\n',
                     HEADER + 'A,B,3,4\n', HEADER + 'A,B,"3'):
            with self.subTest(text=text):
                self.sample(text, code=2)

    def test_skill_metadata(self):
        skills = list((ROOT / 'skills').glob('*/SKILL.md'))
        self.assertEqual(len(skills), 3)
        for skill in skills:
            prefix, meta, body = skill.read_text(encoding='utf-8').split('---\n', 2)
            self.assertFalse(prefix)
            self.assertIn('name: ' + skill.parent.name + '\n', meta)
            self.assertRegex(meta, r'description: .+')
            self.assertIn('# ', body)
