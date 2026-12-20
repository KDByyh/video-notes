import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
from test_files import Files as _Files, S

sys.path.insert(0,str(S))
import material
import metadata


class Material(unittest.TestCase):
    setUp = _Files.setUp
    tearDown = _Files.tearDown
    snapshot = _Files.snapshot
    cmd = _Files.cmd

    def test_local_revision(self):
        path = self.root/'本地 视频.mkv'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=size=852x480:r=2:d=4',path],check=True)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        self.cmd('fetch-hd.sh',path.name,'pending',code=3)
        self.assertEqual(json.loads((self.root/'pending/decision.json').read_text())['state'],'pending')
        (self.root/'p.json').write_text(self.cmd('plan.py','quick','tutorial','--choice','preview','--reason','单图测试'))
        self.env['PLAN']='p.json'
        self.cmd('fetch-hd.sh',path.name,'w')
        stage = Path(self.cmd('task.py','stage','w','article'))
        self.cmd('pick-images.py','w',stage,'f_00001=演示')
        name = next((stage/'images').iterdir()).name
        body = f'# 手改\n## 一\n## 二\n## 三\n![](images/{name})\n*00:00 列（480P）*'
        (stage/'index.md').write_text(body)
        self.cmd('assemble-notes.sh','w',stage)
        old = self.root/'article'
        self.assertNotIn(path.name,(old/'source.json').read_text())
        self.cmd('task.py','init','revision')
        rev = Path(self.cmd('task.py','stage','revision','v2'))
        self.cmd('refetch.sh','revision',rev,old/'index.md','--revision','--input',path,'--preview')
        original = (old/'index.md').read_bytes()
        fields, actual = metadata.split(original.decode())
        self.assertEqual(actual, body)
        self.assertEqual(fields['source_id'], 'local:'+digest)
        self.assertEqual((rev/'index.md').read_bytes(), original)
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),digest)
        self.cmd('assemble-notes.sh','revision',rev)
        updated, actual = metadata.split((self.root/'v2/index.md').read_text())
        self.assertEqual(actual, body)
        self.assertEqual(updated['revision_of'], fields['note_id'])
        self.assertNotEqual(updated['note_id'], fields['note_id'])
        self.assertEqual((old/'index.md').read_bytes(), original)
        self.cmd('reading_trial.py',old/'index.md','v2/index.md')

    def test_frame_trial(self):
        path = self.root/'trial.mkv'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=size=640x360:r=5:d=5',path],check=True)
        self.cmd('frame_trial.py',path,'trial','--preview-level','360','--seconds','0','1','2','3','--extra','4')
        data = json.loads((self.root/'trial/source.json').read_text())
        self.assertEqual(list(data['actual'].values()),[0,1,2,3,4])
        from PIL import Image
        for name,width in [('native.png',1280),('display.png',1520),('00-04.jpg',640)]:
            with Image.open(self.root/'trial'/name) as im:
                self.assertEqual(im.width,width)

    def test_match(self):
        original = dict(url='test',part=1,duration=10,start=0)
        for field in ('part','duration','start'):
            with self.assertRaises(material.Decision):
                material.match(original,dict(original,**{field:2}))

    def test_subtitle(self):
        path = self.root/'only.srt'
        path.write_text('1\n00:00:00,000 --> 00:00:01,000\n字幕\n')
        (self.root/'p.json').write_text(self.cmd('plan.py','standard','tutorial','--choice','text'))
        self.env['PLAN']='p.json'
        self.cmd('fetch-hd.sh',path,'text')
        source = json.loads((self.root/'text/source.json').read_text())
        self.assertEqual(source['subtitle_source'],'local')
        self.assertFalse((self.root/'text/frames').exists())



    def test_audio_cover(self):
        from PIL import Image
        cover = self.root/'cover.jpg'
        Image.new('RGB',(1200,1200)).save(cover)
        for name, extra in [('plain', []), ('cover', ['-i', cover, '-c:v','copy',
                                                       '-disposition:v','attached_pic'])]:
            path = self.root/(name+'.mp3')
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=d=2',*extra,path],check=True)
            data = json.loads(self.cmd('material.py',path))
            self.assertEqual((data['kind'],data['levels']), ('audio',[]))
            self.assertNotIn('height', data)
            self.assertAlmostEqual(data['duration'],2,delta=.1)
            self.cmd('fetch-hd.sh',path,name,code=3)

del _Files
