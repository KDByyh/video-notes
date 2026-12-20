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

    @unittest.skipUnless(sys.platform.startswith('linux'), 'Linux CUDA loader')
    def test_device_log(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root/'faster_whisper.py').write_text("""
import os
from types import SimpleNamespace as Data
class WhisperModel:
    def __init__(self, *args, **kwargs):
        if kwargs['device']=='cuda' and os.getenv('SIMULATE_NO_GPU'):
            raise RuntimeError('missing driver')
    def transcribe(self, *args, **kwargs):
        return [Data(start=0,end=1,text='hello')], Data(duration=1)
""")
            audio = root/'audio'
            audio.touch()
            for device, missing in [('cuda', ''), ('cpu', '1')]:
                out = root/device
                r = subprocess.run([sys.executable, S/'transcribe.py', audio, '--out', out,
                                    '--device', 'auto', '--model', 'tiny', '--diagnostics'],
                                   env=dict(os.environ, PYTHONPATH=d, SIMULATE_NO_GPU=missing),
                                   text=True, capture_output=True)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertNotIn('走 CPU', r.stderr.split('尝试')[0])
                self.assertNotIn('目录已挂载', r.stderr)
                self.assertIn('dev='+device, r.stderr)
                diag = json.loads((out/'transcript.diagnostics.json').read_text())
                self.assertEqual(diag['device'], device)
                self.assertEqual(len(diag['fallback']), 2 if missing else 0)
