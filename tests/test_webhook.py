"""Run the HTTP handler in memory. No listener or user queue needed."""
import http.client
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from webhook import hook_server as hook

ROOT = Path(__file__).resolve().parents[1]
SITE = 'https://www.bilibili.com'


class Webhook(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='私有 队列 ')
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.queue = self.root/'queue.jsonl'
        self.token = self.root/'token.txt'
        isolated = patch.multiple(hook, DATA=tmp.name, QUEUE=str(self.queue),
                                  TOKEN_FILE=str(self.token), LOG=str(self.root/'hook.log'))
        isolated.start()
        self.addCleanup(isolated.stop)
        self.key = hook.token()

    def request(self, method='POST', path='/hook', origins=(), keys=(), length=None, extra=()):
        body = b'{"url":"https://example.org/video"}' if method == 'POST' else b''
        headers = [f'{method} {path} HTTP/1.0', f'Content-Length: {len(body) if length is None else length}']
        headers.extend(extra)
        headers.extend('Origin: '+v for v in origins)
        headers.extend('X-Token: '+v for v in keys)
        if method == 'OPTIONS':
            headers.append('Access-Control-Request-Method: POST')
        sock = Mock()
        sock.makefile.return_value = io.BytesIO(('\r\n'.join(headers)+'\r\n\r\n').encode()+body)
        wire = io.BytesIO()
        sock.sendall.side_effect = wire.write
        with patch.object(hook, 'log'):
            hook.Handler(sock, ('127.0.0.1', 1), None)
        wire.seek(0)
        sock.makefile.return_value = wire
        response = http.client.HTTPResponse(sock)
        response.begin()
        return response, response.read()

    def test_health_only_liveness(self):
        self.queue.write_bytes(b'{"status":"pending"}\n')
        response, body = self.request('GET', '/health')
        self.assertEqual(response.status, 200)
        self.assertEqual(json.loads(body), {'ok': True})
        self.assertEqual(response.getheader('Cache-Control'), 'no-store')

    def test_exact_origins_and_preflight(self):
        for site in (SITE, 'https://bilibili.com'):
            for method, code in [('OPTIONS',204), ('POST',200)]:
                response, _ = self.request(method, origins=[site], keys=[self.key] if code == 200 else [])
                self.assertEqual(response.status, code)
                self.assertEqual(response.getheader('Access-Control-Allow-Origin'), site)
                self.assertEqual(response.getheader('Vary'), 'Origin')
        self.assertEqual(len(self.queue.read_bytes().splitlines()), 2)
        self.assertEqual(self.request('OPTIONS', '/other', origins=[SITE])[0].status, 404)

    def test_other_or_ambiguous_origin_rejected_before_write(self):
        for origins in ([SITE+'.invalid'], [SITE+':8443'], ['null'], [''], [SITE,SITE], ['http://bilibili.com']):
            for method, path in [('GET','/health'), ('OPTIONS','/hook'), ('POST','/hook')]:
                with self.subTest(origins=origins, method=method):
                    response, _ = self.request(method, path, origins, [self.key])
                    self.assertEqual(response.status, 403)
                    self.assertIsNone(response.getheader('Access-Control-Allow-Origin'))
        self.assertFalse(self.queue.exists())

    def test_no_origin_still_requires_one_token(self):
        for keys in ([], [''], ['incorrect'], [self.key, self.key]):
            self.assertEqual(self.request(keys=keys)[0].status, 403)
        self.assertEqual(self.request(origins=[SITE])[0].status, 403)
        self.assertFalse(self.queue.exists())
        response, _ = self.request(keys=[self.key])
        self.assertEqual(response.status, 200)
        self.assertIsNone(response.getheader('Access-Control-Allow-Origin'))

    def test_blank_token_file_never_authorizes(self):
        self.token.write_bytes(b'\n')
        self.assertNotEqual(self.request()[0].status, 200)
        self.assertFalse(self.queue.exists())

    def test_invalid_body_size_is_private(self):
        for length in ('local-private', -1, 0, 65537, 500):
            response, body = self.request(keys=[self.key], length=length)
            self.assertEqual(response.status, 400)
            self.assertNotIn(b'local-private', body)
        self.assertFalse(self.queue.exists())

    def test_ambiguous_framing_never_enqueues(self):
        for header in ('Content-Length: 1', 'Transfer-Encoding: chunked'):
            response, _ = self.request(keys=[self.key], extra=[header])
            self.assertEqual(response.status, 400)
        self.assertFalse(self.queue.exists())

    def test_existing_token_reused_and_rotation_takes_effect(self):
        replacement = 'ab' * 16
        self.token.write_text(replacement + '\n', encoding='ascii')
        self.assertEqual(self.request(keys=[self.key])[0].status, 403)
        self.assertFalse(self.queue.exists())
        self.assertEqual(self.request(keys=[replacement])[0].status, 200)
        self.assertEqual(self.token.read_text(encoding='ascii'), replacement + '\n')

    def test_storage_error_is_private(self):
        with patch.object(hook.store, 'enqueue', side_effect=OSError(str(self.queue))):
            response, body = self.request(keys=[self.key])
        self.assertEqual(response.status, 500)
        self.assertNotIn(str(self.root), body.decode())

    def test_foreground_launcher(self):
        script = (ROOT/'webhook/start-hook.bat').read_text(encoding='utf8').lower()
        for text in ('taskkill', 'pythonw', 'start "', 'schtasks', 'timeout', 'curl '):
            self.assertNotIn(text, script)
        self.assertIn('ctrl+c', script)
        self.assertIn('"%~dp0hook_server.py"', script)
