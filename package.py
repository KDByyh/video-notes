"""Build from an explicit runtime list or install offline with Python 3.10+."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
import zipfile

VERSION = '4.0.0rc4.dev0'
FILES = """
INSTALL.md
requirements-core.txt
LICENSE
SKILL.md
examples/obsidian/Vault/Navigation/Concepts/唯一键-9a5aba2a7be46506.md
examples/obsidian/Vault/Videos/check/images/counts.jpg
examples/obsidian/Vault/Videos/check/查重-视频总结.md
examples/obsidian/Vault/Videos/join/核对行数-视频总结.md
examples/obsidian/relations.json
references/followup.md
references/glossary.md
references/handoff.md
references/library.md
references/obsidian.md
references/presets.md
references/production.md
references/quality.md
references/queue.md
references/speech.md
references/summary-template-explainer.md
references/summary-template-interview.md
references/summary-template-mathcode.md
references/summary-template-opinion.md
references/summary-template-tutorial.md
references/summary-template.md
references/synthesis.md
references/task-template.md
requirements-cuda.txt
requirements-download.txt
requirements.txt
scripts/assemble-notes.sh
scripts/batch_review.py
scripts/cards.py
scripts/check-notes.py
scripts/comparison.py
scripts/crop-zoom.sh
scripts/downloader.py
scripts/evidence.py
scripts/extract-stable.py
scripts/fetch-hd.sh
scripts/followup.py
scripts/frame_clock.py
scripts/glossary.py
scripts/handoff.py
scripts/image_paths.py
scripts/learning.py
scripts/library.py
scripts/library_index.py
scripts/material.py
scripts/merge-transcript.py
scripts/metadata.py
scripts/navigation.py
scripts/obsidian.py
scripts/pick-images.py
scripts/plan.py
scripts/public_source.py
scripts/publish.py
scripts/quality.py
scripts/queue.py
scripts/queue_store.py
scripts/refetch.py
scripts/refetch.sh
scripts/relations.py
scripts/runtime.sh
scripts/selftest.sh
scripts/speech_review.py
scripts/study_route.py
scripts/task.py
scripts/transcribe.py
scripts/verify-code.py
webhook/bili-notes.user.js
webhook/hook_server.py
webhook/start-hook.bat
""".splitlines()[1:]
MANIFEST = 'manifest.json'


def digest(data):
    return hashlib.sha256(data).hexdigest()


def runtime(root):
    for name in FILES:
        path = root/name
        if any(p.is_symlink() for p in (path, *path.parents) if p.is_relative_to(root)):
            raise ValueError(f'拒绝链接 {name}')
        if not path.is_file():
            raise ValueError(f'缺少文件 {name}')
        yield name, path.read_bytes()


def manifest(files):
    info = dict(version=VERSION, files={name: digest(data) for name, data in files})
    return (json.dumps(info, ensure_ascii=False, sort_keys=True, indent=2)+'\n').encode()


def build(path):
    files = dict(runtime(Path(__file__).resolve().parent))
    files[MANIFEST] = manifest(files.items())
    with zipfile.ZipFile(path, 'x') as archive:
        for name, data in sorted(files.items()):
            entry = zipfile.ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)
    print(digest(path.read_bytes()))


def verify(target):
    record = target/MANIFEST
    if record.is_symlink() or not record.is_file() or manifest(runtime(target)) != record.read_bytes():
        raise ValueError('版本、文件清单或摘要不一致')


def install(path, expected, target):
    with path.open('rb') as stream:
        if digest(stream.read()) != expected:
            raise ValueError('ZIP 摘要不一致')
        with zipfile.ZipFile(stream) as archive:
            names = [*FILES, MANIFEST]
            if sorted(archive.namelist()) != sorted(names):
                raise ValueError('安装包清单不一致')
            target.mkdir()
            try:
                for name in names:
                    dest = target/name
                    dest.parent.mkdir(exist_ok=True, parents=True)
                    with dest.open('xb') as out:
                        out.write(archive.read(name))
                verify(target)
            except BaseException:
                shutil.rmtree(target)
                raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('build').add_argument('archive', type=Path)
    commands.add_parser('verify').add_argument('target', type=Path)
    setup = commands.add_parser('install')
    setup.add_argument('archive', type=Path)
    setup.add_argument('sha256')
    setup.add_argument('target', type=Path)
    args = parser.parse_args()
    if args.command == 'build':
        build(args.archive)
    else:
        if args.command == 'install':
            install(args.archive, args.sha256, args.target)
        verify(args.target)
        print('OK', VERSION)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, zipfile.BadZipFile, RuntimeError) as error:
        sys.exit(str(error))
