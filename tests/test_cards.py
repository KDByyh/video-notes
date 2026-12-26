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

    def start_patch(self):
        self.export(self.export()['token'])
        self.delta = self.root/'增量.json'
        self.page = self.vault/'知识体系/分析/清洗/数据连接.md'

    def patch(self, data, token=None, code=0):
        self.delta.write_text(json.dumps(dict(version=1, **data)))
        mode = ['--apply',token] if token else ['--dry-run']
        return self.cli('obsidian','--cards','--cards-patch',self.delta,
                        '--vault',self.vault,'--folder','.',*mode,code=code)

    def test_new_source_with_notes_and_disagreement(self):
        self.start_patch()
        new = self.lib/'Videos/C/index.md'
        new.parent.mkdir()
        new.write_text('---\nnote_id: c\ndomain: 表格\nconcepts: [联接]\n---\n# 第三课')
        self.cli('index')
        self.card['dispute'] = '旧问题'
        self.spec.write_text(json.dumps(self.data))
        tail = b'\n## Comments\r\nKeep me\r\n'
        self.page.write_bytes(self.page.read_bytes()+tail)
        unrelated = self.vault/'视频笔记/左表.md'
        unrelated.write_text('我的笔记')
        data = dict(cards=dict(join=dict(sources={'c':['00:03','新例子']},
                                         disputes={'c':'前提不同'})))
        before = self.spec.read_bytes()
        preview = self.patch(data)
        self.assertEqual(len(preview['preserved']), 2)
        self.assertEqual(self.spec.read_bytes(), before)
        self.assertFalse((self.vault/'视频笔记/第三课.md').exists())
        self.patch(data,preview['token'])
        self.assertTrue(self.page.read_bytes().endswith(tail))
        self.assertEqual(unrelated.read_text(), '我的笔记')
        for value in ('前提不同','旧问题','左表','右表','新例子','第三课'):
            self.assertIn(value,self.page.read_text())
        prior = self.snapshot()
        again = self.patch(data)
        self.assertFalse(again['updated'] or again['additions'] or again['created'])
        self.patch(data, again['token'])
        self.assertEqual(prior, self.snapshot())

    def test_new_card_and_link(self):
        self.start_patch()
        self.config['notes']['b']['concepts'].append('列名')
        self.config['concepts'].append(dict(domain='表格',name='列名'))
        self.configure()
        data = dict(cards=dict(col=dict(name='列名',domain='表格',area='分析',topic='清洗',
                    summary='字段标识',sources={'b':['00:03','例子']},links={'join':'匹配字段'})),
                    route=[['col','怎样选列？']])
        self.patch(data,self.patch(data)['token'])
        self.assertIn('列名',self.page.read_text())
        self.assertIn('数据连接',self.page.with_name('列名.md').read_text())
        self.assertEqual(json.loads(self.spec.read_text())['cards']['join'],self.card)
        self.assertFalse(self.patch(data)['additions'])
        self.assertEqual(self.check_cards()['counts']['relations'], 1)

    def test_patch_cannot_replace_reviewed_values(self):
        self.start_patch()
        before=self.spec.read_bytes()
        for changes in [dict(summary='替换'),dict(sources={'a':['00:04','改写']}),
                        dict(disputes={'missing':'无来源'}),dict(links={'join':'自指'}),
                        dict(sources={'unknown':['00:01','新例子']}),dict(typo=True)]:
            self.patch(dict(cards={'join':changes}),code=3)
        self.assertEqual(before,self.spec.read_bytes())

    def test_edited_middle_or_invalidated_preview(self):
        self.start_patch()
        data=dict(cards=dict(join=dict(disputes={'a':'检查条件'})))
        self.page.write_text(self.page.read_text()+'补记')
        token=self.patch(data)['token']
        self.page.write_text(self.page.read_text()+'继续写')
        self.patch(data,token,code=3)
        self.page.write_text('手改正文')
        self.assertTrue(self.patch(data,code=3)['conflicts'])
        self.assertEqual(self.page.read_text(),'手改正文')
        self.assertEqual(json.loads(self.spec.read_text()),self.data)

    def test_rollback(self):
        import sys
        from unittest.mock import patch
        from test_files import S
        sys.path.insert(0,str(S))
        try:
            import obsidian
        finally:
            sys.path.pop(0)
        self.start_patch()
        original=self.snapshot()
        fresh=self.vault/'新增.md'
        changes=[(self.spec,self.spec.read_bytes(),b'new'),(fresh,None,b'new'),
                 (self.page,self.page.read_bytes(),b'updated')]
        replace=obsidian.navigation.replace
        def fail_last(path,before,after):
            if path==self.page:
                raise OSError('write failure')
            replace(path,before,after)
        with patch.object(obsidian.navigation,'replace',fail_last), self.assertRaises(OSError):
            obsidian.commit(changes)
        self.assertEqual(self.snapshot(), original)

    def test_gaps(self):
        self.start_patch()
        self.config['concepts'].append(dict(domain='网络',name='联机'))
        self.config['notes']['b'] = dict(domain='网络', concepts=['联机'])
        self.configure()
        before = self.snapshot()
        args = ['obsidian','--cards','--vault',self.vault,'--folder','.','--cards-gaps']
        report = self.cli(*args,'--dry-run')
        self.assertNotIn('token',report)
        self.assertEqual(report['gaps'], [
            dict(key='join',domain='表格',name='数据连接',missing=[],review=['b']),
            dict(key=None,domain='网络',name='联机',missing=['b'],review=[])])
        self.cli(*args,'--apply','bad',code=3)
        self.assertEqual(self.snapshot(),before)

    def test_protect_removed_page_and_duplicate_keys(self):
        self.start_patch()
        self.delta.write_text('{"version":1,"cards":{},"cards":{}}')
        self.cli('obsidian','--cards','--cards-patch',self.delta,'--vault',self.vault,
                 '--folder','.','--dry-run',code=3)
        self.assertTrue(self.patch(dict(cards=dict(join=dict(title='新标题'))),code=3)['conflicts'])
        self.page.unlink()
        self.assertTrue(self.patch({},code=3)['conflicts'])
        self.assertFalse(self.page.exists())

    def test_sections_and_multiple_segments(self):
        self.start_patch()
        old = self.page.read_bytes()
        tail = '个人心得\r\n'.encode()
        self.page.write_bytes(old+tail)
        data = dict(cards=dict(join=dict(
            sections={'综合理解':dict(text='比较两边的键。',refs=['a','b'])},
            segments={'a':{'00:04':dict(type='条件',point='先查重',end='00:05')}})))
        self.patch(data,self.patch(data)['token'])
        self.assertTrue(self.page.read_bytes().endswith(tail))
        self.assertIn('来源 1、2',self.page.read_text())
        self.assertIn('00:04–00:05',self.page.read_text())
        self.assertFalse(self.patch(data)['additions'])
        data['cards']['join'].pop('sections')
        data['cards']['join']['segments']['a']={'00:02':dict(type='实例',point='另一个例子')}
        self.patch(data,self.patch(data)['token'])
        self.assertLess(self.page.read_text().index('另一个例子'),self.page.read_text().index('先查重'))
        self.assertEqual(json.loads(self.spec.read_text())['cards']['join']['sources'],self.card['sources'])
        data['cards']['join']['segments']['a']['00:02']['point']='覆盖'
        self.patch(data,code=3)
        self.assertIn('另一个例子',self.page.read_text())

    def test_invalid_evidence(self):
        self.start_patch()
        old = self.page.read_bytes()
        ev = dict(type='条件',point='适用范围')
        for field in [dict(sections={'综合理解':dict(text='只有一个',refs=['a'])}),
                      dict(sections={'适用条件':dict(text='错',refs=['x'])}),
                      dict(segments={'a':{'00:01':ev}}),dict(segments={'x':{'00:02':ev}}),
                      dict(segments={'a':{'00:04':dict(ev,end='00:03')}}),
                      dict(segments={'a':{'00:60':ev}})]:
            self.patch(dict(cards=dict(join=field)),code=3)
        self.assertEqual(self.page.read_bytes(),old)

    def check_cards(self, *opts, code=0):
        before = self.snapshot()
        report = self.cli('obsidian', '--cards', '--vault', self.vault, '--folder', '.',
                          '--cards-check', *opts, code=code)
        self.assertNotIn('token', report)
        self.assertEqual(self.snapshot(), before)
        return report

    def test_check_appended_and_unmanaged(self):
        self.start_patch()
        self.page.write_bytes(self.page.read_bytes() + b'personal note\r\n')
        (self.vault/'private.md').write_text('unmanaged')
        result = self.check_cards('--dry-run')
        self.assertEqual(result['appended'], ['知识体系/分析/清洗/数据连接.md'])
        self.assertNotIn('personal note', str(result))
        self.assertEqual(result['counts']['cards'], 1)
        self.assertEqual(result['counts']['sources'], 2)
        self.assertEqual(result['counts']['attachments'], 1)
        self.assertEqual(result['counts']['notes'], 2)
        self.assertFalse(result['conflicts'])

    def test_check_detects_missing_and_edited(self):
        self.start_patch()
        self.page.write_text('manual replacement')
        (self.vault/'附件/左表/图 1.jpg').unlink()
        result = self.check_cards(code=3)
        self.assertEqual(result['edited'], ['知识体系/分析/清洗/数据连接.md'])
        self.assertEqual(result['missing'], ['附件/左表/图 1.jpg'])
        self.assertEqual(len(result['conflicts']), 2)

    def test_check_outdated_card_with_appendix(self):
        self.start_patch()
        self.page.write_bytes(self.page.read_bytes() + b'comment')
        self.card['summary'] = '改写说明'
        self.spec.write_text(json.dumps(self.data))
        result = self.check_cards(code=3)
        self.assertIn('知识体系/分析/清洗/数据连接.md', result['stale'])
        self.assertTrue(result['appended'])
        self.assertFalse(result['edited'])

    def test_check_manifest_and_options(self):
        self.start_patch()
        for opts in [('--apply', 'bad'), ('--detach',), ('--cards-gaps',),
                     ('--cards-patch', 'patch.json')]:
            self.assertIn('--cards-check', self.check_cards(*opts, code=3)['error'])
        manifest = self.vault/'.video-notes-export.json'
        old = json.loads(manifest.read_text())
        old['files']['../removed.md'] = 'a'*64
        manifest.write_text(json.dumps(old))
        self.assertEqual(self.check_cards(code=3)['obsolete'], ['../removed.md'])
        manifest.unlink()
        self.assertIn('清单', self.check_cards(code=3)['error'])
