import json
import subprocess
import sys
import unittest
from pathlib import Path

from test_library import S, URL
import test_library


class Learning(unittest.TestCase):
    tearDown = test_library.Library.tearDown
    cmd = test_library.Library.cmd
    snapshot = test_library.Library.snapshot
    cli = test_library.Library.cli
    fixture = test_library.Library.fixture
    db = test_library.Library.db

    def setUp(self):
        test_library.Library.setUp(self)
        self.a,self.b = self.fixture()
        self.a.write_text('---\nnote_id: first\nstatus: reading\ndomain: 表格\n---\n# 清洗\n## 步骤\n合并数据')
        self.b.write_text('---\nnote_id: second\n---\n# 第二篇')
        self.cli('index')
        self.record = self.lib/'Learning/first.md'

    def progress(self,*args,code=0):
        return self.cli('progress','first',*args,code=code)

    def test_read_only_and_legacy(self):
        before = self.snapshot()
        self.assertEqual(self.progress()['status'],'reading')
        self.assertEqual(self.cli('progress','second')['status'],'unread')
        self.cli('show','first')
        self.cli('search','合并')
        self.assertEqual(self.cli('stats')['statuses'],dict(reading=1,done=0,unread=1))
        self.assertEqual(before,self.snapshot())
        for status in ('done','reading','unread'):
            self.assertEqual(self.progress('--status',status)['status'],status)
            self.assertEqual(self.progress()['status'],status)
        self.assertIsNone(self.progress()['last_read'])

    def test_private_and_recovery(self):
        original = self.a.read_bytes()
        result = self.progress('--favorite','--comment','私有批注','--question','未解问题','--touch')
        self.assertTrue(result['favorite'])
        self.assertTrue(result['last_read'])
        self.assertEqual(result['open_questions'],1)
        private = self.record.read_bytes()
        self.a.parent.rename(self.a.parent.with_name('新名字'))
        self.db.unlink()
        self.lib = self.lib.rename(self.root/'新库')
        self.cli('rebuild')
        self.assertEqual(self.progress(),result)
        self.assertEqual((self.lib/'Learning/first.md').read_bytes(),private)
        self.assertEqual((self.lib/'Videos/新名字/index.md').read_bytes(),original)
        for text in ('私有批注','未解问题'):
            self.assertIn(text,str(self.progress('--private')))
            self.assertNotIn(text,str(self.progress()))
            self.assertNotIn(text,str(self.cli('stats')))
            self.assertNotIn(text.encode(),self.db.read_bytes())
            self.assertEqual(self.cli('search',text)['results'],[])
        self.assertEqual(self.progress('--resolve','1')['open_questions'],0)
        self.assertFalse(self.progress('--no-favorite')['favorite'])

    def test_handwritten_and_stale(self):
        self.progress('--status','done')
        previous = self.progress()['fingerprint']
        body = '## 手写区\r\n  不要改动\r\n---\r\n'
        data = self.record.read_bytes().replace(b'---\n',b'---\ncustom: [1, 2]\n',1)
        self.record.write_bytes(data+body.encode())
        original = self.record.read_bytes()
        self.progress('--status','reading','--if-match',previous,code=3)
        self.assertEqual(self.record.read_bytes(),original)
        self.progress('--favorite')
        self.assertTrue(self.record.read_bytes().endswith(body.encode()))
        import yaml
        fields = yaml.safe_load(self.record.read_text().split('---')[1])
        self.assertEqual(fields['custom'],[1,2])
        self.assertEqual(fields['status'],'done')

    def test_stats(self):
        self.progress('--last-read','2026-11-02T12:00:00+08:00','--favorite')
        self.cli('progress','second','--last-read','2026-11-02T07:00:00Z','--status','done')
        stats = self.cli('stats','--limit','1')
        self.assertEqual(stats['domains'],{'表格':1,'未分类':1})
        self.assertEqual(stats['favorites'],1)
        self.assertEqual([x['note_id'] for x in stats['recent']],['second'])
        self.assertIn('second',self.cmd('library.py','stats','--library',self.lib))
        self.assertIn('reading',self.cmd('library.py','progress','first','--library',self.lib))
        self.progress('--last-read','昨天',code=3)

    def test_concurrent(self):
        token = self.progress()['fingerprint']
        procs = [subprocess.Popen([sys.executable,S/'library.py','--library',self.lib,'--json',
                                   'progress','first','--if-match',token,'--comment',text],
                                  stdout=subprocess.PIPE,stderr=subprocess.PIPE)
                 for text in ('甲','乙')]
        for p in procs:
            out,err = p.communicate(timeout=10)
            self.assertFalse(err)
            self.assertEqual(json.loads(out)['code'],p.returncode)
        self.assertEqual(sorted(p.returncode for p in procs),[0,3])
        self.assertEqual(sum(text in self.record.read_text() for text in ('甲','乙')),1)

    def test_invalid(self):
        self.cli('progress','../first','--status','done',code=3)
        self.cli('progress','missing','--favorite',code=3)
        self.record.parent.mkdir()
        for text in ('手改','---\nschema_version: 3\nnote_id: first\n---\n',
                     '---\nnote_id: second\n---\n','---\nnote_id: first\nstatus: wrong\n---\n'):
            self.record.write_text(text)
            self.progress('--favorite',code=3)
            self.assertEqual(self.record.read_text(),text)
        self.record.unlink()
        self.record.symlink_to(self.a)
        self.progress('--favorite',code=3)
        self.assertTrue(self.record.is_symlink())

    def test_legacy_mapping(self):
        self.b.write_text('# 旧稿')
        self.cli('index')
        temp = self.cli('find-source',URL+'?p=2')['results'][0]['note_id']
        self.cli('progress',temp,'--favorite',code=3)
        self.assertFalse(self.record.parent.exists())
        known = json.loads(self.cmd('metadata.py',self.b,'--library',self.lib,
                                    '--confirm-source','bilibili:BV1234567890:p2'))['note_id']
        self.cli('index')
        self.cli('progress',known,'--favorite')
        self.b.parent.rename(self.lib/'Videos/迁移')
        self.cli('rebuild')
        self.assertTrue(self.cli('progress',known)['favorite'])


    def test_publish_and_queue_independence(self):
        url = URL+'?p=3'
        self.cmd('queue.py','add',url)
        key = self.cmd('queue.py','claim','1','--library',self.lib)
        self.env['VIDEO_NOTES_TASK_ID'] = key
        self.cmd('task.py','init','work')
        work = self.root/'work'
        (work/'plan.json').write_text(self.cmd('plan.py','quick','interview','--zero'))
        (work/'source.json').write_text(json.dumps(dict(url=url)))
        dest = self.lib/'Videos'/'published'
        stage = Path(self.cmd('task.py','stage','work',dest))
        (stage/'index.md').write_text('# 访谈\n## 一\n## 二\n## 三\n')
        args = ['assemble-notes.sh','work',stage,'--library',self.lib]
        self.assertIn('INDEXED',self.cmd(*args))
        receipt = (dest/'publication.json').read_bytes()
        nid = json.loads(receipt)['note_id']
        queue = self.root/'queue/queue.jsonl'
        original = queue.read_bytes()
        self.cli('progress',nid,'--status','done','--comment','测试批注')
        self.assertEqual(queue.read_bytes(),original)
        before = self.cli('progress',nid,'--status','unread')
        self.cmd('queue.py','done',key,'--out',dest)
        self.assertEqual(self.cli('progress',nid),before)
        self.assertEqual(before['status'],'unread')
        self.assertIn('REUSED',self.cmd(*args))
        self.assertEqual((dest/'publication.json').read_bytes(),receipt)

    def test_stale_source(self):
        self.progress('--favorite')
        before = self.record.read_bytes()
        self.a.write_text(self.a.read_text()+'\n修改')
        self.progress('--touch',code=3)
        self.cli('index')
        self.progress('--status','reading')
        (self.a.parent/'source.json').write_text(json.dumps(dict(url=URL+'?p=9')))
        self.cli('index')
        self.progress('--touch',code=3)
        self.assertEqual(before,self.record.read_bytes())

    def test_question_and_edges(self):
        self.progress('--question','问题 A')
        self.progress('--question','问题 B')
        before = self.record.read_bytes()
        for args in [('--question',' '),('--comment',''),('--resolve','0'),('--resolve','3'),
                     ('--last-read','2026-12-10T09:30:00')]:
            self.progress(*args,code=3)
            self.assertEqual(before,self.record.read_bytes())
        self.progress('--resolve','1')
        self.assertEqual(self.cli('stats')['open_questions'],1)
        private = self.progress('--private')
        self.assertEqual([q['resolved'] for q in private['questions']],[True,False])
        self.assertIn('问题 B',self.cmd('library.py','--library',self.lib,'progress','first','--private'))
        self.cli('stats','--limit','51',code=3)


    def test_failed_replace_preserves_original(self):
        self.progress('--comment','原批注')
        before = self.snapshot()
        sys.path.insert(0,str(S))
        self.addCleanup(sys.path.remove,str(S))
        import learning
        from unittest.mock import patch
        raw = self.record.read_bytes()
        with patch.object(learning.os,'replace',side_effect=OSError('模拟替换失败')):
            with self.assertRaises(OSError):
                learning.save(self.record,raw,b'new')
        self.assertEqual(before,self.snapshot())

    def test_learning_directory_conflict(self):
        folder = self.record.parent
        folder.write_text('手改')
        self.progress('--status','done',code=3)
        self.assertEqual(folder.read_text(),'手改')
        folder.unlink()
        folder.symlink_to(self.root/'dest')
        self.progress('--status','done',code=3)
        self.assertFalse((self.root/'dest/first.md').exists())
