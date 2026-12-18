import hashlib
import json
import subprocess
import sys
import unittest
from unittest.mock import patch

from test_files import Files as _Files, S

sys.path.insert(0,str(S))
import hd_retest
import material


class Retest(unittest.TestCase):
    setUp = _Files.setUp
    tearDown = _Files.tearDown
    snapshot = _Files.snapshot
    cmd = _Files.cmd

    def test_local_decode_and_consent(self):
        for size,level in [('1920x1080',1080),('1280x720',720)]:
            src = self.root/f'private-{level}.mkv'
            # Three frames, with the same duration and target tick as the tutorial.
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i',f'color=size={size}:r=25',
                            '-vf',r'setpts=if(eq(N\,0)\,0\,if(eq(N\,1)\,69100\,89368))',
                            '-frames:v','3','-fps_mode','vfr','-c:v','ffv1',src],check=True)
            digest = hashlib.sha256(src.read_bytes()).hexdigest()
            if level == 720:
                self.cmd('hd_retest.py','--local',src,'pending',code=3)
                self.assertFalse((self.root/'pending/46-04.jpg').exists())
            out = self.root/str(level)
            result = json.loads(self.cmd('hd_retest.py','--local',src,'--level',str(level),out))
            self.assertEqual(result['decoded'],dict(width=int(size.split('x')[0]),height=level,seconds=2764))
            self.assertEqual(result['status'],'decoded_pending_visual_review')
            self.assertEqual(result['source']['url'],'local:'+digest)
            self.assertNotIn('private-',(out/'report.json').read_text())
            self.assertEqual(hashlib.sha256(src.read_bytes()).hexdigest(),digest)
            self.cmd('hd_retest.py','--local',src,out,code=2)

    def test_no_download(self):
        meta = dict(formats=[{'height':480},{'height':1080,'has_drm':True}],
                    subtitles={'danmaku':[1]},automatic_captions={'zh-Hans':[1]})
        with patch.object(hd_retest,'version',return_value='test'), \
                patch.object(material.downloader,'checked',return_value=((), 'test')), \
                patch.object(material,'remote',return_value=json.dumps(meta)) as remote:
            report = hd_retest.run(hd_retest.SAMPLE,self.root/'low',1080)
            remote.assert_called_once()
            self.assertIn('--simulate',remote.call_args.args)
            self.assertIn('--write-subs',remote.call_args.args)
            self.assertEqual(report['status'],'level_unavailable')
            self.assertEqual(report['source']['subtitle_languages'],['zh-Hans'])
            self.assertEqual(report['source']['subtitle_source'],'automatic')
            self.assertTrue(report['source']['danmaku'])
            self.assertIsNone(report['decoded'])

    def test_stop(self):
        meta = dict(url=hd_retest.SAMPLE,part=1,levels=[1080],kind='anonymous')
        with patch.object(hd_retest,'version',return_value='test'), \
                patch.object(material,'probe',return_value=meta), \
                patch.object(material,'acquire_probed') as get:
            get.return_value = (None,dict(width=1920,height=1080,start=0,duration=3400,embedded=False))
            self.assertEqual(hd_retest.run(hd_retest.SAMPLE,self.root/'cut',1080)['status'],'timeline_review')
            get.side_effect = KeyboardInterrupt
            self.assertEqual(hd_retest.run(hd_retest.SAMPLE,self.root/'cancel',1080)['status'],'cancelled')
            self.assertEqual(get.call_count,2)


del _Files
