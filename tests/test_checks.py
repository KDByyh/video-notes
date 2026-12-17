import subprocess
import sys
from test_files import S
import unittest
import tempfile
from pathlib import Path


class Checks(unittest.TestCase):
    def test_missing(self):
        with tempfile.TemporaryDirectory() as d:
            note = Path(d)/'test.md'
            for lang,reason in [('js','没装 node'), ('yaml','未检查')]:
                note.write_text(f'```{lang}\nx\n```')
                r = subprocess.run([sys.executable,S/'verify-code.py',note,'--strict'],
                                   capture_output=True,text=True,env={'PATH':d})
                self.assertEqual(r.returncode,2)
                self.assertIn(reason,r.stdout)
            for name in ['dirname','mktemp','mkdir','rm','python3']:
                import shutil
                (Path(d)/name).symlink_to(shutil.which(name))
            for env,reason in [({},'ffmpeg'),({'PYTHON':'absent'},'Python 3.10')]:
                r = subprocess.run(['/bin/bash',S/'selftest.sh'],capture_output=True,
                                   text=True,env=dict(env,PATH=d))
                self.assertEqual(r.returncode,2)
                self.assertIn(reason,r.stdout+r.stderr)
                self.assertNotIn('PASS',r.stdout)

    def test_fake_image(self):
        with tempfile.TemporaryDirectory() as d:
            note = Path(d)/'test.md'
            note.write_text('# x\n## a\n## b\n## c\n![](images/a.jpg)')
            (note.parent/'images').mkdir()
            (note.parent/'images/a.jpg').write_text('bad')
            r = subprocess.run([sys.executable,S/'check-notes.py',note,'--min-img','1'],
                               capture_output=True,text=True)
            self.assertEqual(r.returncode,1)
            self.assertIn('无法解码',r.stdout)
