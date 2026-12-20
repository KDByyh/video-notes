"""Build or compare an offline distribution against this trusted source tree."""
import argparse
import contextlib
import io
import json
from pathlib import Path
import re
import stat
import sys
import tempfile
import zipfile

import package

ROOT = Path(__file__).resolve().parent
PRIVATE = re.compile(r'/(?:home|Users|run/media)/[^/\s]+/|[A-Z]:[\\/]Users[\\/]|'
                     r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|'
                     r'github_pat_[A-Za-z0-9_]{30,}|ghp_[A-Za-z0-9]{30,}', re.I)


def review(name, data):
    """Flag selected private markers without echoing their values."""
    if name == 'examples/obsidian/Vault/Videos/check/images/counts.jpg':
        return
    text = data.decode('utf-8')
    if PRIVATE.search(text):
        raise ValueError(f'疑似本地路径或私有数据 {name}')
    if name == 'webhook/bili-notes.user.js' and re.findall(
            r'const\s+TOKEN\s*=\s*([^;]+);', text) != ["'__TOKEN__'"]:
        raise ValueError('用户脚本缺少唯一的令牌占位符')


def components():
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp)/'video-notes.zip'
        with contextlib.redirect_stdout(io.StringIO()):
            package.build(archive)
        with zipfile.ZipFile(archive) as inner:
            for name in package.FILES:
                review(name, inner.read(name))
            outer = {'INSTALL.md': inner.read('INSTALL.md'),
                     'manifest.json': inner.read('manifest.json')}
        outer['package.py'] = (ROOT/'package.py').read_bytes()
        review('package.py', outer['package.py'])
        outer['video-notes.zip'] = archive.read_bytes()
        outer['SHA256SUMS'] = ''.join(
            f'{package.digest(outer[n])}  {n}\n' for n in ('package.py', 'video-notes.zip')
        ).encode()
        return outer


def build(path):
    files = components()
    with zipfile.ZipFile(path, 'x') as outer:
        for name, data in sorted(files.items()):
            entry = zipfile.ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            outer.writestr(entry, data)


def audit(path, sha256=None):
    # No extraction or execution of supplied code. Compare to locally rebuilt bytes.
    expected = components()
    raw = path.read_bytes()
    digest = package.digest(raw)
    if sha256 is not None and digest != sha256:
        raise ValueError('外包 SHA256 不匹配')
    with zipfile.ZipFile(io.BytesIO(raw)) as outer:
        if sorted(outer.namelist()) != sorted(expected):
            raise ValueError('外包成员缺失、重复或多余')
        for entry in outer.infolist():
            name = entry.filename
            mode = stat.S_IFMT(entry.external_attr >> 16)
            if mode not in (0, stat.S_IFREG) or entry.file_size != len(expected[name]):
                raise ValueError(f'成员类型或大小异常 {name}')
            if outer.read(entry) != expected[name]:
                raise ValueError(f'与源码重建结果不符 {name}')
    return dict(version=package.VERSION, files=len(package.FILES),
                outer=digest, payload=package.digest(expected['video-notes.zip']),
                members={key: package.digest(value) for key, value in expected.items()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('audit', 'build'))
    parser.add_argument('zip', type=Path)
    parser.add_argument('--sha256', help='expected original ZIP digest for audit')
    args = parser.parse_args()
    if args.command == 'build' and args.sha256 is not None:
        parser.error('--sha256 only applies to audit')
    try:
        if args.command == 'build':
            build(args.zip)
        print(json.dumps(audit(args.zip, args.sha256), indent=2))
    except (ValueError, OSError, RuntimeError, zipfile.BadZipFile) as exc:
        sys.exit(str(exc))
