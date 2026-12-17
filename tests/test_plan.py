import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from PIL import Image
from test_files import S


class Plans(unittest.TestCase):
    def test_ranges(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/'images').mkdir()
            for n in range(21):
                Image.new('RGB',(1920,16)).save(root/f'images/{n}.jpg')
            note = root/'index.md'
            def check(count, expected):
                note.write_text('# x\n## a\n## b\n## c\n'+
                                ''.join(f'![](images/{n}.jpg)' for n in range(count)))
                r = subprocess.run([sys.executable,S/'check-notes.py',note],
                                   text=True,capture_output=True)
                self.assertEqual(r.returncode,expected,r.stdout+r.stderr)
            for depth,n in [('quick',5),('standard',14),('deep',20),('quick',0)]:
                args = ['interview','--zero'] if not n else ['math-code']
                plan = subprocess.check_output([sys.executable,S/'plan.py',depth,*args])
                (root/'plan.json').write_bytes(plan)
                data = json.loads(plan)
                self.assertEqual(data['reads']['total'],9)
                if n:
                    self.assertEqual(data['extract']['mode'],'stable')
                    check(0,1)
                check(n,0)
                check(data['images']['max']+1,1)
