import unittest
from urllib.parse import unquote
import re

import test_navigation


class Vault(unittest.TestCase):
    base = test_navigation.Navigation
    tearDown = base.tearDown
    cmd = base.cmd
    snapshot = base.snapshot
    cli = base.cli
    fixture = base.fixture
    configure = base.configure

    def setUp(self):
        self.base.setUp(self)
        self.vault = self.root/'已有 Vault'
        self.vault.mkdir()
        self.dest = self.vault/'课程/公开'
        self.jpg = self.a.parent/'images/图 1.jpg'
        self.jpg.parent.mkdir()
        self.jpg.write_bytes(b'image')
        self.jpg.with_name('私人.jpg').write_bytes(b'private')
        self.a.write_text(self.a.read_text()+'\n![图](images/图%201.jpg)')
        self.cli('index')

    def export(self, *args, folder='课程/公开', code=0):
        return self.cli('obsidian','--vault',self.vault,'--folder',folder,*args,code=code)

    def apply(self, *args):
        return self.export(*args,'--apply',self.export(*args)['token'])

    def test_empty_and_detach(self):
        self.cli('progress','a','--comment','私人学习')
        before = self.snapshot()
        self.assertTrue(self.export()['created'])
        self.assertEqual(before,self.snapshot())
        self.apply()
        initial = self.snapshot()
        self.assertLessEqual(before.items(),initial.items())
        self.assertFalse(self.apply()['created'])
        self.assertEqual(initial,self.snapshot())
        self.apply('--detach')
        self.assertFalse(list(self.dest.glob('.*')))
        self.assertEqual(list(self.dest.rglob('*.jpg')),[self.dest/self.jpg.relative_to(self.lib)])
        self.assertFalse(list(self.dest.rglob('*.json')))
        for page in self.dest.rglob('*.md'):
            self.assertNotIn('私人学习',page.read_text())
            for url in re.findall(r'\]\(([^)]+)\)',page.read_text()):
                target = (page.parent/unquote(url)).resolve()
                self.assertTrue(target.is_relative_to(self.dest) and target.is_file())
        concept, = (self.dest/'Navigation/Concepts').glob('*.md')
        for nid in 'ab':
            self.assertIn(concept.name,unquote((self.dest/f'Navigation/Notes/{nid}.md').read_text()))

    def test_existing_and_edits(self):
        for p in (self.vault/'.obsidian/graph.json',self.dest/'日记.md'):
            p.parent.mkdir(parents=True)
            p.write_text('已有')
        before = self.snapshot()
        self.apply()
        self.assertLessEqual(before.items(),self.snapshot().items())
        self.a.write_text(self.a.read_text()+'新增')
        self.cli('index')
        self.assertIn('Videos/1/index.md',self.apply()['updated'])
        (self.dest/'Videos/1/index.md').write_text('手改')
        before = self.snapshot()
        self.assertTrue(self.export('--apply','bad',code=3)['conflicts'])
        self.assertEqual(before,self.snapshot())

    def test_collision(self):
        self.dest.mkdir(parents=True)
        (self.dest/'Navigation').write_text('占用目录')
        before = self.snapshot()
        self.export(code=3)
        self.assertEqual(before,self.snapshot())

    def test_preview_changed(self):
        token = self.export()['token']
        self.jpg.write_bytes(b'changed')
        self.export('--apply',token,code=3)
        self.assertFalse(self.dest.exists())

    def test_paths(self):
        (self.vault/'link').symlink_to(self.lib)
        for name in ('','.', '../x','.obsidian','x/.trash','link','Learning',str(self.lib)):
            self.export(folder=name,code=3)
        self.vault = self.lib
        self.export(code=3)

    def test_missing_image(self):
        self.jpg.unlink()
        self.export(code=3)
        self.assertFalse(self.dest.exists())

    def test_foreign_file(self):
        path = self.dest/'Navigation/index.md'
        path.parent.mkdir(parents=True)
        path.write_text('自己的入口')
        before = self.snapshot()
        self.assertEqual(self.export(code=3)['conflicts'],['Navigation/index.md'])
        self.assertEqual(before,self.snapshot())

    def test_detach_only_manifest(self):
        self.apply()
        marker = self.dest/'.video-notes-export.json'
        before = self.snapshot()
        self.export('--detach','--apply',self.export()['token'],code=3)
        self.assertEqual(before,self.snapshot())
        self.apply('--detach')
        del before[marker.relative_to(self.root)]
        self.assertEqual(before,self.snapshot())
        self.export(code=3)

    def test_stale_copy_retained(self):
        self.apply()
        self.a.unlink()
        self.cli('index')
        self.assertIn('Videos/1/index.md',self.apply()['retained'])
        self.assertTrue((self.dest/'Videos/1/index.md').is_file())

    def test_foreign_manifest(self):
        self.dest.mkdir(parents=True)
        marker = self.dest/'.video-notes-export.json'
        marker.write_text('{"version":1,"files":{}}')
        before = self.snapshot()
        self.export('--detach',code=3)
        self.assertEqual(before,self.snapshot())
