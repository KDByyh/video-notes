"""Private per-note Markdown records. No writes to articles, the queue or SQLite."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile

from library_index import Conflict, fingerprint
import metadata
import queue_store
import task


STATES = ('unread', 'reading', 'done')


def timestamp(value):
    try:
        if isinstance(value, str):
            if value.endswith('Z'):
                value = value[:-1] + '+00:00'
            value = datetime.fromisoformat(value)
        if not isinstance(value, datetime) or value.tzinfo is None:
            raise ValueError
        return value.astimezone(timezone.utc).isoformat()
    except (ValueError, OverflowError):
        raise Conflict('最近阅读时间需要含时区的 ISO 8601 日期时间') from None


def article(lib, row, prior):
    note = task.safe(lib.root / row['path'])
    if not lib.accepts(note.parent) or not note.is_file():
        raise Conflict('找不到原稿，请更新索引')
    raw = note.read_bytes()
    if fingerprint(token(raw), row['source_id'], row['note_id']) != row['fingerprint']:
        raise Conflict('原稿与索引不一致，请先运行 index')
    fields, _ = metadata.split(raw.decode('utf8'))
    identity = metadata.inspect(note, lib.root, prior=prior, content=(raw, fields))
    if (identity['status'] == 'unsupported' or identity['source_id'] != row['source_id']
            or identity['note_id'] != (None if row['provisional'] else row['note_id'])):
        raise Conflict('笔记标识已变更，请更新索引')
    return fields


def read_bytes(path):
    task.safe(path)
    if not path.exists():
        return None
    if not path.is_file() or path.stat().st_nlink != 1:
        raise Conflict('学习记录必须是独立文件')
    return path.read_bytes()


def token(raw):
    return 'missing' if raw is None else hashlib.sha256(raw).hexdigest()


def decode(raw, row, legacy):
    nid = row['note_id']
    fields, body = {}, ''
    if raw is not None:
        fields, body = metadata.split(raw.decode('utf8'))
        if not metadata.supported(fields) or fields.get('note_id') != nid:
            raise Conflict(f'{nid} 学习记录版本或标识不符，保留原件')
    if fields.get('source_id') not in (None, row['source_id']):
        raise Conflict(f'{nid} 与学习记录来源不同，请核对标识')
    fields.update(note_id=nid, schema_version=1, source_id=row['source_id'])
    for key, default in [('status','unread'), ('favorite',False), ('last_read',None)]:
        fields.setdefault(key, legacy.get(key, default))
    if fields['status'] not in STATES or type(fields['favorite']) is not bool:
        raise Conflict(f'{nid} 阅读状态或收藏值无效')
    if fields['last_read'] is not None:
        fields['last_read'] = timestamp(fields['last_read'])
    questions = fields.setdefault('questions', [])
    if not isinstance(questions, list) or any(
            not isinstance(q,dict) or not isinstance(q.get('text'),str)
            or type(q.get('resolved')) is not bool for q in questions):
        raise Conflict(f'{nid} 问题记录无效')
    return fields, body


def summary(fields, raw):
    return dict(note_id=fields['note_id'], status=fields['status'], favorite=fields['favorite'],
                last_read=fields['last_read'], fingerprint=token(raw),
                open_questions=sum(not q['resolved'] for q in fields['questions']))


def edit(fields, body, args):
    if args.status is not None:
        fields['status'] = args.status
    if args.favorite is not None:
        fields['favorite'] = args.favorite
    if args.touch or args.last_read is not None:
        fields['last_read'] = timestamp(datetime.now(timezone.utc) if args.touch else args.last_read)
    if args.resolve is not None:
        if not 1 <= args.resolve <= len(fields['questions']):
            raise Conflict('问题序号不存在，请先查看 --private')
        fields['questions'][args.resolve-1]['resolved'] = True
    if args.question is not None:
        if not args.question.strip():
            raise Conflict('问题不能为空')
        fields['questions'].append(dict(text=args.question, resolved=False))
    if args.comment is not None:
        if not args.comment.strip():
            raise Conflict('批注不能为空')
        body += ('\n\n' if body else '') + '## 批注\n\n' + args.comment + '\n'
    header = metadata.yaml_module().safe_dump(fields, allow_unicode=True, sort_keys=False)
    return ('---\n'+header+'---\n'+body).encode('utf8')


def save(path, before, data):
    task.safe(path.parent).mkdir(mode=0o700, exist_ok=True)
    tmp = tempfile.NamedTemporaryFile(dir=task.safe(path.parent), delete=False)
    try:
        with tmp:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
        if read_bytes(path) != before:
            raise Conflict('学习记录已变化，请重新读取后再更新')
        if before is None:
            from publish import install
            try:
                install(tmp.name, path)
            except FileExistsError:
                raise Conflict('已有新记录，请重新读取后再更新') from None
        else:
            os.replace(tmp.name, path)
        if read_bytes(path) != data:
            raise Conflict('回读不一致，请检查学习记录')
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def progress(lib, args):
    nid = args.note_id
    if not re.fullmatch(metadata.ID, nid):
        raise Conflict('需要完整的 note_id')
    with lib.reader() as db:
        row = db.execute('SELECT * FROM notes WHERE note_id=?', (nid,)).fetchone()
    if row is None:
        raise Conflict('未找到该笔记，请核对 note_id 和索引')
    legacy = article(lib, row, None)
    writing = args.touch or any(v is not None for v in (
        args.status, args.favorite, args.last_read, args.comment, args.question, args.resolve))
    if writing and row['provisional']:
        raise Conflict('临时 ID 不能写入学习记录，请确认来源映射后更新索引')
    path = task.safe(lib.root/'Learning'/f'{nid}.md')
    if path.parent.exists() and not path.parent.is_dir():
        raise Conflict('Learning 已被其他文件占用')
    raw = None if row['provisional'] else read_bytes(path)
    if args.if_match is not None and token(raw) != args.if_match:
        raise Conflict('学习记录指纹已变化，请重新读取后再更新')
    fields, body = decode(raw, row, legacy)
    if writing:
        data = edit(fields, body, args)
        fields, body = decode(data, row, legacy)
        task.safe(lib.path.with_suffix('.lock'))
        with queue_store.locked(lib.path):
            article(lib, row, None)  # recheck identity after waiting for concurrent writers
            save(path, raw, data)
        raw = data
    result = summary(fields, raw)
    result['provisional'] = bool(row['provisional'])
    if args.private:
        result.update(body=body, questions=[dict(text=q['text'], resolved=q['resolved'])
                                            for q in fields['questions']])
    return result


def stats(lib, limit):
    if not 1 <= limit <= 50:
        raise Conflict('最近阅读数量需要在 1～50 之间')
    prior = metadata.prior_mappings(lib.root)
    statuses = dict.fromkeys(STATES, 0)
    domains = Counter()
    recent = []
    favorites = pending = 0
    with lib.reader() as db:
        for row in db.execute('SELECT * FROM notes ORDER BY note_id'):
            nid = row['note_id']
            legacy = article(lib, row, prior)
            domain = (json.loads(row['taxonomy'])['domain'] if 'taxonomy' in row.keys()
                      else legacy.get('domain')) or '未分类'
            if not isinstance(domain, str):
                raise Conflict(f'{nid} 领域应为文本')
            raw = None if row['provisional'] else read_bytes(lib.root/'Learning'/f'{nid}.md')
            fields, _ = decode(raw, row, legacy)
            domains[domain] += 1
            statuses[fields['status']] += 1
            favorites += fields['favorite']
            pending += sum(not q['resolved'] for q in fields['questions'])
            if fields['last_read']:
                recent.append(dict(note_id=nid, title=row['title'], last_read=fields['last_read']))
    recent.sort(key=lambda item:item['last_read'], reverse=True)
    return dict(count=sum(statuses.values()), statuses=statuses, domains=dict(domains),
                favorites=favorites, open_questions=pending, recent=recent[:limit])
