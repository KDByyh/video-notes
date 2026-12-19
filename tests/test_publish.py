import json
import hashlib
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

    def test_zero_interview_retry(self):
        note = self.prepare('index.md')
        body = """# 如何安排复习
## 概览
嘉宾用错题决定下次复习内容（讲述 00:12）。
## 知识地图
回忆解法 → 标出卡点 → 复习对应章节。
## 核心内容
主持人问是否重读全书（讲述 00:05）。嘉宾说自己先合上书重做，
只重读卡住的章节（讲述 00:12）。片中没有比较两种方法的效果。
## 时间轴
00:05 提问，00:12 个人做法。
## 追问
如何判断卡点来自概念还是计算？
"""
        args = ['assemble-notes.sh', 'work', note.parent]
        note.write_text(body + '![](images/缺图.jpg)')
        self.cmd(*args, code=1)
        self.assertFalse((self.root/'out').exists())
        note.write_text(body)
        report = json.loads(self.cmd('check-notes.py', note, '--work', 'work', '--json'))
        self.assertEqual(report['numbers']['读图总数'], 0)
        self.assertEqual(report['quality']['images'], [])
        self.assertTrue(report['quality']['original_complete'])
        self.assertFalse(report['quality']['verified'])
        self.cmd(*args)
        published = (self.root/'out/index.md').read_text()
        self.assertTrue(published.startswith('---\n'))
        self.assertEqual(published.split('\n---\n', 1)[1], body)
        self.assertIn('REUSED', self.cmd(*args))

    def test_ordinary_total_read_limit(self):
        note, records = self.prepare_images()
        (note.parent/"images.json").write_text(json.dumps(records))
        log = self.root/'work/readlog.txt'
        log.write_text('sheet 1\n'*3 + 'frame 2\n'*6)
        args = ['check-notes.py', note, '--work', 'work', '--json']
        self.assertTrue(json.loads(self.cmd(*args))['ok'])
        with log.open('a') as stream:
            stream.write('crop 2\n')
        result = json.loads(self.cmd(*args, code=1))
        self.assertEqual(result['numbers']['超额次数']['total'], 1)
        self.cmd('assemble-notes.sh', 'work', note.parent, code=1)
        self.assertFalse((self.root/'out').exists())

    def test_named_note(self):
        note = self.prepare('标题-视频总结.md')
        note.write_text(note.read_text()+'![](images/missing.jpg)')
        self.cmd('assemble-notes.sh','work',note.parent,code=1)
        self.assertFalse((self.root/'out').exists())

    def test_metadata_revision(self):
        note = self.prepare('标题-视频总结.md')
        url = 'https://www.bilibili.com/video/BV1234567890?p=2&token=PRIVATE'
        (self.root/'work/source.json').write_text(json.dumps(dict(url=url)))
        note.write_text('---\ncustom: |\n  ![](images/missing.jpg)\n  $$x_{i$$\n---\n'+note.read_text())
        self.cmd('assemble-notes.sh','work',note.parent)
        old = self.root/'out'/note.name
        original = old.read_bytes()
        first = json.loads(self.cmd('metadata.py', old))
        self.assertEqual(first['source_id'], 'bilibili:BV1234567890:p2')
        for p in old.parent.iterdir():
            if p.is_file():
                self.assertNotIn(b'PRIVATE', p.read_bytes())
        self.cmd('task.py','init','new')
        stage = Path(self.cmd('task.py','stage','new','revision'))
        self.cmd('refetch.sh','new',stage,old,'--revision')
        self.cmd('assemble-notes.sh','new',stage)
        new = self.root/'revision'/old.name
        second = json.loads(self.cmd('metadata.py',new))
        self.assertNotEqual(first['note_id'], second['note_id'])
        self.assertEqual(first['source_id'], second['source_id'])
        self.assertIn(first['note_id'], new.read_text())
        self.assertEqual(original, old.read_bytes())
        self.assertFalse((self.root/'.video-notes').exists())


    def test_header_checks(self):
        note = self.prepare('index.md')
        args = ['check-notes.py', note, '--work', 'work', '--json']
        baseline = json.loads(self.cmd(*args))['numbers']
        body = note.read_text()
        note.write_text('---\n# 注释\nx: |\n  （画面 01:23）存疑\n  $$x_{i$$\n---\n'+body)
        self.assertEqual(json.loads(self.cmd(*args))['numbers'], baseline)
        self.cmd('verify-code.py', note, '--strict')
        note.write_text('---\nx: invalid\n'+body)
        self.assertFalse(json.loads(self.cmd(*args,code=1))['ok'])
        self.cmd('verify-code.py', note, '--strict', code=1)
        self.cmd('assemble-notes.sh','work',note.parent,code=1)
        self.assertFalse((note.parent/'publication.json').exists())


    def test_standalone_legacy_revision(self):
        old = self.root/'legacy'
        old.mkdir()
        note = old/'index.md'
        body = b'# Title\n## A\n## B\n## C\n'
        note.write_bytes(body)
        (old/'source.json').write_text('{"url":"test"}')
        self.cmd('task.py','init','new')
        (self.root/'new/plan.json').write_text(self.cmd('plan.py','quick','interview','--zero'))
        stage = Path(self.cmd('task.py','stage','new','revision'))
        self.cmd('refetch.sh','new',stage,note,'--revision')
        self.cmd('assemble-notes.sh','new',stage)
        self.assertIn('legacy-'+hashlib.sha256(body).hexdigest(),
                      (self.root/'revision/index.md').read_text())
        self.assertEqual(note.read_bytes(),body)
        self.assertFalse((self.root/'.video-notes').exists())


del _Files
