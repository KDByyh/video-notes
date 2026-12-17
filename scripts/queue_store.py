"""A stable sidecar lock protects each short read/modify/replace transaction."""
import contextlib
import json
import os
from pathlib import Path
import tempfile
import threading
import uuid

_mutex = threading.Lock()


def new_id():
    return 'q-' + uuid.uuid4().hex


@contextlib.contextmanager
def locked(path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with _mutex, path.with_suffix('.lock').open('a+b') as lock:
        if os.name == 'nt':
            import msvcrt
            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(lock, fcntl.LOCK_EX)
        yield  # closing the descriptor releases the OS lock


def read_rows(path):
    rows = []
    seen = set()
    with Path(path).open('rb') as f:
        for n, line in enumerate(f,1):
            if not line.strip():
                continue
            try:
                rec = json.loads(line.decode('utf8'))
                if (not isinstance(rec,dict) or not isinstance(rec.get('url'),str)
                        or not rec['url'] or not isinstance(rec.get('status'),str)):
                    raise ValueError('无效记录')
                key = rec.get('id')
                if key:
                    if not isinstance(key,str) or key in seen:
                        raise ValueError('无效或重复 ID')
                    seen.add(key)
            except ValueError as err:
                raise ValueError(f'队列第 {n} 行损坏，停止写入 {err}') from err
            rec['_line'] = n
            rows.append(rec)
    return rows


def replace(path, rows):
    path = Path(path)
    with tempfile.NamedTemporaryFile('w', encoding='utf8', dir=path.parent,
                                     delete=False, prefix='queue-') as f:
        tmp = Path(f.name)
        try:
            for rec in rows:
                clean = {k:v for k,v in rec.items() if k != '_line'}
                f.write(json.dumps(clean, ensure_ascii=False)+'\n')
            f.flush()
            os.fsync(f.fileno())
            f.close()
            os.replace(tmp,path)
        finally:
            f.close()
            tmp.unlink(missing_ok=True)


def enqueue(path, record):
    with locked(path):
        rows = read_rows(path) if Path(path).exists() else []
        replace(path, [*rows, record])
