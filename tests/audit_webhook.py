"""Opt-in RC3 loopback check. Run against a trusted, verified installation."""
import http.client
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile


def check(value, label):
    if not value:
        raise RuntimeError(label)


def audit(skill):
    with tempfile.TemporaryDirectory(prefix='hook 隔离 ') as temp:
        env = dict(os.environ, VIDEO_NOTES_QUEUE_DIR=temp, PYTHONDONTWRITEBYTECODE='1',
                   PYTHONUTF8='1', PYTHONPATH='')
        server = subprocess.Popen(
            [sys.executable, skill/'webhook/hook_server.py', '--port', '0'],
            cwd=temp, env=env, stdout=subprocess.PIPE, text=True, encoding='utf8')
        try:
            prefix = 'hook server on http://127.0.0.1:'
            line = server.stdout.readline().strip()
            check(prefix in line and temp not in line, 'startup')
            port = int(line.split(prefix)[1])
            key = (Path(temp)/'token.txt').read_text(encoding='utf8').strip()
            check(len(key) == 32, 'token initialization')

            def request(method, path, status, headers):
                conn = http.client.HTTPConnection('127.0.0.1', port, timeout=4)
                try:
                    body = json.dumps({'url':'https://www.bilibili.com/video/BV1234567890?p=9'})
                    conn.request(method, path, body if method == 'POST' else None, headers)
                    result = conn.getresponse()
                    data = result.read().decode()
                    check(result.status == status, f'{method} {path} HTTP {result.status}')
                    check(temp not in data and key not in data, 'private response')
                    return result.getheader('Access-Control-Allow-Origin'), json.loads(data or '{}')
                finally:
                    conn.close()

            site = 'https://www.bilibili.com'
            check(request('GET','/health',200,{}) == (None, {'ok': True}), 'health')
            check(request('OPTIONS','/hook',204,{'Origin':site,
                  'Access-Control-Request-Method':'POST'})[0] == site, 'preflight')
            check(request('POST','/hook',403,{'Origin':'https://example.org',
                  'X-Token':key})[0] is None, 'origin')
            request('POST','/hook',403,{'Origin':site})
            check(not (Path(temp)/'queue.jsonl').read_bytes(), 'unexpected queue change')
            print('PASS health, preflight, origin and token rejection')
            headers = {'Origin':site, 'X-Token':key, 'Content-Type':'application/json'}
            origin, result = request('POST','/hook',200,headers)
            check(origin == site and result['ok'], 'accepted origin')
            check(request('GET','/health',200,{}) == (None, {'ok': True}), 'health after enqueue')
            rows = json.loads(subprocess.check_output(
                [sys.executable, skill/'scripts/queue.py', 'list', '--json'], cwd=temp, env=env))
            check(len(rows) == 1 and rows[0]['status'] == 'pending', 'CLI')
            print('PASS authorized enqueue and CLI, one pending')
        finally:
            if server.poll() is None:
                server.send_signal(signal.SIGINT)
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()
                raise
            server.stdout.close()
        check(server.returncode == 0, 'shutdown')
        print('PASS foreground SIGINT shutdown')


if __name__ == '__main__':
    if os.name != 'posix':
        sys.exit('POSIX loopback check only')
    audit(Path(sys.argv[1]).resolve())
