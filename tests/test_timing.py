"""Offline end-to-end source clock audit. The last stripe indicates final state."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from fractions import Fraction
from test_files import S


def run(*args, **kw):
    return subprocess.check_output(args, text=True, **kw)


def audit(rate='10', duration=90, offset=0, mode='interval', negative_audio=False):
    from PIL import Image
    for tool in ('ffmpeg','ffprobe','bash'):
        if not shutil.which(tool):
            raise FileNotFoundError(tool)
    with tempfile.TemporaryDirectory(prefix='时间 核对') as tmp:
        root = Path(tmp)
        src = root/'source.mkv'
        fps = Fraction(rate)
        # Twelve binary stripes encode the frame number. The final stripe changes
        # at 85 s. Lossless video plus wide cells survive the JPEG round trip.
        count = int(duration*fps)
        frames = bytearray()
        for n in range(count):
            bits = [(0 if mode=='stable' else n) >> b & 1 for b in range(12)] + [int(n/fps >= 85)]
            frames.extend(b''.join(bytes([230 if bit else 16])*16 for bit in bits)*64)
        audio = (['-itsoffset','-0.007','-f','lavfi','-i',f'sine=d={duration}']
                 if negative_audio else [])
        subprocess.run(['ffmpeg','-v','error',*audio,'-f','rawvideo','-pix_fmt','gray',
                        '-s','208x64','-r',rate,'-i','-','-c:v','ffv1',
                        '-c:a','pcm_s16le','-avoid_negative_ts','disabled',
                        '-output_ts_offset',str(offset),src],input=frames,check=True)
        pts = json.loads(run('ffprobe','-v','error','-select_streams','v:0','-show_frames','-show_entries',
                            'frame=best_effort_timestamp_time','-of','json',src))['frames']
        times = [float(frame['best_effort_timestamp_time']) for frame in pts]
        assert abs(times[0]-offset)<.001
        times = [round(t-times[0],6) for t in times]
        w = root/'work'
        env = dict(os.environ, PATH=tmp+':'+os.environ['PATH'], SOURCE=str(src),
                   MAXF='20', ALLOW_LOWRES='1', PLAN='', PYTHON=sys.executable,
                   VIDEO_NOTES_QUEUE_DIR=str(root/'queue'))
        run('bash',S/'fetch-hd.sh',src,w,'auto','208',mode,env=env,stderr=subprocess.PIPE)
        index = [line.split() for line in (w/'frames_index.txt').read_text().splitlines()
                 if line.startswith('f_')]
        raw = (w/'frame_times.txt').read_text().splitlines()
        assert len(index)==len(raw)==len(list((w/'frames').glob('*.jpg'))) > 0
        stage = Path(run(sys.executable,S/'task.py','stage',w,root/'out').strip())
        run(sys.executable,S/'pick-images.py',w,stage,
            *(name+'=测试' for name,_,_ in index),stderr=subprocess.PIPE)
        images = sorted((stage/'images').glob('*.jpg'))
        assert len(images)==len(index)
        results = []
        article = '# 测试\n## 一\n## 二\n## 三\n'
        for (name, caption, stamp), file, value in zip(index,images,raw):
            with Image.open(file) as im:
                bits = [int(im.convert('L').getpixel((16*b+8,32))>128) for b in range(13)]
            frame = sum(bit<<b for b,bit in enumerate(bits[:12]))
            t = times[frame] if mode!='stable' else 3.0
            h,m,s = map(int,file.name.split('-')[1:4])
            shown = h*3600+m*60+s
            mm,ss = map(int,caption.split(':'))
            article += f'![]({file.relative_to(stage)})\n*{caption} 测试（64P）*\n'
            results.append(dict(frame=frame, source=t, index=float(stamp),
                                error=round(abs(float(stamp)-t),6), final=bits[-1],
                                display_ok=shown==mm*60+ss==int(t),
                                raw_error=round(abs(float(value)-t),6)))
        note = stage/'index.md'
        note.write_text(article)
        report = json.loads(run(sys.executable,S/'check-notes.py',note,'--work',w,
                                '--min-img','1','--max-img','20','--min-width','208','--json'))
        assert report['ok'] and not report['warns'], report
        return results


class SourceTime(unittest.TestCase):
    def test_intervals(self):
        for rate,duration,offset in [('10',90,0),('10',6,0),('30000/1001',9,0),('10',9,7)]:
            with self.subTest(rate=rate,duration=duration,offset=offset):
                rows = audit(rate,duration,offset)
                self.assertEqual(len(rows),min(20,duration))
                for row in rows:
                    self.assertTrue(row['display_ok'],row)
                    self.assertLessEqual(max(row['error'],row['raw_error']),.00001,row)
                if duration==90:
                    self.assertTrue(rows[-1]['final'])

    def test_negative_container_start(self):
        for mode in ('interval','stable'):
            with self.subTest(mode=mode):
                rows = audit('10',8,mode=mode,negative_audio=True)
                self.assertEqual(len(rows), 1 if mode == 'stable' else 8)
                for row in rows:
                    self.assertTrue(row['display_ok'],row)
                    self.assertEqual((row['error'],row['raw_error']),(0,0))

    def test_static(self):
        rows = audit('10',8,0,'stable')
        self.assertEqual(len(rows),1)
        self.assertAlmostEqual(rows[0]['index'],3)


if __name__ == '__main__':
    try:
        report = audit()
        print(json.dumps(report,indent=2))
        sys.exit(int(len(report)!=20 or not any(r['final'] for r in report)
                     or any(r['error']>.1 or not r['display_ok'] for r in report)))
    except (FileNotFoundError,ImportError) as e:
        print('MISSING',e,file=sys.stderr)
        sys.exit(2)
