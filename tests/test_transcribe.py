import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from test_files import S


class Transcription(unittest.TestCase):
    def test_cpu(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/'faster_whisper.py').write_text("""
from queue import SimpleQueue
from types import SimpleNamespace as Data
class WhisperModel:
    def __init__(self, *args, **kwargs):
        assert kwargs['device']=='cpu'
    def transcribe(self, *args, **kwargs):
        return [Data(start=1,end=92,text='hello'), Data(start=92,end=93,text='bad')], Data(duration=90)
""")
            audio = root/'audio'
            audio.touch()
            def run():
                return subprocess.run([sys.executable,S/'transcribe.py',audio,'--out',root,
                                       '--device','cpu','--model','tiny'],
                                      env=dict(os.environ,PYTHONPATH=d),text=True,capture_output=True)
            result = run()
            self.assertEqual(result.returncode,0,result.stderr)
            txt = root/'transcript.txt'
            self.assertIn('[1.0-90.0] hello',txt.read_text())
            self.assertNotIn('bad',txt.read_text())
            txt.write_text('手改')
            self.assertNotEqual(run().returncode,0)
            self.assertEqual(txt.read_text(),'手改')
