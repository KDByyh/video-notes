import json
import re
import unittest
from urllib.parse import unquote

import test_obsidian


class Cards(unittest.TestCase):
    base = test_obsidian.Vault.base
    tearDown = base.tearDown
    cmd = base.cmd
    snapshot = base.snapshot
    cli = base.cli
    fixture = base.fixture
    configure = base.configure

    def setUp(self):
        test_obsidian.Vault.setUp(self)
        self.spec = self.lib/'.video-notes/cards.json'
        self.card = dict(name='数据连接', domain='表格', area='分析', topic='清洗',
                         summary='按键匹配两张表。', sources={'a':['00:01','左表'], 'b':['00:02','右表']})
        self.data = dict(version=1, title='表格', intro='从表格开始', titles={'a':'左表','b':'右表'},
                         cards={'join':self.card}, route=[['join','如何检查重复？']])

    def export(self, token=None, code=0):
        self.spec.write_text(json.dumps(self.data))
        args = ['--apply',token] if token else ['--dry-run']
        return self.cli('obsidian','--cards','--vault',self.vault,'--folder','.',*args,code=code)

    def test_reading(self):
        self.cli('progress','a','--comment','私人学习')
        preview = self.export()
        self.assertFalse(list(self.vault.iterdir()))
        self.export(preview['token'])
        self.assertTrue((self.vault/'00 使用说明.md').exists())
        self.assertTrue((self.vault/'附件/左表/图 1.jpg').exists())
        self.assertEqual(len(list(self.vault.rglob('*.jpg'))),1)
        page = self.vault/'知识体系/分析/清洗/数据连接.md'
        self.assertIn('联接', page.read_text())
        for p in self.vault.rglob('*.md'):
            self.assertNotIn('私人学习',p.read_text())
            for url in re.findall(r'\]\(([^)]+)\)',p.read_text()):
                self.assertTrue((p.parent/unquote(url)).is_file())
        self.assertFalse(self.export()['updated'])
        page.write_text('手写')
        self.assertTrue(self.export(code=3)['conflicts'])
        self.assertEqual(page.read_text(),'手写')

    def test_validation(self):
        for field, value in [('title','..'),('topic','../x'),('area','.obsidian'),('title','左表'),
                             ('links',{'unknown':'关联'}),('sources',{'a':['00:01','仅一条']}),
                             ('extra',['补充','file:///tmp/x'])]:
            with self.subTest(field=field):
                self.card[field] = value
                self.export(code=3)
                del self.card[field]
                self.card.update(area='分析',topic='清洗',sources={'a':['00:01','左表'],'b':['00:02','右表']})
        self.assertFalse(list(self.vault.iterdir()))

    def test_incremental(self):
        token = self.export()['token']
        self.card['dispute'] = '两段讲解的范围不同'
        self.export(token,code=3)
        self.export(self.export()['token'])
        self.config['concepts'].append(dict(domain='网络',name='联机'))
        self.config['notes']['b'] = dict(domain='网络', concepts=['联机'])
        self.configure()
        self.export(code=3)
        self.card['sources'].pop('b')
        self.data['cards']['net'] = dict(domain='网络',name='联机',area='网络',topic='基础',
                                         summary='设备建立通信。',links={'join':'同词异义'},
                                         sources={'b':['00:02','对比']})
        self.export(self.export()['token'])
        for f,other in [('数据连接','联机'),('联机','数据连接')]:
            self.assertIn(other,next(self.vault.rglob(f+'.md')).read_text())
