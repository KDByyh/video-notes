import json
import subprocess
from pathlib import Path
from urllib.parse import quote
import unittest

from PIL import Image
import test_files


class ImagePaths(unittest.TestCase):
    cmd = test_files.Files.cmd
    tearDown = test_files.Files.tearDown
    snapshot = test_files.Files.snapshot

    def setUp(self):
        test_files.Files.setUp(self)
        self.cmd('task.py','init','work')
        self.stage = Path(self.cmd('task.py','stage','work','out'))
        self.note = self.stage/'index.md'
        self.images = self.stage/'images'
        self.images.mkdir()
        self.heading = '# title\n## a\n## b\n## c\n'
        self.ref = 'images/01-00-00-01-中文 (A (1)).jpg'

    def check(self, code=0, **kwargs):
        args = ['check-notes.py', self.note, '--min-img','1','--json']
        if 'work' in kwargs:
            args.extend(['--work', kwargs['work']])
        return json.loads(self.cmd(*args,code=code))

    def test_legacy_and_code(self):
        Image.new('RGB',(1280,720)).save(self.stage/self.ref)
        for name in [self.ref, "./"+self.ref, '<'+self.ref+'>', quote(self.ref), self.ref.replace(' ', '%20')]:
            with self.subTest(name=name):
                self.note.write_text(self.heading + '~~~\n![](images/absent.jpg)\n~~~\n'
                                     '```\n![](/unsafe.jpg)\n```\n`![](images/inline.jpg)`\n'
                                     f'![图]({name})\n*00:01 步骤（720P）*')
                report = self.check()
                self.assertEqual(report['numbers']['图片引用'],1)
                self.assertEqual(report['quality']['images'][0]['path'],self.ref)
                self.assertEqual(self.cmd('refetch.sh','work',self.stage,self.note,'--dry-run'),'')

    def test_work(self):
        Image.new('RGB',(1280,720)).save(self.images/'ok.jpg')
        self.note.write_text(self.heading + '![](images/ok.jpg)')
        self.assertTrue(self.check(work='old/../work')['ok'])
        (self.root/'link').symlink_to(self.root/'old')
        self.assertIn('路径',str(self.check(1,work='link/../work')['fails']))
        self.assertIn('目录',str(self.check(1,work='absent')['fails']))

    def test_invalid(self):
        for ref in ['/tmp/x.jpg','C:/images/a.jpg','images/%2e%2e%2Fx.jpg',
                    'images/%252e%252e%252fx.jpg','images/a%5Cb.jpg','images/%00.jpg',
                    'images/../x.jpg','images/01-00-00-00-x%2Fy.jpg']:
            with self.subTest(ref=ref):
                self.note.write_text(self.heading + f'![]({ref})')
                self.assertIn('路径',str(self.check(1)['fails']))
                self.cmd('refetch.sh','work',self.stage,self.note,'--dry-run',code=4)
        (self.images/'x.jpg').symlink_to(self.root/'dest/images/a.jpg')
        self.note.write_text(self.heading+'![](images/x.jpg)')
        self.assertIn('路径',str(self.check(1)['fails']))
        self.cmd('refetch.sh','work',self.stage,self.note,'--dry-run',code=4)

    def test_pick_collision_and_move(self):
        w = self.root/'work'
        (w/'frames').mkdir()
        Image.new('RGB',(1280,720)).save(w/'frames/f_00001.jpg')
        (w/'frames_index.txt').write_text('f_00001.jpg 00:01 1.25\n')
        (w/'source.json').write_text('{"url":"test","width":1280,"height":720,"requested_height":720}')
        (w/'plan.json').write_text(self.cmd('plan.py','quick','interview','--reason','只需两图'))
        for _ in range(2):
            self.cmd('pick-images.py','old/../work',self.stage,'f_00001=中文 (A)#%')
        refs = list(json.loads((self.stage/'images.json').read_text()))
        self.assertEqual(len(refs),2)
        for ref in refs:
            self.assertNotRegex(ref,r'[ ()#%]')
        self.note.write_text(self.heading+''.join(f'![]({ref})\n*00:01 列（720P）*\n' for ref in refs))
        self.cmd('assemble-notes.sh','old/../work',self.stage)
        moved = self.root/'新 目录'
        (self.root/'out').rename(moved)
        self.note = moved/'index.md'
        self.assertTrue(self.check()['ok'])

    def test_recover_encoded_missing_image(self):
        self.ref = self.ref.replace('中文', '中文 %d')
        src = self.root/'素材.mkv'
        subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=size=320x180:rate=4:d=2',
                        '-c:v','ffv1',src],check=True)
        w = self.root/'work'
        (w/'source.json').write_text(self.cmd('material.py',src))
        (self.stage/'images.json').write_text(json.dumps({self.ref:dict(seconds=1.25)}))
        self.note.write_text(self.heading + f'![]({quote(self.ref)})\n*00:01 步骤（180P）*\n'
                             f'![](<{self.ref}>)\n*00:01 步骤（180P）*\n'
                             '`![](images/01-00-00-00-ignore.jpg)`')
        args = ['refetch.sh','old/../work',self.stage,self.note,'--input',src,'--preview']
        self.assertEqual(self.cmd(*args,'--dry-run'),self.ref+' 1.25')
        self.assertIn('补图 1 张',self.cmd(*args))
        self.assertEqual(self.cmd(*args),'')
        self.assertEqual(list(self.images.iterdir()),[self.stage/self.ref])
        record = json.loads((self.stage/'images.json').read_text())[self.ref]
        self.assertEqual((record['seconds'],record['review']),(1.25,'pending'))
        report = self.check(work=w)
        self.assertEqual(report['numbers']['图片去重'],1)
        self.assertFalse(report['quality']['original_complete'])
