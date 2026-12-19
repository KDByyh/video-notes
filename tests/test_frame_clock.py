import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_files import S
sys.path.insert(0, str(S))
import refetch
import result_candidates


class VideoClock(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.src = self.root/'sample.mkv'

    def clip(self, offset, rate):
        subprocess.run(['ffmpeg','-v','error','-itsoffset','-0.007','-f','lavfi','-i','sine=d=4',
                        '-itsoffset',str(offset),'-f','lavfi','-i',f'testsrc2=size=128x96:rate={rate}:d=2',
                        '-c:v','ffv1','-c:a','pcm_s16le','-avoid_negative_ts','disabled',self.src],check=True)
        probe = json.loads(subprocess.check_output([
            'ffprobe','-v','error','-select_streams','v:0','-show_entries',
            'stream=time_base:format=start_time:frame=best_effort_timestamp','-of','json',self.src]))
        self.assertEqual(probe['streams'][0]['time_base'],'1/1000')
        self.assertEqual(float(probe['format']['start_time']),-.007)
        pts = [f['best_effort_timestamp'] for f in probe['frames']]
        self.assertEqual(pts[0] > 0, bool(offset))
        self.times = [p-pts[0] for p in pts]
        # Decode from the beginning, without any seek, as an independent pixel oracle.
        subprocess.run(['ffmpeg','-v','error','-i',self.src,'-map','0:v:0','-vsync','0',
                        '-q:v','2',self.root/'ref-%d.jpg'],check=True)

    def audit(self, requests):
        for ms in requests:
            with self.subTest(ms=ms):
                i = next(i for i,t in enumerate(self.times) if t >= ms)
                dst = self.root/f'{ms}.jpg'
                actual = refetch.frame(self.src,ms/1000,dst)
                self.assertEqual(dst.read_bytes(),(self.root/f'ref-{i+1}.jpg').read_bytes())
                self.assertEqual(actual,self.times[i]/1000)
                self.assertEqual(int(actual),self.times[i]//1000)

    def test_round_trip_fractional_tick(self):
        src = self.root/'video.mp4'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',
                        'testsrc2=size=128x96:rate=30000/1001:d=2','-c:v','mpeg4',
                        '-video_track_timescale','30000',src],check=True)
        first = self.root/'first.jpg'
        actual = refetch.frame(src,1.002,first)
        self.assertEqual(actual,round(31*1001/30000,9))
        again = self.root/'again.jpg'
        self.assertEqual(refetch.frame(src,actual,again),actual)
        self.assertEqual(first.read_bytes(),again.read_bytes())

    def test_negative_start(self):
        self.clip(0,'30000/1001')
        self.audit([0,999,1000,1001,1002,self.times[-1]])
        a,b = [result_candidates.sample(self.src,t,self.root/f'candidate-{t}.jpg',.001)[0]
               for t in (.999,1)]
        self.assertEqual((a,b),(1.001,1.001))
        self.assertEqual(result_candidates.sample(self.src,1.999,self.root/'end.jpg',.001),(None,None))

    def test_delayed_video(self):
        self.clip(2,'30000/1001')
        self.audit([0,999,1000,1001,1002])

    def test_second_boundary(self):
        self.clip(0,'301/10')
        self.audit([996,997,998,1000])
