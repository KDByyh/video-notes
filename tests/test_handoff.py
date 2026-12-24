import json
import sys
import tempfile
import unittest
from pathlib import Path

import test_batch_review
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import handoff
sys.path.pop(0)


class Native(unittest.TestCase):
    def setUp(self):
        case = test_batch_review.Batch()
        case.setUp()
        self.addCleanup(case.doCleanups)
        self.addCleanup(case.tearDown)
        case.setup_batch()
        self.case = case
        self.folder = case.folder/'c'
        for ev in case.items[0]['evidence']:
            ev['location'] = '讲述'
        case.items[1]['evidence'] = []

    def test_export_and_recheck(self):
        c = self.case
        before = c.snapshot()
        data = handoff.export(self.folder, dict(items=c.items))
        self.assertEqual(before, c.snapshot())
        self.assertEqual(data['source_id'], c.sid)
        p = c.ev/'c.json'
        p.write_text(json.dumps(data))
        self.assertEqual(c.review()['counts']['evidence'], 2)
        data['fingerprint'] = 'stale'
        p.write_text(json.dumps(data))
        c.review(code=3)

    def test_missing_duplicate_and_wrong_source(self):
        items = self.case.items
        for draft in [dict(items=items[:1]),dict(items=items*2),dict(items=items,source_id=self.case.alt)]:
            with self.assertRaises(ValueError):
                handoff.export(self.folder, draft)
        del items[1]['defer']
        with self.assertRaises(ValueError):
            handoff.export(self.folder, dict(items=items))

    def test_same_name_never_auto_merges(self):
        groups = [dict(domain='分析', existing_key=None, confirmed=False,
                       sources={'c':dict(terms=['联接','字段'])})]
        rules = handoff.relations.Rules(self.case.lib/'.video-notes')
        hints = handoff.batch_review.domain_hints(groups, rules, {('表格','数据连接'):'join'})
        self.assertEqual([r['key'] for r in hints], ['join'])
        self.assertIsNone(groups[0]['existing_key'])

    def test_relation_type_is_not_evidence(self):
        self.case.items[0]['evidence'][0]['type'] = '对比'
        with self.assertRaisesRegex(ValueError,'联接 的证据类别'):
            handoff.export(self.folder,dict(items=self.case.items))

    def test_invalid_time_or_changed_publication(self):
        self.case.items[0]['evidence'][0]['time'] = '02:00'
        with self.assertRaises(ValueError):
            handoff.export(self.folder, dict(items=self.case.items))
        (self.folder/'index.md').write_text('手改')
        with self.assertRaisesRegex(ValueError, '发布记录'):
            handoff.export(self.folder, dict(items=[]))


class Cost(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.run = dict(work='.', events=['run'])
        self.spec = dict(version=1, runs=[self.run], model='test', scope='draft')
        self.events = [dict(type='session', sessionId='private-session'),
                       dict(type='status',phase='step_start',turn=1,step=1),
                       dict(type='thinking',text='private',usage=dict(inputTokens=999)),
                       dict(type='status',phase='step_end',turn=1,step=1,
                            usage=dict(inputTokens=20,outputTokens=5,totalTokens=25,cacheReadTokens=10)),
                       dict(type='final', sessionId='private-session', reason=dict(kind='stop'))]
        (self.base/'source.json').write_text(json.dumps(dict(source_id='bilibili:BV1234567890:p2',duration=1800)))
        (self.base/'plan.json').write_text(json.dumps(dict(depth='quick',kind='tutorial')))
        (self.base/'readlog.txt').write_text('sheet 1\nframe 2\nframe 2\n')

    def report(self):
        (self.base/'run').write_text('\n'.join(map(json.dumps,self.events)))
        return handoff.report(self.spec, self.base)

    def test_count_step_once(self):
        result = self.report()
        self.assertEqual(result['per_hour']['totalTokens'],50)
        self.assertEqual(result['tokens']['cacheReadTokens'],10)
        self.assertIsNone(result['tokens']['reasoningTokens'])
        self.assertIsNone(result['runs'][0]['peak_context'])
        self.assertEqual(result['runs'][0]['reads']['frame'],2)
        self.assertNotIn('private',json.dumps(result))

    def test_partial_unknown(self):
        del self.events[3]['usage']
        self.assertEqual(self.report()['measured'],0)
        self.events.pop()
        self.assertFalse(self.report()['runs'][0]['attempts'][0]['final'])
        self.run['events'] = []
        self.assertIsNone(self.report()['tokens']['inputTokens'])

    def test_negative_or_duplicate(self):
        self.run['events'] *= 2
        with self.assertRaises(ValueError):
            self.report()
        self.run['events'].pop()
        self.events[3]['usage']['inputTokens'] = -1
        with self.assertRaises(ValueError):
            self.report()
        self.events[3]['usage']['inputTokens'] = 0
        self.events.insert(4,self.events[3])
        with self.assertRaises(ValueError):
            self.report()

    def test_capture_only_final_and_usage(self):
        self.events[-1].update(text=json.dumps(dict(items=[])))
        self.events[3]['usage']['extra'] = 'private-data'
        out = self.base/'capture'
        handoff.capture(out, map(json.dumps, self.events))
        self.assertEqual(handoff.read(out/'draft.json'), {'items':[]})
        log = (out/'events.jsonl').read_text()
        self.assertNotIn('thinking',log)
        self.assertNotIn('private-data',log)
        self.assertTrue(handoff.events(log.splitlines())[1]['complete'])
        with self.assertRaises(FileExistsError):
            handoff.capture(out, [])

    def test_capture_error_retains_cost_without_answer(self):
        self.events[-1].update(reason=dict(kind='error',error='private-message'),text='invalid')
        out = self.base/'error'
        with self.assertRaises(ValueError):
            handoff.capture(out, map(json.dumps, self.events))
        self.assertFalse((out/'draft.json').exists())
        log = (out/'events.jsonl').read_text()
        self.assertNotIn('private-message',log)
        self.assertEqual(handoff.events(log.splitlines())[1]['tokens']['totalTokens'],25)

    def test_weighted_batch_and_missing_total(self):
        other = self.base/'other'
        other.mkdir()
        for filename in ('plan.json','readlog.txt'):
            (other/filename).write_bytes((self.base/filename).read_bytes())
        (other/'source.json').write_text(json.dumps(dict(source_id='bilibili:BV1234567890:p1',duration=5400)))
        self.spec['runs'].append(dict(work='other',events=['second']))
        second = json.loads(json.dumps(self.events))
        second[0]['sessionId'] = second[-1]['sessionId'] = 'another'
        second[3]['usage'] = dict(inputTokens=80,outputTokens=5)
        (self.base/'second').write_text('\n'.join(map(json.dumps,second)))
        result = self.report()
        self.assertEqual(result['measured'],2)
        self.assertEqual(result['per_hour']['inputTokens'],50)
        self.assertIsNone(result['tokens']['totalTokens'])

    def test_recover_single_step_only(self):
        rows = [dict(type='session', version=4, id='test')]
        for i,kind in enumerate(('turn/start','step/start','request/context','assistant/message','step/end','turn/end')):
            rows.append(dict(type=kind,time=i*1000,data=dict(turn=1,step=1)))
        rows[3]['data'].update(provider='provider',model='model')
        rows[4]['data'].update(usage=self.events[3]['usage'],message=dict(content=[
            dict(type='reasoning',text='private'),dict(type='text',text='{"items":[]}')]))
        rows[6]['data'].update(reason=dict(kind='completed'))
        out = self.base/'recovered'
        for bad in [rows[:-1], rows+[rows[1]], rows+[dict(type='assistant/attempt')]]:
            with self.assertRaises(ValueError):
                handoff.recover(out, map(json.dumps,bad))
        handoff.recover(out, map(json.dumps,rows))
        self.assertEqual(handoff.read(out/'context.json')['elapsed_ms'],5000)
        self.assertNotIn('private', ''.join(p.read_text() for p in out.iterdir()))

    def test_bound_session_refuses_different_episode(self):
        self.events[-1]['text'] = '{"items":[]}'
        out = self.base/'bound'
        handoff.capture(out, map(json.dumps,self.events), 'bilibili:BV1234567890:p3')
        self.run['events'] = ['bound/events.jsonl']
        with self.assertRaisesRegex(ValueError,'来源不符'):
            self.report()
