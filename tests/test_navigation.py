import json
from pathlib import Path
import re
import unittest
from urllib.parse import unquote

import test_library


class Navigation(unittest.TestCase):
    tearDown = test_library.Library.tearDown
    cmd = test_library.Library.cmd
    snapshot = test_library.Library.snapshot
    cli = test_library.Library.cli
    fixture = test_library.Library.fixture
    db = test_library.Library.db

    def setUp(self):
        test_library.Library.setUp(self)
        self.a, self.b = self.fixture()
        self.b = self.b.rename(self.b.with_name('清洗 (B)#%-视频总结.md'))
        self.a.write_text('---\nnote_id: a\ndomain: 表格\ntopics: [清洗]\nconcepts: [连接]\n---\n# 原稿 A\n## 第一步')
        self.b.write_text('---\nnote_id: b\naliases: [连接]\n---\n# 原稿 B\n## 第二步')
        self.rules = self.lib/'.video-notes/relations.json'
        self.config = dict(version=1, concepts=[
            dict(domain='表格', name='数据连接', aliases=['连接','联接']),
            dict(domain='网络', name='连接')],
            notes=dict(b=dict(domain='表格', topics=['清洗'], concepts=['联接'])))
        self.nav = self.lib/'Navigation'
        self.configure()

    def configure(self):
        self.rules.write_text(json.dumps(self.config,ensure_ascii=False))
        self.cli('index')

    def links(self, page):
        links = re.findall(r'\]\(([^)]+)\)',page.read_text())
        self.assertTrue(links)
        for url in links:
            self.assertFalse(url.startswith(('/','http:','file:')))
            target = (page.parent/unquote(url)).resolve()
            self.assertTrue(target.is_relative_to(self.lib) and target.is_file(), url)
            yield target

    def test_graph(self):
        self.cli('progress','a','--comment','不可外传')
        before = self.snapshot()
        preview = self.cli('navigate','--dry-run')
        self.assertEqual(before,self.snapshot())
        self.assertTrue(preview['created'])
        self.cli('navigate','--apply')
        pages = list(self.nav.rglob('*.md'))
        for page in pages:
            self.assertNotIn('不可外传',page.read_text())
            list(self.links(page))
        self.assertTrue((self.nav/'index.md').is_file())
        self.assertEqual(len(list((self.nav/'Domains').glob('*.md'))),1)
        self.assertEqual(len(list((self.nav/'Topics').glob('*.md'))),1)
        concept, = (self.nav/'Concepts').glob('*.md')
        self.assertIn('数据连接',concept.read_text())
        self.assertIn('联接',concept.read_text())
        self.assertTrue({self.a,self.b}.issubset(set(self.links(concept))))
        for origin, target in [('a','b'),('b','a')]:
            related, = self.cli('related',origin)['results']
            self.assertEqual(related['note_id'],target)
            self.assertEqual(related['shared'],[dict(domain='表格',name='数据连接',confirmed=True)])
            self.assertIn(concept,list(self.links(self.nav/'Notes'/f'{origin}.md')))
        for word in ('联接','数据连接','清洗'):
            self.assertEqual({r['note_id'] for r in self.cli('search',word)['results']},{'a','b'})
        self.assertLessEqual(before.items(),self.snapshot().items())

    def test_homonyms(self):
        self.config['notes']['b'] = dict(domain='网络',concepts=['连接'])
        self.configure()
        self.assertEqual(self.cli('related','a')['results'],[])
        self.cli('navigate','--apply')
        self.assertEqual(len(list((self.nav/'Concepts').glob('*.md'))),2)
        old = self.db.read_bytes()
        self.config['concepts'].append(dict(domain='表格',name='另外',aliases=['连接']))
        self.rules.write_text(json.dumps(self.config))
        self.cli('index',code=3)
        self.assertEqual(old,self.db.read_bytes())

    def test_unconfirmed(self):
        self.config['notes']['b']['concepts'] = ['陌生词']
        self.configure()
        self.assertEqual(self.cli('related','a')['results'],[])
        result = self.cli('navigate','--apply')
        self.assertIn('陌生词',str(result['unconfirmed']))
        self.assertEqual(len(list((self.nav/'Concepts').glob('*.md'))),1)

    def test_incremental(self):
        self.cli('navigate','--apply')
        initial = self.snapshot()
        inode = (self.nav/'Notes/b.md').stat().st_ino
        self.cli('navigate','--apply')
        self.assertEqual(initial,self.snapshot())
        self.a.parent.rename(self.lib/'Videos/改名')
        self.cli('navigate','--apply',code=3)
        self.cli('index')
        change = self.cli('navigate','--apply')
        self.assertIn('Navigation/Notes/a.md',change['updated'])
        self.assertNotIn('Navigation/Notes/b.md',change['updated'])
        self.assertEqual((self.nav/'Notes/b.md').stat().st_ino,inode)
        self.lib = self.lib.rename(self.root/'新库')
        self.nav = self.lib/'Navigation'
        self.cli('rebuild')
        self.assertEqual(self.cli('navigate','--apply')['updated'],[])
        for page in self.nav.rglob('*.md'):
            list(self.links(page))

    def test_hand_edit(self):
        self.cli('navigate','--apply')
        modified = self.nav/'Notes/a.md'
        modified.write_text('手工内容')
        self.a.write_text(self.a.read_text().replace('原稿 A','新标题'))
        self.cli('index')
        before = self.snapshot()
        self.cli('navigate','--apply',code=3)
        self.assertEqual(before,self.snapshot())
        self.assertEqual(modified.read_text(),'手工内容')

    def test_existing_page(self):
        self.nav.mkdir()
        (self.nav/'index.md').write_text('已有文档')
        before = self.snapshot()
        self.cli('navigate','--apply',code=3)
        self.assertEqual(before,self.snapshot())

    def test_rule_change_and_cleanup(self):
        self.cli('navigate','--apply')
        extra = self.nav/'Concepts/手写.md'
        extra.write_text('请保留')
        self.config['concepts'][0]['aliases'].remove('联接')
        self.configure()
        self.assertEqual(self.cli('related','a')['results'],[])
        self.assertEqual([r['note_id'] for r in self.cli('search','联接')['results']],['b'])
        self.config['concepts'] = []
        self.configure()
        preview = self.cli('navigate')
        self.assertTrue(any(p.startswith('Navigation/Concepts/') for p in preview['removed']))
        self.cli('navigate','--apply')
        self.assertEqual(list(extra.parent.glob('*.md')),[extra])
        self.assertEqual(extra.read_text(),'请保留')
        self.assertEqual(self.cli('related','a')['results'],[])

    def test_empty(self):
        self.lib = self.root/'空库'
        self.cli('init')
        self.cli('index')
        self.assertEqual(self.cli('navigate','--apply')['created'],['Navigation/index.md'])
        self.assertIn('0 篇',(self.lib/'Navigation/index.md').read_text())
        self.assertEqual(self.cli('navigate','--apply')['created'],[])

    def test_without_catalog(self):
        self.rules.unlink()
        self.b.write_text('---\nnote_id: b\ndomain: 网络\nconcepts: [连接]\n---\n# 文档 B')
        self.cli('index')
        self.assertEqual(self.cli('related','a')['results'],[])
        self.assertEqual(len(self.cli('navigate','--apply')['unconfirmed']),2)
        self.assertFalse((self.nav/'Concepts').exists())

    def test_unsafe(self):
        self.nav.mkdir()
        (self.nav/'Notes').symlink_to(self.root/'dest')
        self.cli('navigate','--apply',code=3)
        self.assertFalse((self.root/'dest/a.md').exists())
        self.assertFalse((self.nav/'index.md').exists())
        self.rules.write_text('{"version":1,"concepts":[],"notes":{},"notes":{}}')
        self.cli('index',code=3)

    def test_upgrade(self):
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect(self.db)) as db:
            db.execute('ALTER TABLE notes DROP COLUMN taxonomy')
            db.execute('PRAGMA user_version=1')
            db.commit()
        before = self.snapshot()
        self.assertTrue(self.cli('scan','--dry-run')['upgrade'])
        self.assertEqual(before,self.snapshot())
        self.cli('index')
        self.assertEqual(self.cli('related','a')['results'][0]['note_id'],'b')
        self.cli('navigate','--apply')

    def test_source_and_learning_untouched(self):
        url = 'https://www.bilibili.com/video/BV1234567890?p=3'
        self.cmd('task.py','init','work')
        work = self.root/'work'
        (work/'plan.json').write_text(self.cmd('plan.py','quick','interview','--zero'))
        (work/'source.json').write_text(json.dumps(dict(url=url)))
        dest = self.lib/'Videos'/'published'
        stage = Path(self.cmd('task.py','stage','work',dest))
        (stage/'index.md').write_text('---\ndomain: 表格\nconcepts: [数据连接]\n---\n# 访谈\n## A\n## B\n## C\n')
        args = ['assemble-notes.sh','work',stage,'--library',self.lib]
        self.cmd(*args)
        nid = json.loads((dest/'publication.json').read_text())['note_id']
        self.cli('progress',nid,'--comment','秘密')
        before = self.snapshot()
        self.cli('navigate','--apply')
        self.assertLessEqual(before.items(),self.snapshot().items())
        self.nav.rename(self.lib/'导航备份')
        self.assertIn('REUSED',self.cmd(*args))
        self.assertEqual(len(self.cli('related',nid)['results']),2)

    def test_partial_update_preserves_unrelated_edits(self):
        self.cli('navigate','--apply')
        edited = self.nav/'Notes/b.md'
        content = edited.read_bytes() + '手写补充'.encode()
        edited.write_bytes(content)
        self.a.write_text(self.a.read_text().replace('第一步','新章节'))
        self.cli('index')
        result = self.cli('navigate','--apply')
        self.assertEqual(result['updated'],['Navigation/Notes/a.md'])
        self.assertEqual(result['preserved'],['Navigation/Notes/b.md'])
        self.assertEqual(edited.read_bytes(),content)
        self.b.unlink()
        self.cli('index')
        self.cli('navigate','--apply',code=3)
        self.assertEqual(edited.read_bytes(),content)

    def test_alias_scope_and_statistics(self):
        self.assertEqual(self.cli('stats')['domains'],{'表格':2})
        self.config['notes']['b']['domain'] = '网络'
        self.config['notes']['b']['concepts'] = ['连接']
        self.configure()
        self.assertEqual(self.cli('stats')['domains'],{'表格':1,'网络':1})
        self.assertEqual(self.cli('related','b')['results'],[])
        self.assertEqual(self.cli('search','数据连接')['results'][0]['note_id'],'a')
        self.assertEqual(self.cli('scan','--dry-run')['changed'],[])
