import json
import subprocess
import sys
import unittest
from test_publish import Publication


class Queue(unittest.TestCase):
    setUp = Publication.setUp
    tearDown = Publication.tearDown
    snapshot = Publication.snapshot
    cmd = Publication.cmd
    prepare = Publication.prepare
    prepare_images = Publication.prepare_images

    def check_incomplete(self, choice, kind):
        note, records = self.prepare_images(choice, kind)
        if choice == 'original':
            records['images/2.jpg']['review'] = 'pending'
        (note.parent/'images.json').write_text(json.dumps(records))
        self.cmd('queue.py','add','test')
        self.cmd('assemble-notes.sh','work',note.parent)
        receipt = json.loads((self.root/'out/publication.json').read_text())
        self.assertFalse(receipt['original_complete'])
        self.cmd('queue.py','done','1','--out','out',code=1)
        rows = json.loads(self.cmd('queue.py','list','--all','--json'))
        self.assertEqual(rows[0]['status'], 'pending')

    def test_pending_review(self):
        self.check_incomplete('original', 'explainer')

    def test_preview(self):
        self.check_incomplete('preview', 'tutorial')

    def start(self,*args):
        from test_files import S
        return subprocess.Popen([sys.executable,S/'queue.py',*args],env=self.env,
                                text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)

    def test_contention(self):
        for url in ['before','test','untouched']:
            self.cmd('queue.py','add',url)
        processes = [self.start('claim','2') for _ in range(2)]
        key = ''.join(p.communicate()[0] for p in processes).strip()
        self.assertEqual(sorted(p.returncode for p in processes),[0,1])
        self.env['VIDEO_NOTES_TASK_ID'] = key
        note = self.prepare('index.md')
        self.cmd('assemble-notes.sh','work',note.parent)
        self.cmd('queue.py','rm','1')
        processes = [self.start('done',key,'--out',self.root/'out')]
        processes.extend(self.start('add',f'extra{i}') for i in range(8))
        for p in processes:
            _,err=p.communicate()
            self.assertEqual(p.returncode,0,err)
        rows=json.loads(self.cmd('queue.py','list','--all','--json'))
        self.assertEqual(rows[0]['id'],key)
        self.assertEqual(rows[0]['status'],'done')
        self.assertEqual([r['status'] for r in rows[1:]],['pending']*9)
        self.assertEqual({r['url'] for r in rows[1:]},{'untouched',*(f'extra{i}' for i in range(8))})

    def test_corruption(self):
        self.cmd('queue.py','add','test')
        path=self.root/'queue/queue.jsonl'
        with path.open('ab') as f:
            f.write(b'{')
        before=path.read_bytes()
        p=self.start('migrate')
        self.assertIn('第 2 行',p.communicate()[1])
        self.assertEqual(p.returncode,1)
        self.assertEqual(path.read_bytes(),before)

    def test_private_query(self):
        raw = 'https://user:PRIVATE@www.bilibili.com/video/BV1LhjozjEqS/?p=2&v=PRIVATE&access=PRIVATE#PRIVATE'
        output = self.cmd('queue.py','add',raw,'--title',raw)
        self.assertNotIn('PRIVATE',output)
        data = self.cmd('queue.py','list','--json')
        self.assertNotIn('PRIVATE',data)
        self.assertEqual(json.loads(data)[0]['url'],'https://www.bilibili.com/video/BV1LhjozjEqS/?p=2')
        self.cmd('queue.py','add','https://example.org/?p=1&p=3',code=1)

    def test_hook(self):
        from test_files import S
        subprocess.run([sys.executable,'-c',"""
import io
from email.message import Message
import hook_server as h
h.ensure_data_dir()
req = object.__new__(h.Handler)
req.path = '/hook'
body = b'{"url":"https://example.org/video?p=3&key=PRIVATE"}'
req.headers = Message()
req.headers['X-Token'] = h.token()
req.headers['Content-Length'] = str(len(body))
req.rfile = io.BytesIO(body)
results = []
req._json = lambda code,data: results.append(code)
req.do_POST()
assert results == [200]
"""],cwd=S.parent/'webhook',env=self.env,check=True,capture_output=True)
        rows=json.loads(self.cmd('queue.py','list','--json'))
        self.assertEqual(rows[0]['status'],'pending')
        self.assertEqual(rows[0]['url'],'https://example.org/video?p=3')
        self.assertNotIn('PRIVATE',(self.root/'queue/hook.log').read_text())

del Publication
