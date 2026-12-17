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
