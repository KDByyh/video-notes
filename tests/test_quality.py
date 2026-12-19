import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from PIL import Image
from test_files import S


class Quality(unittest.TestCase):
    def test_source_vs_output(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'images').mkdir()
            Image.new('RGB', (1920,1080)).save(root/'images/a.jpg')
            note = root/'index.md'
            def check(height, label, code):
                if height:
                    (root/'source.json').write_text(json.dumps(dict(width=height*16//9,height=height)))
                note.write_text(f'# x\n## a\n## b\n## c\n![](images/a.jpg)\n*00:01 列（{label}P）*')
                r = subprocess.run([sys.executable,S/'check-notes.py',note,'--min-img','1','--json'],
                                   capture_output=True,text=True)
                self.assertEqual(r.returncode,code,r.stdout+r.stderr)
                return json.loads(r.stdout)['quality']
            check(480,1080,1)
            low = check(480,480,0)
            self.assertTrue(low['images'][0]['upscaled'])
            self.assertFalse(low['target_met'])
            hd = check(1080,1080,0)
            self.assertTrue(hd['target_met'])
            self.assertFalse(hd['verified'])
            (root/'source.json').unlink()
            self.assertIsNone(check(None,1080,0)['target_met'])


def illustrated(note, work):
    (work/'source.json').write_text(json.dumps(dict(url='test', width=1920, height=1080,
                                                   requested_height=1080)))
    (note.parent/'images').mkdir(exist_ok=True)
    records = {}
    body = '# title\n## a\n## b\n## c\n'
    for i in (1, 2):
        ref = f'images/{i}.jpg'
        path = note.parent/ref
        Image.new('RGB', (1280, 720), (i*50, 0, 0)).save(path)
        records[ref] = dict(native=[1920,1080], output=[1280,720], seconds=i+0.25,
                            crop=[0,0,960,540] if i == 1 else None, upscaled=i == 1,
                            sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                            review='verified', step='选列', evidence='列名')
        body += f'![]({ref})\n*00:0{i} 选列（1080P）*\n'
    note.write_text(body)
    return records


class ImageRecords(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.note = self.root/'index.md'
        self.records = illustrated(self.note, self.root)
        self.path = self.root/'images.json'

    def check(self, code=1):
        r = subprocess.run([sys.executable, S/'check-notes.py', self.note, '--min-img', '2', '--json'],
                           capture_output=True, text=True)
        self.assertNotIn('Traceback', r.stderr)
        self.assertEqual(r.returncode, code, r.stderr+r.stdout)
        data = json.loads(r.stdout)
        self.assertEqual(data['ok'], code == 0)
        if code:
            self.assertFalse(data['quality']['original_complete'])
            self.assertIn('images.json', str(data['fails']))
        return data

    def test_missing_all(self):
        result = self.check()
        for ref in self.records:
            self.assertIn(ref, str(result['fails']))
        self.path.write_text('{}')
        self.check()

    def test_missing_first(self):
        del self.records['images/1.jpg']
        self.path.write_text(json.dumps(self.records))
        result = self.check()
        self.assertIn('images/1.jpg', str(result['fails']))
        first, second = result['quality']['images']
        self.assertIsNone(first['upscaled'])
        self.assertTrue(second['verified'])
        self.assertFalse(second['upscaled'])

    def test_missing_second(self):
        del self.records['images/2.jpg']
        self.path.write_text(json.dumps(self.records))
        result = self.check()
        self.assertIn('images/2.jpg', str(result['fails']))
        first, second = result['quality']['images']
        self.assertTrue(first['verified'] and first['upscaled'])
        self.assertIsNone(second['upscaled'])
        self.assertIsNone(second['native'])
        self.assertFalse(second['verified'])

    def test_bad_file(self):
        for raw in ('{', '[]', 'null'):
            with self.subTest(raw=raw):
                self.path.write_text(raw)
                self.assertIn('images/1.jpg', str(self.check()['fails']))

    def test_bad_record(self):
        ref = 'images/1.jpg'
        for change in (dict(crop=[]), dict(crop=[0,0,1921,1]), dict(crop=[False,0,960,540]),
                       dict(native=[1920,'1080']), dict(output=None), dict(seconds=True),
                       dict(seconds=1e309), dict(upscaled=1), dict(step=[]), dict(evidence=2),
                       dict(review={}), dict(sha256=None)):
            with self.subTest(change=change):
                self.path.write_text(json.dumps({**self.records, ref:self.records[ref] | change}))
                result = self.check()
                self.assertIn(ref, str(result['fails']))
                first, second = result['quality']['images']
                self.assertFalse(first['verified'])
                self.assertTrue(second['verified'])

    def test_verified_and_preview(self):
        self.path.write_text(json.dumps(self.records))
        self.assertTrue(self.check(0)['quality']['original_complete'])
        source = self.root/'source.json'
        source.write_text(json.dumps(json.loads(source.read_text()) | dict(choice='preview')))
        self.assertFalse(self.check(0)['quality']['original_complete'])
