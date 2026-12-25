import hashlib
import json
import unittest
import test_cards


class Batch(unittest.TestCase):
    base = test_cards.Cards.base
    setUp = test_cards.Cards.setUp
    tearDown = test_cards.Cards.tearDown
    cmd = test_cards.Cards.cmd
    snapshot = test_cards.Cards.snapshot
    cli = test_cards.Cards.cli
    fixture = test_cards.Cards.fixture
    configure = test_cards.Cards.configure
    export = test_cards.Cards.export
    start_patch = test_cards.Cards.start_patch
    patch = test_cards.Cards.patch

    def setup_batch(self):
        self.start_patch()
        self.folder = self.root/'incoming'
        self.ev = self.root/'evidence'
        self.ev.mkdir()
        self.manifest = self.root/'list.json'
        self.select = self.root/'selection.json'
        self.sid = 'bilibili:BV1234567890:p3'
        self.alt = 'bilibili:BV1234567890:p4'
        self.aliases = {self.alt:dict(primary=self.sid,reason='人工比对')}
        self.write(self.manifest,expected=[self.sid,self.alt],source_aliases=self.aliases)
        self.add('c',self.sid)

    def write(self, path, **kw):
        path.write_text(json.dumps(dict(version=1,**kw)))

    def add(self, nid, sid):
        folder = self.folder/nid
        folder.mkdir(parents=True)
        note = folder/'index.md'
        note.write_text(f'''---
domain: 表格
concepts: [联接, 字段]
duration_seconds: 120
title: "A|B"
note_id: {nid}
source_id: {sid}
---
# 测试
[[3−λ,1],[0,2−λ]] 与 [[1/3,1],[0,2]] 和 [[真链接]]
`[[1,2],[3,4]]`
```
[[1,2],[3,4]]
```''')
        self.write(folder/'publication.json',note_id=nid,source_id=sid,original_complete=True,
                   note='index.md',files={'index.md':hashlib.sha256(note.read_bytes()).hexdigest()})
        evidence = [dict(time='00:02',end='00:08',type='预告',point='预告'),
                    dict(time='01:00',type='实例',point='合并两表')]
        self.items = [dict(domain='表格',term='联接',key='join',evidence=evidence,
                           relations=[dict(type='前置',target='字段',reason='匹配需要字段')]),
                      dict(domain='表格',term='字段',defer='待确认')]
        self.write(self.ev/(nid+'.json'),note_id=nid,source_id=sid,items=self.items)

    def review(self,*extra,code=0):
        return self.cli('batch-review','--incoming',self.folder,'--evidence',self.ev,*extra,code=code)

    def test_evidence_and_proposal(self):
        self.setup_batch()
        self.write(self.select,cards={'join':dict(domain='表格',name='数据连接',pick={'c':1})})
        snap=self.snapshot()
        report=self.review('--selection',self.select,'--manifest',self.manifest)
        self.assertEqual(snap,self.snapshot())
        self.assertEqual(report['suggested_titles'],{'c':'A B'})
        self.assertEqual(len(report['notes']['c']['matrix_body_lines']),2)
        self.assertEqual(report['counts']['unconfirmed'],1)
        self.assertEqual(report['counts']['relations'],1)
        self.assertEqual(report['proposed_patch']['cards'],{'join':dict(sources={'c':['01:00','合并两表']})})
        self.assertEqual(report['confirmed_gaps'][0]['missing'],['c'])

    def test_manifest_and_title_collision(self):
        self.setup_batch()
        self.add('d',self.alt)
        self.assertEqual(len(set(self.review()['suggested_titles'].values())),2)
        self.review('--manifest',self.manifest,code=3)
        self.write(self.manifest,expected=[self.sid,self.alt,'bilibili:BV1234567890:p5'])
        self.assertEqual(len(self.review('--manifest',self.manifest,code=3)['missing_sources']),1)
        (self.folder/'c/index.md').write_text('手改')
        self.assertTrue(self.cli('batch-review','--incoming',self.folder,code=3)['conflicts'])

    def test_wrong_source_time_and_keys(self):
        self.setup_batch()
        for i in ('02:00','01:99','00:10'):
            self.items[0]['evidence'][0]['time']=i
            self.write(self.ev/'c.json',note_id='c',source_id=self.sid,items=self.items)
            self.review(code=3)
        self.write(self.ev/'c.json',note_id='c',source_id=self.alt,items=[])
        self.review(code=3)
        self.items[0]['evidence'][0]['time']='00:01'
        self.items[1]['key']='join'
        self.write(self.ev/'c.json',note_id='c',source_id=self.sid,items=self.items)
        self.assertEqual(self.review()['counts']['key_conflicts'],2)

    def test_alias_home_and_matrix(self):
        import shutil
        self.setup_batch()
        shutil.copytree(self.folder/'c', self.lib/'Videos/c')
        self.cli('index')
        data=dict(titles={'c':'A B'},domain_home=True,source_aliases=self.aliases,
                  cards={'join':dict(sources={'c':['00:02','例子']})})
        self.patch(data,self.patch(data)['token'])
        result=self.cli('find-source',self.alt)
        self.assertEqual(result['results'][0]['note_id'],'c')
        self.assertEqual(result['matched_alias']['primary'],self.sid)
        body=(self.vault/'视频笔记/A B.md').read_text()
        self.assertIn('`[[3−λ,1],[0,2−λ]]` 与 `[[1/3,1],[0,2]]` 和 [[真链接]]',body)
        self.assertIn('\n`[[1,2],[3,4]]`\n```\n[[1,2],[3,4]]',body)
        self.assertIn('表格（3 篇）',(self.vault/'01 知识导航.md').read_text())
        self.assertFalse(self.patch(data)['updated'])
        for sid,primary in [(self.sid,self.sid),(self.alt,self.alt),('bad',self.sid)]:
            self.patch(dict(source_aliases={sid:dict(primary=primary,reason='冲突')}),code=3)

    def test_review_existing_multiple_picks(self):
        import shutil
        self.setup_batch()
        def select(pick):
            self.write(self.select,cards={'join':dict(domain='表格',name='数据连接',pick={'c':pick})})
        select([1,0])
        args = ['--selection',self.select]
        draft=self.review(*args)['proposed_patch']['cards']
        self.assertEqual(draft['join']['sources']['c'],['01:00','合并两表'])
        self.assertEqual(draft['join']['segments']['c']['00:02']['end'],'00:08')
        self.review('--review-existing',code=3)
        shutil.copytree(self.folder/'c',self.lib/'Videos/c')
        self.cli('index')
        data=dict(titles={'c':'第三课'},cards={'join':dict(sources={'c':['01:00','合并两表']})})
        self.patch(data,self.patch(data)['token'])
        self.review(code=3)
        select(0)
        result=self.review(*args,'--review-existing')['proposed_patch']['cards']['join']
        self.assertEqual(result,dict(segments=draft['join']['segments']))
        self.patch(dict(cards={'join':result}),self.patch(dict(cards={'join':result}))['token'])
        self.assertIn('00:02–00:08',self.page.read_text())
        self.assertEqual(self.review(*args,'--review-existing')['proposed_patch']['cards'], {})
        self.items[0]['evidence'][0]['point']='同一时间另一种说法'
        self.write(self.ev/'c.json',note_id='c',source_id=self.sid,items=self.items)
        self.review(*args,'--review-existing',code=3)
        f=self.folder/'c/index.md'
        f.write_text(f.read_text()+'修改')
        pub=self.folder/'c/publication.json'
        info=json.loads(pub.read_text())
        info['files']['index.md']=hashlib.sha256(f.read_bytes()).hexdigest()
        pub.write_text(json.dumps(info))
        self.review('--review-existing',code=3)

    def setup_audit(self):
        self.setup_batch()
        self.transcript = self.root/'speech.txt'
        self.transcript.write_text('# 转写\n[60.0-63.1] 合并两表\n[90-91] 窗口外')
        self.mapping = self.root/'sources.json'
        self.write(self.mapping,sources={self.sid:'speech.txt'})
        self.quotes = self.root/'quotes.json'
        self.write(self.select,cards={'join':dict(domain='表格',name='数据连接',pick={'c':1})})
        self.audit = ['--transcripts',self.mapping]
        self.confirm = [*self.audit,'--verified-evidence',self.quotes,'--selection',self.select]

    def test_window_and_gate(self):
        self.setup_audit()
        a,b = self.review(*self.audit)['evidence_audit']
        self.assertEqual(a['lines'],[])
        self.assertEqual(b['lines'],['[60.0-63.1] 合并两表'])
        self.review(*self.audit,'--selection',self.select,code=3)
        self.write(self.quotes,quotes={b['key']:'窗口外'})
        self.review(*self.confirm,code=3)
        self.write(self.quotes,quotes={b['key']:'合并两表'})
        snap = self.snapshot()
        self.assertTrue(self.review(*self.confirm)['proposed_patch'])
        self.assertEqual(snap,self.snapshot())
        self.transcript.write_text('[60-64] 合并两表')
        self.review(*self.confirm,code=3)

    def test_changed_claim(self):
        self.setup_audit()
        key = self.review(*self.audit)['evidence_audit'][1]['key']
        self.write(self.quotes,quotes={key:'合并两表'})
        self.items[0]['evidence'][1]['point']='结论改变'
        self.write(self.ev/'c.json',note_id='c',source_id=self.sid,items=self.items)
        self.review(*self.confirm,code=3)

    def test_transcript_source_and_path(self):
        self.setup_audit()
        for sources in ({self.alt:'speech.txt'},{self.sid:'../speech.txt'}):
            self.write(self.mapping,sources=sources)
            self.review(*self.audit,code=3)
        self.review('--verified-evidence',self.mapping,code=3)

    def test_transcript_reused_between_parts(self):
        self.setup_audit()
        self.add('d', self.alt)
        self.write(self.mapping, sources={self.sid:'speech.txt', self.alt:'speech.txt'})
        self.review(*self.audit, code=3)
