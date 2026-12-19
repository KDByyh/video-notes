"""Private work directories, staged output and conservative cleanup."""
import json
import os
from pathlib import Path
import sys
import tempfile
import uuid


def safe(path):
    p = Path(path).absolute()
    if '..' in p.parts or any(q.is_symlink() for q in (p, *p.parents)):
        raise ValueError(f"路径越界或包含链接 {p}")
    return p


def cli_path(path):
    """Normalize explicit CLI paths without collapsing a symlink followed by .."""
    p = Path(path)
    current = Path(p.anchor) if p.is_absolute() else Path.cwd()
    for part in p.parts[1:] if p.is_absolute() else p.parts:
        if part == '..':
            if not current.is_dir():
                raise ValueError(f'路径中的目录不存在 {current}')
            current = current.parent
        else:
            current = current / part
            if current.is_symlink():
                raise ValueError(f'路径包含链接 {current}')
    return safe(current)


def identity(p):
    st = p.stat()
    return [st.st_dev, st.st_ino]


def fingerprint(p):
    st = p.stat()
    return [*identity(p), st.st_size, st.st_mtime_ns, st.st_ctime_ns]


def write(path, data):
    with safe(path).open('x', encoding='utf8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def init(w):
    task_id = os.environ.get('VIDEO_NOTES_TASK_ID') or uuid.uuid4().hex
    if not task_id.replace('-', '').isalnum():
        raise ValueError('非法任务 ID')
    if w.exists():
        raise ValueError("请使用新 WORK 目录")
    w.mkdir(mode=0o700, parents=True)
    (w/'readlog.txt').touch(exist_ok=False)
    write(w/'.task.json', dict(id=task_id, root=str(w), inode=identity(w)))


def read(w, name='.task.json'):
    data = json.loads(safe(w/name).read_text(encoding='utf8'))
    if data['root'] != str(w) or data['inode'] != identity(w):
        raise ValueError("任务目录已变更")
    return data


def stage(w, dest):
    data = read(w)
    if dest.exists() or dest.is_relative_to(w) or w.is_relative_to(dest):
        raise ValueError("目标已存在或重叠，请使用新目录")
    dest.parent.mkdir(parents=True, exist_ok=True)
    s = Path(tempfile.mkdtemp(prefix='.stage-', dir=dest.parent))
    write(w/f'.stage-{data["id"]}.json', dict(data, stage=str(s), dest=str(dest),
                                               stage_inode=identity(s), note_id=uuid.uuid4().hex))
    print(s)


def check(w, s):
    data = read(w)
    entry = read(w, f'.stage-{data["id"]}.json')
    if str(safe(s)) != entry['stage'] or identity(s) != entry['stage_inode']:
        raise ValueError("STAGE 不匹配")
    for p in s.rglob('*'):
        safe(p)
    return safe(entry['dest'])


def record(w, path, role, keep=True):
    data = read(w)
    p = safe(path)
    if not p.is_file():
        raise ValueError(f"不是文件 {p}")
    entry = dict(data, path=str(p.relative_to(w)), role=role, keep=keep,
                 file=fingerprint(p))
    write(w/f'.owned-{uuid.uuid4().hex}.json', entry)


def cleanup(w):
    data = read(w)
    entries = list(w.glob('.owned-*.json'))
    if not entries:
        print('[WARN] 无登记，保留所有文件', file=sys.stderr)
    for item in entries:
        try:
            e = read(w, item.name)
            p = safe(w/e['path'])
            p.relative_to(w)
            if e['id'] != data['id'] or e['keep'] is not False or not p.exists():
                continue
            if e['role'] not in ('download','probe','log') or fingerprint(p) != e['file']:
                raise ValueError(f'身份变化，保留 {p}')
            p.unlink()
        except (ValueError, KeyError, OSError, TypeError) as err:
            print('[WARN] 清理跳过', err, file=sys.stderr)


def prepare(w, s):
    dest = check(w, s)
    if dest.exists():
        raise ValueError('目标冲突')
    notes = [p for p in s.glob('*.md') if p.name == 'index.md' or p.name.endswith('-视频总结.md')]
    if len(notes) != 1:
        raise ValueError('需要唯一正文')
    for name in ('source.json','frames_index.txt','sheets_index.txt','plan.json'):
        src = safe(w/name)
        if src.is_file():
            dst = s/name
            content = src.read_bytes()
            if name == 'source.json':
                import metadata
                public = ('url','source_id','title','bvid','width','height','duration','frame_width','mode','fetched_at',
                          'requested_height','part','kind','start','levels','subtitle_source',
                          'choice','degradation','yt_dlp_version')
                info = json.loads(content)
                if not isinstance(info, dict) or not isinstance(info.get('title', ''), str):
                    raise ValueError('来源记录或标题无效')
                info['url'] = metadata.locator(info['url'])
                if 'title' in info:
                    info['title'] = metadata.public_title(info['title'])
                info['source_id'] = metadata.source_id(info)
                content = json.dumps({k:info[k] for k in public if k in info},
                                     ensure_ascii=False, indent=2).encode()
            if dst.exists() and dst.read_bytes() == content:
                continue
            with dst.open('xb') as out:
                out.write(content)
    return notes[0], dest


def main(op, work, *args):
    w = cli_path(work)
    if op == 'init':
        init(w)
    elif op == 'stage':
        stage(w, cli_path(args[0]))
    elif op == 'check':
        check(w, cli_path(args[0]))
    elif op == 'record':
        record(w, args[0], args[1], args[2] == '1')
    elif op == 'outputs':
        for name in ('frames','sheets'):
            for p in safe(w/name).glob('*.jpg'):
                record(w,p,name)
        for name in ('source.json','frames_index.txt','sheets_index.txt','frame_times.txt'):
            record(w,w/name,'index')
    elif op == 'cleanup':
        cleanup(w)
    elif op == 'prepare':
        prepare(w, cli_path(args[0]))
    else:
        raise ValueError(op)


if __name__ == '__main__':
    try:
        main(*sys.argv[1:])
    except (OSError, ValueError, KeyError, IndexError) as exc:
        sys.exit(f'[task] {exc}')
