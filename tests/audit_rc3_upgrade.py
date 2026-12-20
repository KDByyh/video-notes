"""Offline, opt-in rehearsal with the pinned RC1, RC2 and RC3 outer ZIPs."""
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import zipfile

from audit_rc2 import RC2, require, snapshot

PINS = {
    1: 'a1bcfcc8787a3a56abe67eed09269b7bf38e7ce3289c1777de5185ff14887f50',
    2: RC2,
    3: '345168550a8d65599889d244efabe646e5a6ae55b0f85e4741a09a7bc47bc313',
}


def unpack(path, version, dest):
    data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == PINS[version], f'wrong RC{version} archive')
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        archive.extractall(dest)
    sums = (dest/'SHA256SUMS').read_text().splitlines()
    hashes = {name: digest for digest, name in (line.split() for line in sums)}
    return dest/'package.py', 'install', dest/'video-notes.zip', hashes['video-notes.zip']


def rehearse(root, version, old, new):
    active = root/'skills/video-notes'
    active.parent.mkdir(parents=True)
    original, copy = root/'原库', root/'新版库'
    queue = root/'queue'
    env = dict(os.environ, VIDEO_NOTES_QUEUE_DIR=str(queue), PYTHONPATH='',
               PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1')

    def run(*args, code=0):
        result = subprocess.run([sys.executable, *args], cwd=root, env=env, timeout=60,
                                capture_output=True, encoding='utf8')
        require(result.returncode == code, result.stderr or str(args))
        return result.stdout

    def library(lib, *args):
        return json.loads(run(active/'scripts/library.py', '--library', lib, '--json', *args))

    def search(lib):
        hits = library(lib, 'search', 'A17')['results']
        require({row['note_id'] for row in hits} == {'check', 'join'}, 'search')

    def rows():
        return json.loads(run(active/'scripts/queue.py', 'list', '--all', '--json'))

    run(*old, active)
    (active/'本地手记.md').write_text('保留', encoding='utf8')
    library(original, 'init')
    example = active/'examples/obsidian'
    shutil.copytree(example/'Vault/Videos', original/'Videos', dirs_exist_ok=True)
    shutil.copy(example/'relations.json', original/'.video-notes')
    library(original, 'index')
    search(original)
    library(original, 'progress', 'check', '--if-match', 'missing', '--status', 'reading',
            '--favorite', '--question', '如何核对？')
    progress = library(original, 'progress', 'check', '--private')
    run(active/'scripts/queue.py', 'add', 'https://www.bilibili.com/video/BV1234567890?p=2')
    pending = rows()
    require(len(pending) == 1 and pending[0]['status'] == 'pending', 'old queue')
    baseline, files = snapshot(original), snapshot(active)
    run(*new, active, code=1)
    require(snapshot(active) == files, 'overwrite')
    stage, backup = root/'stage', root/'backup'
    run(*new, stage)
    active.rename(backup)
    stage.rename(active)
    require('OK 4.0.0rc3' in run(new[0], 'verify', active), 'upgrade')
    require(not (active/'本地手记.md').exists() and rows() == pending, 'mixed installation or queue')
    shutil.copytree(original, copy)
    library(copy, 'scan', '--dry-run')
    require(snapshot(copy) == baseline, 'preview changed library')
    library(copy, 'index')
    search(copy)
    require(library(copy, 'progress', 'check', '--private') == progress, 'progress')
    library(copy, 'progress', 'join', '--if-match', 'missing', '--comment', '新版批注')
    run(active/'scripts/queue.py', 'add', 'https://www.bilibili.com/video/BV1234567890?p=3')
    updated = rows()
    require(len(updated) == 2 and updated[:1] == pending, 'queue append')
    saved = snapshot(copy), snapshot(queue)
    active.rename(root/'retired')
    backup.rename(active)
    require(f'OK 4.0.0rc{version}' in run(old[0], 'verify', active), 'rollback')
    require(snapshot(active) == files and snapshot(original) == baseline, 'original changed')
    search(original)
    require(library(original, 'progress', 'check', '--private') == progress, 'restore progress')
    require(rows() == updated and saved == (snapshot(copy), snapshot(queue)), 'new data lost')
    require(not (queue/'token.txt').exists() and not (queue/'hook.log').exists(), 'hook data')
    print(f'PASS RC{version} -> RC3 -> RC{version}: no overwrite, search, progress, queue, restore')


if __name__ == '__main__':
    if len(sys.argv) != 4:
        sys.exit('Expected RC1.zip RC2.zip RC3.zip')
    with tempfile.TemporaryDirectory(prefix='升级 回退 ') as temp:
        base = Path(temp).resolve()
        installers = {i: unpack(Path(sys.argv[i]), i, base/str(i)) for i in PINS}
        for i in (1, 2):
            rehearse(base/f'from-{i}', i, installers[i], installers[3])
