import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from test_files import S


class SpeechReview(unittest.TestCase):
    def test_subtitles(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'checked.srt'
            path.write_text('1\n00:00:01,500 --> 00:00:02,500\n不超过\n-1.5%\n')
            out = Path(d)/'archive'
            cmd = [sys.executable,S/'speech_review.py',path,'--verified-srt','--out',out]
            subprocess.run(cmd,check=True,capture_output=True)
            self.assertIn('[1.5-2.5] 不超过 -1.5%',(out/'transcript.txt').read_text())
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)

    def test_retry(self):
        with tempfile.TemporaryDirectory() as d:
            audio = Path(d)/'test.wav'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','anullsrc',
                            '-t','5',audio],check=True)
            (Path(d)/'faster_whisper.py').write_text("""
from types import SimpleNamespace as Row
class WhisperModel:
    def __init__(self,*args,**kwargs): pass
    def transcribe(self,*args,**kwargs):
        return [Row(start=0,end=1,text='甲'),Row(start=.5,end=2,text='甲')],Row(duration=2)
""")
            import os
            env = dict(os.environ, PYTHONPATH=d)
            cmd = [sys.executable,S/'speech_review.py',audio,'--retry','2','4',
                   '--out',d,'--reason','数字冲突','--model','tiny','--device','cpu']
            subprocess.run(cmd,env=env,check=True,capture_output=True)
            data = json.loads(next(Path(d).glob('*.review.json')).read_text())
            self.assertEqual(data['candidates'],[dict(start=2,end=4,text='甲')])
            self.assertIn('存疑',data['status'])
            self.assertEqual(subprocess.run(cmd,env=env,capture_output=True).returncode,2)

    def test_srt_gaps(self):
        with tempfile.TemporaryDirectory() as d:
            src = Path(d)/'input.srt'
            out = Path(d)/'out'
            empty = '1\n00:00:00,000 --> 00:00:01,000\n\n'
            text = '2\n00:00:01,000 --> 00:00:02,000\n有效\n'
            for value in [empty, '', empty.replace('01,000','00,000')+text,
                          text+'\n'+empty, empty+text]:
                src.write_text(value)
                result = subprocess.run([sys.executable, S/'speech_review.py', src,
                                         '--verified-srt','--out',out], capture_output=True)
                if value == empty+text:
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn('[1.0-2.0] 有效', (out/'transcript.txt').read_text())
                else:
                    self.assertEqual(result.returncode, 2)
                    self.assertFalse(out.exists())
