import json
from test_quality import illustrated
from test_files import Files as _Files
from pathlib import Path
import unittest


class Publication(unittest.TestCase):
    setUp = _Files.setUp
    tearDown = _Files.tearDown
    snapshot = _Files.snapshot
    cmd = _Files.cmd

    def prepare(self, name):
        self.cmd('task.py','init','work')
        w = self.root/'work'
        (w/'source.json').write_text('{"url":"test"}')
        (w/'plan.json').write_text(self.cmd('plan.py','quick','interview','--zero'))
        s = Path(self.cmd('task.py','stage','work','out'))
        note = s/name
        note.write_text('# title\n## a\n## b\n## c\n')
        return note

    def prepare_images(self, choice='original', kind='tutorial'):
        note = self.prepare('index.md')
        work = self.root/'work'
        (work/'plan.json').write_text(self.cmd('plan.py','quick',kind,'--choice',choice,
                                               '--reason','只需两张'))
        return note, illustrated(note, work)

    def test_missing_record_retry(self):
        note, records = self.prepare_images()
        args = ['assemble-notes.sh', 'work', note.parent]
        self.cmd('queue.py','add','test')
        metadata = note.parent/'images.json'
        for partial in ({}, {'images/1.jpg':records['images/1.jpg']}):
            metadata.write_text(json.dumps(partial))
            self.assertIn('images/2.jpg', self.cmd(*args, code=1))
            self.assertFalse((note.parent/'publication.json').exists())
            self.assertFalse((self.root/'out').exists())
            self.cmd('queue.py','done','1','--out','out',code=1)
        metadata.write_text(json.dumps(records))
        self.cmd(*args)
        self.cmd('queue.py','done','1','--out','out')

    def test_publish(self):
        note = self.prepare('index.md')
        body = note.read_text()
        args = ['assemble-notes.sh','work',note.parent]
        for invalid in ['~~~python\nif (', '$$x_{i$$', '![](images/missing.jpg)','```python\ndef (\n```']:
            note.write_text(body+invalid)
            self.cmd(*args,code=1)
            self.assertFalse((self.root/'out').exists())
        note.write_text(body)
        self.cmd(*args)
        self.assertIn('REUSED',self.cmd(*args))
        self.cmd('queue.py','add','other')
        self.cmd('queue.py','add','test')
        self.cmd('queue.py','done','1','--out','out',code=1)
        self.cmd('queue.py','done','2','--out','absent',code=1)
        self.cmd('queue.py','done','2','--out','out')
        (self.root/'out/index.md').write_text('手改')
        self.cmd(*args,code=1)
        self.assertEqual((self.root/'out/index.md').read_text(),'手改')

    def test_text_fallback_keeps_original_open(self):
        note = self.prepare('index.md')
        (self.root/'work/plan.json').write_text(self.cmd('plan.py','standard','tutorial','--choice','text'))
        self.cmd('assemble-notes.sh','work',note.parent)
        self.cmd('queue.py','add','test')
        self.cmd('queue.py','done','1','--out','out',code=1)

    def test_named_note(self):
        note = self.prepare('标题-视频总结.md')
        note.write_text(note.read_text()+'![](images/missing.jpg)')
        self.cmd('assemble-notes.sh','work',note.parent,code=1)
        self.assertFalse((self.root/'out').exists())

del _Files
