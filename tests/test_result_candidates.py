import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

S = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0, str(S))
import result_candidates as rc


class Results(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.video = self.root/'sample.mkv'
        self.req = self.root/'requests'
        self.out = self.root/'out'
        self.op = dict(id='../x', seconds=0, question='表格更新了吗？')

    def clip(self, mode, commit=1.8):
        frames = bytearray()
        for i in range(80):
            t = i * 1.001 / 10
            img = Image.new('RGB', (320, 180), 'white')
            draw = ImageDraw.Draw(img)
            if mode == 'cursor' and i % 20 >= 9:
                draw.rectangle((40, 40, 41, 55), 'black')
            if mode == 'typing' or (mode == 'submit' and t < commit):
                draw.rectangle((40, 40, 40+i*3, 60), 'black')
            if mode == 'submit' and t >= commit:
                draw.rectangle((40, 40, 115, 65), 'navy')
            if (mode == 'submit' and t >= 5) or (mode == 'switch' and t >= 1):
                draw.rectangle((0, 0, 319, 179), 'gray')
            if mode == 'cover' and t >= 1:
                draw.rectangle((30, 30, 129, 79), 'black')
            frames.extend(img.tobytes())
        subprocess.run(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','rgb24',
                        '-s','320x180','-r','10000/1001','-i','-','-output_ts_offset','3',
                        '-c:v','ffv1',self.video], input=frames, check=True)

    def call(self, *rows, code=0, **kwargs):
        self.req.write_text(''.join(json.dumps(row)+'\n' for row in rows))
        p = subprocess.run([sys.executable,'-B',S/'result_candidates.py',self.video,
                            self.req,self.out,'--offsets','6','1','2','4'],
                           capture_output=True,text=True,**kwargs)
        self.assertEqual(p.returncode,code,p.stderr)
        if code:
            return p.stderr
        return [json.loads(line) for line in (self.out/'manifest.jsonl').read_text().splitlines()]

    def test_submit(self):
        for commit, expected in [(1.8, 2), (3.8, 4)]:
            self.video = self.root/f'{commit}.mkv'
            self.out = self.root/f'out{commit}'
            self.clip('submit',commit)
            before = hashlib.sha256(self.video.read_bytes()).hexdigest()
            a,b = self.call(self.op,dict(self.op,id='other'))
            self.assertEqual(a['status'],'suggested')
            self.assertAlmostEqual(a['seconds'],expected*1.001,places=3)
            self.assertEqual(a['attempts'],b['attempts'])
            self.assertEqual(a['reason'],b['reason'])
            self.assertEqual(before,hashlib.sha256(self.video.read_bytes()).hexdigest())
            self.assertEqual((self.out/a['original']['path']).read_bytes(),
                             (self.out/b['original']['path']).read_bytes())
            self.assertTrue((self.out/a['path']).is_file())
            self.assertFalse((self.out/'readlog.txt').exists())
            self.assertNotIn(str(self.root), (self.out/'run.json').read_text())

    def test_abstain(self):
        for mode,reason in [('still','unchanged'),('typing','editing'),('cursor','unchanged'),
                            ('switch','switch'),('cover','occlusion')]:
            with self.subTest(mode=mode):
                self.video = self.root/f'{mode}.mkv'
                self.out = self.root/mode
                self.clip(mode)
                row, = self.call(dict(self.op,roi=[30,30,100,50]))
                self.assertEqual(row['status'],'no_candidate')
                self.assertEqual(row['reason'],reason)
                self.assertIsNone(row['path'])
                self.assertIsNone(row['seconds'])

    def test_boundary(self):
        self.clip('submit')
        for row in self.call(dict(self.op,end=1.501),
                             dict(self.op,id='tail',seconds=7),
                             dict(self.op,id='gap',seconds=7.999),
                             dict(self.op,id='short',seconds=.01,end=.02)):
            self.assertEqual(row['reason'],'boundary')
            self.assertIsNone(row['path'])

    def test_errors(self):
        self.clip('still')
        self.call(self.op,code=2,env={'PATH':str(self.root)})
        for change in [dict(seconds=-1),dict(end=0),dict(seconds=float('nan')),
                       dict(roi=[0,0,321,1]),dict(roi=[0,0,0,2]),dict(question=' ')]:
            self.call(self.op|change,code=4)
        self.call(self.op,self.op,code=4)
        self.assertFalse(self.out.exists())
        self.out.symlink_to(self.root)
        self.call(self.op,code=4)
        self.out.unlink()
        self.out.mkdir()
        self.call(self.op,code=4)
        self.assertFalse(list(self.out.iterdir()))
        self.out = self.root/'new'
        self.video.write_bytes(b'broken')
        self.call(self.op,code=4)
        self.assertFalse(self.out.exists())

    def test_budget(self):
        log = self.root/'log'
        note = self.root/'note.md'
        note.write_text('# 示例')
        for lines,kind in [(['frame 1']*6,'frame'),(['crop 2']*4,'crop'),
                           (['sheet 3']*3+['frame 4']*5+['crop 5'],'frame')]:
            self.assertFalse(rc.can_show(lines,kind))
            self.assertTrue(rc.can_show(lines[:-1],kind))
            log.write_text('\n'.join(lines+[kind+' again']))
            p = subprocess.run([sys.executable,S/'check-notes.py',note,'--budget-log',log],
                               capture_output=True,text=True)
            self.assertEqual(p.returncode,1)
            self.assertIn('> 预算',p.stdout)

    def test_same_tick(self):
        self.clip('submit')
        self.req.write_text(json.dumps(self.op))
        subprocess.run([sys.executable,'-B',S/'result_candidates.py',self.video,
                        self.req,self.out,'--offsets','1.01','1.0102','2'],check=True)
        a,b,c = json.loads((self.out/'manifest.jsonl').read_text())['attempts']
        self.assertEqual(a['actual'],b['actual'])
        self.assertEqual(b['reason'],'duplicate')
        self.assertEqual(c['reason'],'selected')

    def test_partial_failure(self):
        self.clip('submit')
        error = self.call(self.op,dict(self.op,id='bad',roi=[300,100,21,10]),code=4)
        self.assertIn('bad',error)
        self.assertFalse(self.out.exists())
        link = self.root/'source'
        link.symlink_to(self.video)
        self.video = link
        self.call(self.op,code=4)
