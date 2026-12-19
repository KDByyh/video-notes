"""Validate the actual staged article and atomically install it once."""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import task
import metadata

HERE = Path(__file__).resolve().parent
RECORD = 'publication.json'


def install(stage, dest):
    if os.name == 'nt':
        os.rename(stage, dest)  # Windows rename refuses existing directories
        return
    libc = ctypes.CDLL(None, use_errno=True)
    if sys.platform == 'darwin':
        result = libc.renamex_np(os.fsencode(stage), os.fsencode(dest), 4)
    elif hasattr(libc, 'renameat2'):
        result = libc.renameat2(-100, os.fsencode(stage), -100, os.fsencode(dest), 1)
    else:
        raise OSError('系统不支持原子无覆盖发布')
    if result:
        err = ctypes.get_errno()
        raise OSError(err, os.strerror(err), str(dest))


def inventory(root):
    hashes = {}
    for p in root.rglob('*'):
        task.safe(p)
        if p.is_dir() and p == root/'images':
            continue
        name = p.relative_to(root).as_posix()
        if not p.is_file() or p.stat().st_nlink != 1:
            raise ValueError(f'不安全的文件 {name}')
        if name == RECORD:
            continue
        if not (name in ('source.json','images.json','frames_index.txt','sheets_index.txt','plan.json')
                or (p.parent == root/'images' and p.suffix == '.jpg')
                or (p.parent == root and p.suffix == '.md')):
            raise ValueError(f'非公开附件 {name}')
        hashes[name] = hashlib.sha256(p.read_bytes()).hexdigest()
    return hashes


def source(root):
    url = json.loads(task.safe(root/'source.json').read_text(encoding='utf8'))['url']
    if not isinstance(url,str) or not url.strip():
        raise ValueError('缺少来源')
    return url


def verify(root, url, task_id=None, require_complete=False):
    root = task.safe(root)
    data = json.loads(task.safe(root/RECORD).read_text(encoding='utf8'))
    files = inventory(root)
    if (not data['task_id'] or (task_id and data['task_id'] != task_id)
            or data['source'] != url or source(root) != url or data['files'] != files
            or [name for name in files if name.endswith('.md')] != [data['note']]
            or not (data['note']=='index.md' or data['note'].endswith('-视频总结.md'))):
        raise ValueError('发布记录、来源或文件内容冲突')
    if 'note_id' in data:
        identity = metadata.inspect(root/data['note'])
        if (identity.get('note_id') != data['note_id']
                or identity.get('source_id') != data['source_id']):
            raise ValueError('发布标识冲突')
    if require_complete:
        result = subprocess.run([sys.executable,HERE/'check-notes.py',root/data['note'],'--json'],
                                capture_output=True,text=True)
        if result.returncode or not json.loads(result.stdout)['quality']['original_complete']:
            raise ValueError("原目标未确认，预览或未核实的教程不能结单")
    return data


def publish(w, s, library=None):
    task_id = task.read(w)['id']
    entry = task.read(w, f'.stage-{task_id}.json')
    dest = task.safe(entry['dest'])
    if library and not library.accepts(dest):
        raise ValueError('目标不在知识库公开笔记目录')
    url = metadata.locator(source(w))
    if entry['stage'] != str(s):
        raise ValueError('STAGE 不匹配')
    if dest.exists():
        verify(dest, url, task_id)
        print('REUSED', dest)
        return dest
    note, dest = task.prepare(w,s)
    note_id = entry.get('note_id', task_id)
    info = metadata.record(s/'source.json')
    if not (s/RECORD).exists():
        if not note.is_file() or note.stat().st_nlink != 1:
            raise ValueError('暂存正文需要独立文件')
        previous = metadata.record(w/'.revision.json').get('note_id')
        metadata.stage(note, info, note_id, previous)
    files = inventory(s)
    for cmd in (['check-notes.py', note, '--work', w, '--budget-log', w/'readlog.txt'],
                ['verify-code.py', note, '--strict']):
        if cmd[0] == 'check-notes.py':
            check = subprocess.run([sys.executable, HERE/cmd[0], *cmd[1:], '--json'],
                                   stdout=subprocess.PIPE, text=True)
            print(check.stdout)
            check.check_returncode()
            quality = json.loads(check.stdout)['quality']
        else:
            subprocess.run([sys.executable, HERE/cmd[0], *cmd[1:]], check=True)
    if not (s/RECORD).exists():
        task.write(s/RECORD, dict(original_complete=quality["original_complete"], task_id=task_id,
                                  note_id=note_id, source_id=info['source_id'], source=url,
                                  note=note.name, files=files))
    verify(s, url, task_id)
    install(s,dest)
    print('PUBLISHED', dest)
    return dest


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('work')
    parser.add_argument('stage')
    parser.add_argument('--library')
    args = parser.parse_args()
    try:
        work, stage = map(task.cli_path, (args.work, args.stage))
        library = None
        if args.library:
            from library_index import Library
            library = Library(task.cli_path(args.library))
        dest = publish(work, stage, library)
    except (OSError, ValueError, TypeError, KeyError, subprocess.CalledProcessError) as err:
        sys.exit(f'[FAIL] {err}')
    if library:
        try:
            receipt = verify(dest, metadata.locator(source(work)), task.read(work)['id'])
            library.update(published=dest/receipt['note'])
            print('INDEXED', receipt['note'])
        except Exception as err:
            print('[WARN] 已发布，索引待重建，请单独运行 rebuild', err, file=sys.stderr)
    try:
        task.cleanup(work)
    except Exception as err:
        print('[WARN] 清理失败', err, file=sys.stderr)
