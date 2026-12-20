"""Opt-in offline probe for the original RC2 distribution, on the local OS."""
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import zipfile

RC2 = 'bfcfbb6eda60ad3321bd9abc33d60fbb831542733876eec10a846ed220709494'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def snapshot(root):
    return {p.relative_to(root): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob('*') if p.is_file()}


def check(archive, base, passed):
    data = archive.read_bytes()
    require(hashlib.sha256(data).hexdigest() == RC2, 'Unexpected RC2 ZIP digest')
    with zipfile.ZipFile(io.BytesIO(data)) as outer:
        outer.extractall(base)
    sums = (base/'SHA256SUMS').read_text(encoding='utf8').splitlines()
    hashes = {name: value for value, name in (line.split() for line in sums)}
    for name in ('package.py', 'video-notes.zip'):
        require(hashlib.sha256((base/name).read_bytes()).hexdigest() == hashes[name], name)
    passed.append('outer + installer + payload')
    work = base/'学员 工作区'
    work.mkdir()
    skill = base/'独立 安装'
    lib = work/'资料 é'
    env = dict(os.environ, VIDEO_NOTES_QUEUE_DIR=str(base/'queue'), PYTHONUTF8='1',
               PYTHONDONTWRITEBYTECODE='1')

    def run(*args, code=0):
        res = subprocess.run([sys.executable, *args], cwd=work, env=env, timeout=60,
                             capture_output=True, encoding='utf8')
        require(res.returncode == code, res.stderr or res.stdout or str(args))
        return res.stdout

    install = (base/'package.py', 'install', base/'video-notes.zip', hashes['video-notes.zip'], skill)
    run(*install)
    run(*install, code=1)
    require('OK 4.0.0rc2' in run(base/'package.py', 'verify', skill), 'version')
    require((base/'manifest.json').read_bytes() == (skill/'manifest.json').read_bytes(), 'manifest')
    passed.append('install + no overwrite + verify')

    def query(*args):
        return json.loads(run(skill/'scripts/library.py', '--library', lib, '--json', *args))

    query('init')
    example = skill/'examples/obsidian'
    shutil.copytree(example/'Vault/Videos', lib/'Videos', dirs_exist_ok=True)
    shutil.copy(example/'relations.json', lib/'.video-notes')
    original = work/'原库'
    shutil.copytree(lib, original)
    before = snapshot(original)
    require(len(query('scan', '--dry-run')['added']) == 2 and snapshot(lib) == before, 'preview')
    query('index')
    hits = query('search', 'A17')['results']
    require({row['note_id'] for row in hits} == {'check', 'join'}, 'search')
    passed.append('preview + index + search')
    vault = work/'既有 库'
    vault.mkdir()
    note = vault/'手记.md'
    note.write_bytes(b'mine')
    opts = ('obsidian', '--vault', vault, '--folder', '课程/公开')
    prior = snapshot(vault)
    token = query(*opts, '--dry-run')['token']
    require(snapshot(vault) == prior, 'vault preview')
    query(*opts, '--apply', token)
    exported = snapshot(vault)
    query(*opts, '--apply', query(*opts)['token'])
    require(snapshot(vault) == exported, 'repeat')
    token = query(*opts, '--detach')['token']
    require(exported == snapshot(vault), 'detach preview')
    query(*opts, '--detach', '--apply', token)
    remaining = snapshot(vault)
    exported.pop(Path('课程/公开/.video-notes-export.json'))
    require(remaining == exported
            and note.read_bytes() == b'mine' and (vault/'课程/公开/Videos/check/images/counts.jpg').is_file(),
            'detach')
    passed.append('vault preview + repeat + detach')
    lib.rename(work/'已迁移库')
    shutil.copytree(original, lib)
    require(snapshot(lib) == before == snapshot(original), 'restore')
    require(len(query('scan', '--dry-run')['added']) == 2, 'restore preview')
    run(base/'package.py', 'verify', skill)
    passed.append('restore + verify')


def main(archive):
    report = dict(system=platform.system(), release=platform.release(), machine=platform.machine(),
                  python=platform.python_version(), passed=[], ok=False, expected=RC2)
    try:
        with tempfile.TemporaryDirectory(prefix='RC2 复验 ') as temp:
            check(archive, Path(temp), report['passed'])
        report['ok'] = True
    except Exception as exc:
        report['error'] = str(exc)
    print(json.dumps(report, indent=2))
    return int(not report['ok'])


if __name__ == '__main__':
    sys.exit(main(Path(sys.argv[1])))
