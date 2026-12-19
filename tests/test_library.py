import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from test_files import Files as _Files, S

URL = 'https://www.bilibili.com/video/BV1234567890'


class Library(unittest.TestCase):
    setUp = _Files.setUp
    tearDown = _Files.tearDown
    cmd = _Files.cmd
    snapshot = _Files.snapshot

    @property
    def db(self):
        return self.lib/'.video-notes/index.sqlite'

    def cli(self, *args, code=0):
        return json.loads(self.cmd('library.py', '--library', self.lib, '--json', *args, code=code))

    def fixture(self):
        self.lib = self.root/'中文 库'
        self.cli('init')
        notes = []
        for part, name in enumerate(['index.md','旧稿-视频总结.md'], 1):
            path = self.lib/'Videos'/str(part)/name
            path.parent.mkdir()
            path.write_text('# 相同标题\n## 清洗\n00:12 合并数据列\n## 回顾\n01:20 练习')
            (path.parent/'source.json').write_text(json.dumps(dict(url=URL+f'?p={part}')))
            notes.append(path)
        return notes

    def test_roundtrip(self):
        notes = self.fixture()
        before = self.snapshot()
        self.assertEqual(len(self.cli('scan','--dry-run')['added']), 2)
        self.assertEqual(before, self.snapshot())
        self.assertEqual(self.cli('index')['count'], 2)
        matches = self.cli('search','合并数据')['results']
        self.assertEqual(len(matches), 2)
        self.assertEqual(matches[0]['chapter'], '清洗')
        self.assertEqual(matches[0]['time'], '00:12')
        self.assertNotEqual(matches[0]['note_id'], matches[1]['note_id'])
        self.db.unlink()
        self.cli('rebuild')
        self.assertEqual(matches, self.cli('search','合并数据')['results'])
        for p in notes:
            self.assertEqual(hashlib.sha256(p.read_bytes()).digest(), before[p.relative_to(self.root)])

    def test_identity_and_changes(self):
        a,b = self.fixture()
        self.cli('index')
        self.assertEqual(self.cli('index')['added'], [])
        one = self.cli('find-source',URL+'/?utm=123&p=1')['results']
        self.assertEqual(len(one),1)
        self.assertEqual(one, self.cli('find-source',URL)['results'])
        self.assertNotEqual(one, self.cli('find-source',URL+'?p=2')['results'])
        a.parent.rename(a.parent.with_name('改名'))
        b.unlink()
        delta = self.cli('index')
        self.assertEqual(len(delta['removed']),2)
        self.assertEqual(len(delta['added']),1)
        self.lib = self.lib.rename(self.root/'移动')
        self.assertEqual(self.cli('find-source', URL)['results'][0]['note_id'],one[0]['note_id'])
        self.assertEqual(self.cli('search','不存在')['results'],[])

    def test_chapters(self):
        a,b = self.fixture()
        for i,note in enumerate([a,b]):
            note.write_text(f'---\nnote_id: n{i}\ntags: [教程]\nconcepts: [函数]\naliases: [公式]\n---\n'+note.read_text())
        self.cli('index')
        for word in ('函数','教程','公式','相同标题','合并数据'):
            self.assertEqual(len(self.cli('search',word,'--limit','1')['results']),1)
        self.assertIn('教程',self.cli('search','教程')['results'][0]['snippet'])
        self.assertEqual(self.cli('related','n0')['results'][0]['note_id'],'n1')
        chapter = self.cli('show','n0','--chapter','回顾')['results'][0]
        self.assertIn('练习',chapter['snippet'])
        self.assertNotIn('合并数据',chapter['snippet'])
        self.assertFalse(self.cli('rebuild','--no-fts')['fts'])
        self.assertEqual(len(self.cli('search','合并数据')['results']),2)
        self.assertEqual(self.cli('search',"' OR 1=1 --")['results'],[])

    def test_recovery(self):
        a,b = self.fixture()
        self.cli('index')
        old = self.db.read_bytes()
        a.write_text('---\nx: [\n---\n')
        self.cli('rebuild',code=3)
        self.assertEqual(self.db.read_bytes(),old)
        a.write_text('# 新稿')
        self.db.write_bytes(b'broken')
        self.cli('index',code=1)
        self.assertEqual(self.cli('rebuild')['count'],2)

    def test_conflicts_and_privacy(self):
        self.lib = self.root/'库'
        self.cli('scan','--dry-run',code=2)
        self.cli('init','--videos','../outside',code=3)
        self.cli('init','--videos','旧笔记')
        self.cli('init',code=3)
        folder = self.lib/'旧笔记'
        (folder/'index.md').write_text('# 待确认')
        (folder/'新版-视频总结.md').write_text('---\nschema_version: 9\n---\n# 未支持')
        for name in ['.stage-123','images','Learning']:
            (folder/name).mkdir()
            (folder/name/'index.md').write_text('# 隐私')
        (folder/'transcript.md').write_text('# 隐私')
        report = self.cli('index')
        self.assertEqual(report['unknown'],['旧笔记/index.md'])
        self.assertEqual(report['unsupported'],['旧笔记/新版-视频总结.md'])
        self.assertEqual(report['count'],1)
        self.assertEqual(self.cli('search','隐私')['results'],[])
        (folder/'入口').symlink_to(self.root/'dest')
        self.cli('index',code=3)

    def test_concurrent(self):
        a,b = self.fixture()
        self.cli('index')
        a.write_text('# 第二版\n## 方法\n新内容')
        procs = [subprocess.Popen([sys.executable,S/'library.py','--library',self.lib,'--json',op],
                                  stdout=subprocess.PIPE,stderr=subprocess.PIPE)
                 for op in ['index','rebuild','index']]
        for p in procs:
            out,err = p.communicate(timeout=15)
            self.assertEqual(p.returncode,0,err+out)
        self.assertEqual(len(self.cli('search','新内容')['results']),1)
        self.assertEqual(len(self.cli('search','合并数据')['results']),1)

    def test_mapping_and_duplicates(self):
        a,b = self.fixture()
        mapped = json.loads(self.cmd('metadata.py',a,'--library',self.lib,
                                     '--confirm-source','bilibili:BV1234567890:p1'))
        self.cli('index')
        self.assertEqual(self.cli('find-source',URL)['results'][0]['note_id'],mapped['note_id'])
        a.parent.rename(a.parent.with_name('改名'))
        self.cli('rebuild')
        self.assertEqual(self.cli('find-source',URL)['results'][0]['note_id'],mapped['note_id'])
        b.write_text('---\nnote_id: '+mapped['note_id']+'\n---\n# 重复')
        self.assertTrue(self.cli('scan','--dry-run',code=3)['conflicts'])
        self.cli('index',code=3)

    def test_publish_and_queue(self):
        self.lib = self.root/'库'
        self.cli('init')
        self.cli('index')
        self.cmd('queue.py','add',URL)
        self.cmd('queue.py','add',URL+'/?p=1')
        self.cmd('queue.py','add',URL+'?p=2')
        key = self.cmd('queue.py','claim','1','--library',self.lib)
        self.cmd('queue.py','claim','2','--library',self.lib,code=1)
        self.env['VIDEO_NOTES_TASK_ID'] = key
        self.cmd('task.py','init','work')
        (self.root/'work/plan.json').write_text(self.cmd('plan.py','quick','interview','--zero'))
        (self.root/'work/source.json').write_text(json.dumps(dict(url=URL)))
        dest = self.lib/'Videos'/'test'
        stage = Path(self.cmd('task.py','stage','work',dest))
        (stage/'index.md').write_text('# 标题\n## A\n## B\n## C\n')
        self.db.write_bytes(b'broken')
        args = ['assemble-notes.sh','work',stage,'--library',self.lib]
        self.assertIn('PUBLISHED',self.cmd(*args))
        self.assertTrue((self.db.parent/'rebuild.pending').exists())
        original = (dest/'publication.json').read_bytes()
        self.cmd('queue.py','done',key,'--out',dest)
        self.cli('rebuild')
        self.assertFalse((self.db.parent/'rebuild.pending').exists())
        self.cmd('queue.py','claim','2','--library',self.lib,code=1)
        self.cmd('queue.py','claim','3','--library',self.lib)
        rows = json.loads(self.cmd('queue.py','list','--all','--json'))
        self.assertEqual([r['status'] for r in rows], ['done','pending','processing'])
        self.assertIn('REUSED',self.cmd(*args))
        self.assertEqual((dest/'publication.json').read_bytes(),original)
        first = self.cli('find-source',URL)['results']
        self.assertEqual(len(first),1)
        revision = self.cmd('queue.py','claim','2','--library',self.lib,'--revision-of',first[0]['note_id'])
        self.env['VIDEO_NOTES_TASK_ID'] = revision
        self.cmd('task.py','init','new')
        updated = dest.with_name('revision')
        stage = self.cmd('task.py','stage','new',updated)
        self.cmd('refetch.sh','new',stage,dest/'index.md','--revision')
        self.assertIn('INDEXED',self.cmd('assemble-notes.sh','new',stage,'--library',self.lib))
        self.cmd('queue.py','done',revision,'--out',dest,code=1)
        self.cmd('queue.py','done',revision,'--out',updated)
        self.assertEqual(len(self.cli('find-source',URL)['results']),2)


    def test_local_and_fts_fallback(self):
        a,b = self.fixture()
        media = self.root/'私人 文件.mp4'
        media.write_bytes(b'local sample')
        sid = 'local:'+hashlib.sha256(media.read_bytes()).hexdigest()
        (a.parent/'source.json').write_text(json.dumps(dict(url=sid)))
        self.cli('index')
        hit = self.cli('find-source',media)['results'][0]
        self.assertEqual(hit['source_id'],sid)
        self.assertNotIn(media.name,str(hit))
        sys.path.insert(0,str(S))
        self.addCleanup(sys.path.remove,str(S))
        import library_index
        from unittest.mock import patch
        lib = library_index.Library(self.lib)
        with patch.object(library_index,'supports_fts',return_value=False):
            self.assertEqual(len(lib.query('search','合并数据')['results']),2)
            self.assertFalse(lib.update()['fts'])
        self.assertEqual(len(self.cli('search','合并数据')['results']),2)

    def test_incremental_and_limits(self):
        a,b = self.fixture()
        self.cli('index')
        original = self.db.stat().st_ino
        self.cli('index')
        self.assertEqual(self.db.stat().st_ino,original)
        a.write_text('# 版本二\n## 细节\n00:22 '+('示例'*100)+'Ｆｏｏ')
        self.assertEqual(self.cli('index')['changed'],['Videos/1/index.md'])
        result = self.cli('search','foo','--length','20')['results'][0]
        self.assertIn('Ｆｏｏ',result['snippet'])
        self.assertLessEqual(len(result['snippet']),20)
        self.cli('search','foo','--limit','0',code=3)
        self.assertEqual(len(self.cli('search','合并数据')['results']),1)


    def test_reserved_files(self):
        self.fixture()
        marker = self.db.parent/'rebuild.pending'
        marker.write_text('手改')
        self.cli('index',code=3)
        self.assertEqual(marker.read_text(),'手改')
        self.db.symlink_to(self.root/'dest/index.md')
        self.cli('rebuild',code=3)
        self.assertTrue(self.db.is_symlink())


del _Files
