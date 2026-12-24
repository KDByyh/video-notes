"""Rebuildable local index. Only published Markdown and public metadata are inputs."""
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import tempfile
import unicodedata

import image_paths
import metadata
import queue_store
import relations
import task


class Conflict(ValueError):
    pass


class Missing(ValueError):
    pass


def videos_path(root, name):
    p = Path(name)
    if (p.anchor or not p.parts or any(part.startswith('.') for part in p.parts)
            or any(part.casefold() in ('images','learning') for part in p.parts)):
        raise Conflict('笔记目录必须为库内独立的公开子目录')
    return task.safe(root/p)


def init(root, videos='Videos'):
    root = task.safe(root)
    folder = videos_path(root, videos)
    state = task.safe(root/'.video-notes')
    config = task.safe(state/'config.json')
    task.safe(state/'mappings')
    if config.exists():
        raise Conflict('已配置知识库，请检查 config.json')
    if state.exists() and (not state.is_dir() or any(p.name != 'mappings' for p in state.iterdir())):
        raise Conflict('管理目录已有其他文件')
    for path in (folder, *folder.parents):
        if path.exists() and not path.is_dir():
            raise Conflict(f'路径冲突 {path}')
    folder.mkdir(parents=True, exist_ok=True)
    state.mkdir(mode=0o700, exist_ok=True)
    task.write(config, dict(version=1, videos=folder.relative_to(root).as_posix()))
    return dict(videos=folder.relative_to(root).as_posix())


def norm(value):
    return unicodedata.normalize('NFKC', value).casefold()


def chapters(body):
    lines = body.splitlines()
    start, title = 0, '正文'
    for i,line in enumerate(image_paths.prose(lines)):
        match = re.match(r'^#{1,6}\s+(.+)', line)
        if match:
            if any(s.strip() for s in lines[start:i]):
                yield title, '\n'.join(lines[start:i])
            start, title = i, match[1].strip()
    yield title, '\n'.join(lines[start:])


def strings(fields, name):
    values = fields.get(name) or []
    if isinstance(values, str):
        values = [values]
    if not isinstance(values, list) or not all(isinstance(v,str) for v in values):
        raise Conflict(f'{name} 应为文本或文本列表')
    return sorted(set(v.strip() for v in values if v.strip()))


def fingerprint(digest, sid, nid):
    return hashlib.sha256(json.dumps([digest, sid, nid]).encode()).hexdigest()


def article(lib, row, prior):
    note = task.safe(lib.root / row['path'])
    if not lib.accepts(note.parent) or not note.is_file():
        raise Conflict('找不到原稿，请更新索引')
    raw = note.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if fingerprint(digest, row['source_id'], row['note_id']) != row['fingerprint']:
        raise Conflict('原稿与索引不一致，请先运行 index')
    fields, _ = metadata.split(raw.decode('utf8'))
    identity = metadata.inspect(note, lib.root, prior=prior, content=(raw, fields))
    if (identity['status'] == 'unsupported' or identity['source_id'] != row['source_id']
            or identity['note_id'] != (None if row['provisional'] else row['note_id'])):
        raise Conflict('笔记标识已变更，请更新索引')
    return fields


def document(note, root, prior, old, rules):
    raw = note.read_bytes()
    fields, body = metadata.split(raw.decode('utf8'))
    identity = metadata.inspect(note, root, prior=prior, content=(raw,fields))
    if identity['status'] == 'unsupported':
        return None
    sid = identity['source_id']
    digest = hashlib.sha256(raw).hexdigest()
    # Provisional keys never authorize writing a mapping or claiming a source.
    nid = identity['note_id'] or 'draft-' + hashlib.sha256(
        ((sid or '')+digest).encode()).hexdigest()
    signature = fingerprint(digest, sid, nid)
    path = note.relative_to(root).as_posix()
    doc = dict(note_id=nid, source_id=sid, path=path, fingerprint=signature,
               provisional=not identity['note_id'])
    concepts = strings(fields,'concepts')
    taxonomy = rules.classify(doc, fields.get('domain'), strings(fields,'topics'), concepts)
    doc['taxonomy'] = json.dumps(taxonomy, ensure_ascii=False, sort_keys=True)
    # Retain only these header fields for the in-memory route scan, never index them.
    doc['route_fields'] = {k:fields[k] for k in ('prerequisites','status','favorite') if k in fields}
    if old.get(path) != (signature, doc['taxonomy']):
        sections = list(chapters(body))
        title = fields.get('title') or sections[0][0]
        if not isinstance(title,str):
            raise Conflict('标题应为文本')
        doc.update(title=title, sections=sections, concepts=concepts,
                   aliases=strings(fields,'aliases'), tags=strings(fields,'tags'))
    return doc


SCHEMA = """
PRAGMA user_version=2;
CREATE TABLE sources(source_id TEXT PRIMARY KEY);
CREATE TABLE notes(note_id TEXT PRIMARY KEY,source_id TEXT REFERENCES sources,
                   path TEXT UNIQUE,title TEXT,fingerprint TEXT,provisional INTEGER,labels TEXT,taxonomy TEXT);
CREATE INDEX by_source ON notes(source_id);
CREATE TABLE chapters(id INTEGER PRIMARY KEY,note_id TEXT REFERENCES notes ON DELETE CASCADE,
                      ordinal INTEGER,chapter TEXT,body TEXT,searchable TEXT);
CREATE INDEX by_note ON chapters(note_id,ordinal);
CREATE TABLE concepts(note_id TEXT REFERENCES notes ON DELETE CASCADE,concept TEXT,
                      PRIMARY KEY(note_id,concept));
CREATE INDEX by_concept ON concepts(concept);
CREATE TABLE aliases(note_id TEXT REFERENCES notes ON DELETE CASCADE,alias TEXT,
                     PRIMARY KEY(note_id,alias));
CREATE VIEW edges AS SELECT a.note_id origin,b.note_id target,a.concept
    FROM concepts a JOIN concepts b USING(concept) WHERE a.note_id<>b.note_id;
"""


def supports_fts(db):
    try:
        db.execute("CREATE VIRTUAL TABLE temp.probe USING fts5(v,tokenize='trigram')")
        db.execute("INSERT INTO temp.probe VALUES ('测试合并数据列')")
        return bool(db.execute("SELECT 1 FROM probe WHERE probe MATCH '合并数据'").fetchone())
    except sqlite3.OperationalError:
        return False
    finally:
        db.execute('DROP TABLE IF EXISTS temp.probe')


def has_fts(db):
    return bool(db.execute("SELECT 1 FROM sqlite_master WHERE name='terms'").fetchone())


def insert(db, doc, fts):
    if doc['source_id']:
        db.execute('INSERT OR IGNORE INTO sources VALUES (?)', (doc['source_id'],))
    info = json.loads(doc['taxonomy'])
    domain = info['domain']
    labels = [doc['title'], *doc['tags'], *doc['concepts'], *doc['aliases'],
              domain, *info['topics'], *info['unconfirmed']]
    for canonical, match in info['matches'].items():
        labels.extend([canonical, *match['aliases']])
    db.execute('''INSERT INTO notes VALUES (:note_id,:source_id,:path,:title,:fingerprint,
                  :provisional,:labels,:taxonomy)''',
               dict(doc, labels='\n'.join(dict.fromkeys(labels))))
    nid = doc['note_id']
    keys = info['matches'] if info['catalog'] else info['unconfirmed']
    db.executemany('INSERT INTO concepts VALUES (?,?)',
                   [(nid,json.dumps([domain,c],ensure_ascii=False)) for c in keys])
    db.executemany('INSERT INTO aliases VALUES (?,?)', [(nid,a) for a in doc['aliases']])
    for i,(chapter,body) in enumerate(doc['sections']):
        searchable = norm('\n'.join([*labels, body]) if i == 0 else body)
        row = db.execute('INSERT INTO chapters VALUES (NULL,?,?,?,?,?)',
                         (nid,i,chapter,body,searchable))
        if fts:
            db.execute('INSERT INTO terms(rowid,v) VALUES (?,?)',(row.lastrowid,searchable))


def validate(db, versions=(2,)):
    if db.execute('PRAGMA user_version').fetchone()[0] not in versions:
        raise sqlite3.DatabaseError('索引版本不符，请重建')
    if db.execute('PRAGMA quick_check').fetchone()[0] != 'ok' or db.execute('PRAGMA foreign_key_check').fetchone():
        raise sqlite3.DatabaseError('索引校验失败，请重建')


class Library:
    def __init__(self, root):
        self.root = task.safe(root)
        self.state = task.safe(self.root/'.video-notes')
        config = metadata.record(self.state/'config.json')
        if not config:
            raise Missing('缺少配置，请先 init')
        if config.get('version') != 1 or not isinstance(config.get('videos'),str):
            raise Conflict('配置版本或笔记目录无效')
        self.videos = videos_path(self.root, config['videos'])
        if not self.videos.is_dir():
            raise Conflict('笔记目录缺失，保留现有索引')
        self.path = task.safe(self.state/'index.sqlite')
        self.pending = task.safe(self.state/'rebuild.pending')
        if self.path.exists() and (not self.path.is_file() or self.path.stat().st_nlink != 1):
            raise Conflict('索引路径冲突，保留原件')

    def reader(self):
        if not self.path.is_file():
            raise Missing('缺少索引，请先 index 或 rebuild')
        db = sqlite3.connect(self.path.as_uri()+'?mode=ro&immutable=1', uri=True)
        db.row_factory = sqlite3.Row
        return closing(db)

    def accepts(self, folder):
        return folder.is_relative_to(self.videos) and all(
            not p.startswith('.') and p.casefold() not in ('images','learning')
            for p in folder.relative_to(self.videos).parts)

    def collect(self, old):
        prior = metadata.prior_mappings(self.root)
        rules = relations.Rules(self.state)
        docs, unsupported, errors = {}, [], []
        def fail(exc):
            raise exc
        for directory, dirs, names in os.walk(self.videos, onerror=fail):
            dirs[:] = sorted(d for d in dirs if self.accepts(Path(directory)/d))
            for d in dirs:
                task.safe(Path(directory)/d)
            for name in sorted(names):
                if name.startswith('.') or (name != 'index.md' and not name.endswith('-视频总结.md')):
                    continue
                note = task.safe(Path(directory)/name)
                path = note.relative_to(self.root).as_posix()
                try:
                    if not note.is_file():
                        raise Conflict('正文必须是普通文件')
                    doc = document(note, self.root, prior, old, rules)
                    if not doc:
                        unsupported.append(path)
                    elif doc['note_id'] in docs:
                        raise Conflict('重复标识，另见 '+docs[doc['note_id']]['path'])
                    else:
                        docs[doc['note_id']] = doc
                except (ValueError, KeyError, TypeError) as exc:
                    errors.append(f'{path} {exc}')
        return docs, unsupported, errors

    def scan(self, rebuild=False):
        old = {}
        fts = upgrade = False
        if self.path.exists() and not rebuild:
            with self.reader() as db:
                validate(db, versions=(1,2))
                fts = has_fts(db)
                upgrade = db.execute('PRAGMA user_version').fetchone()[0] == 1
                if upgrade:
                    old = {r['path']:None for r in db.execute('SELECT path FROM notes')}
                else:
                    old = {r['path']:(r['fingerprint'],r['taxonomy']) for r in
                           db.execute('SELECT path,fingerprint,taxonomy FROM notes')}
        docs, unsupported, errors = self.collect(old)
        new = {d['path']:(d['fingerprint'],d['taxonomy']) for d in docs.values()}
        report = dict(fts=fts, upgrade=upgrade, count=len(docs), added=sorted(new.keys()-old.keys()),
                      removed=sorted(old.keys()-new.keys()),
                      changed=sorted(p for p in old.keys() & new.keys() if old[p]!=new[p]),
                      unknown=[d['path'] for d in docs.values() if not d['source_id']],
                      provisional=[d['path'] for d in docs.values() if d['provisional']],
                      unsupported=unsupported, conflicts=errors, pending=self.pending.exists())
        return docs, report

    def update(self, rebuild=False, no_fts=False, published=None):
        task.safe(self.path.with_suffix('.lock'))
        with queue_store.locked(self.path):
            task.safe(self.path)
            task.safe(self.pending)
            if self.pending.exists() and metadata.record(self.pending) != {'rebuild':True}:
                raise Conflict('待重建标记冲突，保留原文件')
            if published:
                if not self.accepts(published.parent):
                    raise Conflict('发布目录不在配置的笔记目录中')
                if not self.pending.exists():
                    task.write(self.pending, dict(rebuild=True))
            if not rebuild and self.path.exists():
                with self.reader() as db:
                    if db.execute('PRAGMA user_version').fetchone()[0] == 1:
                        validate(db, versions=(1,))
                        rebuild = True
                    if has_fts(db) and not supports_fts(db):
                        rebuild, no_fts = True, True
            docs, report = self.scan(rebuild)
            if report['conflicts']:
                raise Conflict('，'.join(report['conflicts']))
            if published and not any(self.root/d['path'] == published for d in docs.values()):
                raise Conflict('发布稿未进入索引')
            if (not rebuild and self.path.exists() and
                    not any(report[k] for k in ('added','changed','removed'))):
                self.pending.unlink(missing_ok=True)
                return dict(report,pending=False)
            with tempfile.NamedTemporaryFile(dir=self.state,delete=False) as tmp:
                scratch = Path(tmp.name)
            try:
                with closing(sqlite3.connect(scratch)) as db:
                    db.execute('PRAGMA foreign_keys=ON')
                    if rebuild or not self.path.exists():
                        db.executescript(SCHEMA)
                        if not no_fts and supports_fts(db):
                            db.execute("CREATE VIRTUAL TABLE terms USING fts5(v,tokenize='trigram')")
                    else:
                        with self.reader() as old:
                            old.backup(db)
                    fts = has_fts(db)
                    for path in report['removed']+report['changed']:
                        if fts:
                            db.execute('''DELETE FROM terms WHERE rowid IN
                                (SELECT id FROM chapters JOIN notes USING(note_id) WHERE path=?)''',(path,))
                        db.execute('DELETE FROM notes WHERE path=?',(path,))
                    write = set(report['added']+report['changed'])
                    for doc in docs.values():
                        if doc['path'] in write:
                            insert(db,doc,fts)
                    db.execute('DELETE FROM sources WHERE NOT EXISTS (SELECT 1 FROM notes WHERE notes.source_id=sources.source_id)')
                    db.commit()
                    validate(db)
                    if db.execute('SELECT count(*) FROM notes').fetchone()[0] != len(docs):
                        raise Conflict('重建数量不符')
                os.replace(scratch,task.safe(self.path))
                self.pending.unlink(missing_ok=True)
                return dict(report, fts=fts,pending=False)
            finally:
                scratch.unlink(missing_ok=True)

    def query(self, op, value, chapter=None, limit=5, length=240, *, page_offset=None, per_note=False):
        if not value.strip() or not 1 <= limit <= 50 or not 1 <= length <= 4000:
            raise Conflict('需要查询词、1～50 条结果和 1～4000 字片段')
        sql = '''SELECT n.note_id,source_id,path,title,provisional,ordinal,chapter,body,labels,taxonomy,fingerprint
                 FROM notes n JOIN chapters c USING(note_id) WHERE '''
        params = []
        needle = ''
        with self.reader() as db:
            if db.execute('PRAGMA user_version').fetchone()[0] != 2:
                raise sqlite3.DatabaseError('索引版本不符，请重建')
            if op == 'search':
                needle = norm(value)
                selection = 'instr(searchable,?)>0'
                params.append(needle)
                if len(needle)>=3 and has_fts(db) and supports_fts(db):
                    selection += ' AND c.id IN (SELECT rowid FROM terms WHERE terms MATCH ?)'
                    params.append('"'+needle.replace('"','""')+'"')
                if per_note:
                    # Only ordinal zero can match metadata alone. Rank IDs before fetching bodies.
                    db.create_function('normalize_text',1,norm)
                    sql += f'''c.id IN (
                        SELECT id FROM (
                            SELECT c.id, row_number() OVER (
                                PARTITION BY c.note_id ORDER BY
                                CASE WHEN ordinal=0 THEN instr(normalize_text(body),?)=0 ELSE 0 END,
                                ordinal) AS position
                            FROM chapters c WHERE {selection}
                        ) WHERE position=1)'''
                    params.insert(0,needle)
                else:
                    sql += selection
            elif op == 'find-source':
                sid = resolve(value, local=True)
                matched_alias = None
                config = task.safe(self.state/'cards.json')
                if config.exists():
                    data = json.loads(config.read_bytes(), object_pairs_hook=relations.unique)
                    if not isinstance(data, dict):
                        raise Conflict('卡片配置无效')
                    if 'source_aliases' in data:
                        sources = {r[0] for r in db.execute('SELECT DISTINCT source_id FROM notes')}
                        aliases = relations.source_aliases(data, sources)
                        if sid in aliases:
                            matched_alias = aliases[sid]
                            sid = matched_alias['primary']
                sql += 'source_id=? AND ordinal=0'
                params.append(sid)
            elif op == 'show':
                sql += 'n.note_id=?'
                params.append(value)
                if chapter is not None:
                    sql += ' AND ordinal=?' if chapter.isdecimal() else ' AND chapter=?'
                    params.append(chapter)
            elif op == 'related':
                sql += 'ordinal=0 AND n.note_id IN (SELECT target FROM edges WHERE origin=?)'
                params.append(value)
            else:
                raise ValueError('未知查询')
            rows = db.execute(sql+' ORDER BY path,ordinal LIMIT ?', (*params,limit))
            if page_offset is not None:
                # A follow-up needs one verified chapter. Ambiguous rows are for selection only.
                rows = list(rows)
                if len(rows) == 1:
                    article(self, rows[0], None)
            results = [snippet(dict(row),needle,length,page_offset) for row in rows]
            if op == 'related' and results:
                info = db.execute('SELECT taxonomy FROM notes WHERE note_id=?',(value,)).fetchone()
                confirmed = json.loads(info[0])['catalog']
                for item in results:
                    shared = db.execute('SELECT concept FROM edges WHERE origin=? AND target=? ORDER BY concept',
                                        (value,item['note_id']))
                    item['shared'] = [dict(domain=d, name=c, confirmed=confirmed)
                                      for d,c in (json.loads(r[0]) for r in shared)]
        out = dict(results=results, pending=self.pending.exists())
        if not results:
            out['suggestion'] = '核对来源或缩短关键词，确认已更新索引'
        elif op == 'find-source':
            if matched_alias:
                out['matched_alias'] = matched_alias
            out['options'] = ['查看已有笔记','继续追问','另建修订']
        return out


def resolve(value, local=False):
    if re.fullmatch(metadata.KEY,value):
        return value
    if re.fullmatch(metadata.BV,value):
        value = 'https://www.bilibili.com/video/'+value
    if local and not value.startswith(('http://','https://')) and Path(value).is_file():
        from material import local_id
        return local_id(task.cli_path(value))
    sid = metadata.source_id(dict(url=value))
    if not sid:
        raise Conflict('来源待确认，请提供稳定标识或公开链接')
    return sid


def snippet(row, needle, length, page_offset=None):
    row.pop('fingerprint')
    row['domain'] = json.loads(row.pop('taxonomy'))['domain']
    body = row.pop('body')
    labels = row.pop('labels')
    pos = norm(body).find(needle)
    label_hit = pos < 0
    if label_hit:
        body = labels
        pos = max(0,norm(body).find(needle))
        times = []
    else:
        times = list(re.finditer(r'(?<![\d:])(?:\d+:)?\d{1,3}:[0-5]\d(?![\d:])',body))
    start = max(0,pos-min(60,length//4))
    if page_offset is not None:
        start = pos = page_offset
        row['next_offset'] = start+length if start+length < len(body) else None
        times = [m for m in times if start <= m.start() and m.end() <= start+length]
    row['offset'] = None if label_hit else start
    row['time'] = min(times,key=lambda m:abs(m.start()-pos))[0] if times else None
    row['snippet'] = body[start:start+length]
    row['provisional'] = bool(row['provisional'])
    return row
