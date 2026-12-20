"""Run the release scenario against an installed skill. All sources are fictional."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

from PIL import Image, ImageDraw


def snapshot(folder):
    return {p.relative_to(folder): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in folder.rglob('*') if p.is_file()}


class Delivery(unittest.TestCase):
    def test_package(self):
        from test_package import install
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            install(root, root/'skill')
            self.scenario(root/'skill', root/'学员 工作区')

    def scenario(self, skill, base):
        base.mkdir()
        env = dict(os.environ, PYTHON=sys.executable, PYTHONPATH='', PYTHONDONTWRITEBYTECODE='1',
                   VIDEO_NOTES_QUEUE_DIR=str(base/'queue'), VIDEO_NOTES_YTDLP='/missing')
        env.pop('VIDEO_NOTES_TASK_ID', None)
        lib = base/'库'

        def cmd(script, *args, code=0):
            interpreter = 'bash' if script.endswith('.sh') else sys.executable
            r = subprocess.run([interpreter, skill/'scripts'/script, *args], cwd=base, env=env,
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, code, (script, args, r.stdout, r.stderr))
            return r.stdout.strip()

        def query(*args):
            return json.loads(cmd('library.py', '--library', lib, '--json', *args))

        def queue():
            return json.loads(cmd('queue.py', 'list', '--all', '--json'))

        query('init')
        (lib/'.video-notes/relations.json').write_text(json.dumps(dict(
            version=1, concepts=[dict(domain='数据', name='去重', aliases=['删除重复项'])])))
        query('index')
        for i in range(1, 31):
            cmd('queue.py', 'add', f'https://www.bilibili.com/video/BV1234567890?p={i}')
        before = queue()
        self.assertEqual(len(before), 30)
        (base/'before.json').write_text(json.dumps(before))
        selected = [1, 14, 28]
        ids = []
        cases = [
            ('tutorial', '按编号去重，保留第一行，3 行变为 2 行。', 'Keep first: A A B -> A B'),
            ('interview', '讲者建议按编号去重时保留最后一行。', ''),
            ('math-code', '编号去重后有 2 个不同值。', 'len(set([1, 1, 2])) == 2')]
        for ix, (kind, claim, label) in zip(selected, cases):
            start = time.monotonic()
            row = before[ix]
            key = cmd('queue.py', 'claim', row['id'], '--library', lib)
            self.assertEqual(key, row['id'])
            env['VIDEO_NOTES_TASK_ID'] = key
            work = base/kind
            dest = lib/'Videos'/kind
            cmd('task.py', 'init', work)
            (work/'source.json').write_text(json.dumps(dict(url=row['url'], width=1920, height=1080)))
            opts = ['--reason', '单步示例'] if label else ['--zero']
            (work/'plan.json').write_text(cmd('plan.py', 'quick', kind, *opts))
            stage = Path(cmd('task.py', 'stage', work, dest))
            body = ('---\ndomain: 数据\nconcepts: [去重]\n---\n# 编号核对 '+kind+
                    '\n## 操作\n00:01 '+claim+'\n')
            if label:
                ref = 'images/a.jpg'
                image = stage/ref
                image.parent.mkdir(exist_ok=True)
                frame = Image.new('RGB', (1920,1080), 'white')
                ImageDraw.Draw(frame).text((50,100), label, fill='black')
                frame.save(image)
                record = dict(native=[1920,1080], output=[1920,1080], seconds=1, upscaled=False,
                              sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
                              review='verified', step='核对编号', evidence=label)
                (stage/'images.json').write_text(json.dumps({ref: record}))
                body += '![](images/a.jpg)\n*00:01 核对编号（1080P）*\n'
            if kind == 'math-code':
                body += '```python\n'+label+'\n```\n'
            body += '## 边界\n未说明空值如何处理。\n## 追问\n保留规则会影响哪些字段？\n'
            (stage/'index.md').write_text(body)
            publish = ('assemble-notes.sh', work, stage, '--library', lib)
            self.assertIn('PUBLISHED', cmd(*publish))
            self.assertIn('REUSED', cmd(*publish))
            cmd('queue.py', 'done', key, '--out', dest)
            nid = json.loads((dest/'publication.json').read_text())['note_id']
            ids.append(nid)
            self.assertEqual([x['note_id'] for x in query('find-source', row['url'])['results']], [nid])
            query('progress', nid, '--favorite', '--status', 'reading', '--comment', '手写记录')
            print(kind, nid, round(time.monotonic()-start, 3), 's')
        after = queue()
        self.assertEqual(len(after), 30)
        for i, row in enumerate(after):
            if i in selected:
                self.assertEqual(row['status'], 'done')
            else:
                self.assertEqual(row, before[i])
        env.pop('VIDEO_NOTES_TASK_ID')
        moved = base/'搬迁后'
        lib.rename(moved)
        lib = moved
        for picture in (lib/"Videos").rglob("*.jpg"):
            with Image.open(picture) as image:
                image.verify()
        original = snapshot(lib/'Videos'), snapshot(lib/'Learning')
        hits = query('search', '去重', '--per-note')['results']
        self.assertEqual({r['note_id'] for r in hits}, set(ids))
        query('rebuild')
        self.assertEqual(hits, query('search', '去重', '--per-note')['results'])
        self.assertEqual(original, (snapshot(lib/'Videos'), snapshot(lib/'Learning')))
        archive = base/'private.jsonl'
        archive.write_text(json.dumps(dict(source=before[14]['url'], kind='asr', start=1, end=2,
                                          raw=cases[1][1], text=cases[1][1]))+'\n')
        follow = ('followup', ids[1], '--chapter', '1')
        self.assertEqual(query(*follow)['status'], 'not_requested')
        self.assertEqual(query(*follow, '--archive', archive, '--range','1','2')['status'], 'available')
        picks = [v for nid in ids for v in ('--pick', nid, '1', '0')]
        compare = query('compare', *picks, '--point','共同点','1,2,3','按编号去重',
                        '--point','冲突','1,2','保留首行与保留末行不同')
        self.assertEqual(compare['sections']['冲突'][0]['refs'], [1,2])
        route = query('route')
        self.assertEqual({r['note_id'] for r in route['steps']}, set(ids))
        (base/'results.json').write_text(json.dumps(dict(compare=compare, route=route), ensure_ascii=False))
        for name in ['新库','已有库']:
            vault = base/name
            vault.mkdir()
            if name == '已有库':
                (vault/'.obsidian').mkdir()
                (vault/'.obsidian/graph.json').write_text('{}')
                (vault/'其他.md').write_text('私人')
            old = snapshot(vault)
            export = ('obsidian','--vault',vault,'--folder','公开')
            for opts in [(), ('--detach',)]:
                query(*export, *opts, '--apply', query(*export, *opts)['token'])
            self.assertLessEqual(old.items(), snapshot(vault).items())
            self.assertTrue(list((vault/'公开/Navigation/Concepts').glob('*.md')))
            self.assertEqual(len(list(vault.rglob('*.jpg'))), 2)
        lib.rename(base/'库')
        note = dest/'index.md'
        pristine = note.read_bytes()
        note.write_text('手改')
        cmd(*publish, code=1)
        self.assertEqual(note.read_text(), '手改')
        note.write_bytes(pristine)
        self.assertEqual(original, (snapshot(base/"库/Videos"), snapshot(base/"库/Learning")))


if __name__ == '__main__':
    Delivery().scenario(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
