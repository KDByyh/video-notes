"""Generate portable, independently verifiable Markdown pages outside publications."""
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import quote

from library_index import Conflict
from publish import install
import queue_store
import task


ROOT = Path('Navigation')
HOME = ROOT/'index.md'
GROUPS = {'Domains':'领域', 'Topics':'专题', 'Concepts':'概念'}
MARK = b'<!-- video-notes navigation v1 '


def text(value):
    # Metadata is display text, including when it contains Markdown or HTML.
    return re.sub(r'([\\`*_\[\]<>!#&|~])', r'\\\1', ' '.join(value.split()))


def link(page, target, title):
    relative = Path(os.path.relpath(target, page.parent)).as_posix()
    return f'[{text(title)}]({quote(relative, safe="/-._~")})'


def facet_path(group, domain, label):
    slug = re.sub(r'[^\w-]+', '-', label)[:32].strip('-') or 'page'
    digest = hashlib.sha256((domain+'\0'+label).encode()).hexdigest()[:16]
    return ROOT/group/f'{slug}-{digest}.md'


def encode(page, payload):
    digest = hashlib.sha256(page.as_posix().encode()+b'\0'+payload).hexdigest()
    return MARK + digest.encode() + b' -->\n' + payload


def managed(page, data):
    return data.startswith(MARK) and encode(page, data.partition(b'\n')[2]) == data


def render(lib):
    docs, scan = lib.scan()
    if any(scan[k] for k in ('added','changed','removed','conflicts','pending','upgrade')):
        raise Conflict('笔记、关系规则与索引不一致，请核对 scan 后先运行 index 或 rebuild')
    pages, members, labels = {}, defaultdict(list), {}
    pending = []
    with lib.reader() as db:
        rows = db.execute('''SELECT note_id,title,count(*) OVER (PARTITION BY title)
                             FROM notes ORDER BY title,note_id''')
        for nid, title, count in rows:
            if nid not in docs:
                raise Conflict('索引正在更新，请重新预览')
            doc = docs[nid]
            title = title.strip() or nid
            if count > 1:
                title += ' · '+nid
            doc['title'] = title
            info = json.loads(doc['taxonomy'])
            domain = info['domain']
            note = ROOT/'Notes'/(nid+'.md')
            original = Path(doc['path'])
            lines = [link(note, HOME, '知识导航'), '', '# '+text(title), '',
                     link(note, original, '打开原稿'), '']
            chapters = db.execute('SELECT chapter FROM chapters WHERE note_id=? AND ordinal>0 ORDER BY ordinal LIMIT 4', (nid,))
            headings = [text(r[0]) for r in chapters]
            if headings:
                lines += ['章节选读　'+' · '.join(headings), '']
            facets = [('Domains',domain)] if domain else []
            facets.extend(('Topics', t) for t in info['topics'])
            facets.extend(('Concepts', c) for c in info['matches'])
            for kind, label in facets:
                page = facet_path(kind, domain, label)
                labels[page] = (domain,label)
                match = info['matches'][label] if kind == 'Concepts' else {}
                members[page].append((title,note,original,match))
                lines.append(f"- {GROUPS[kind]}　{link(note,page,label)}")
            if info['unconfirmed']:
                pending.append(f"{nid}　{domain or '未分类'}　"+'、'.join(info['unconfirmed']))
            pages[note] = '\n'.join(lines).rstrip()+'\n'

    home = ['# 知识导航', '', f'共 {len(docs)} 篇笔记。', '']
    for kind, heading in GROUPS.items():
        group = sorted((p for p in members if p.parent.name == kind), key=labels.get)
        if not group:
            continue
        home += ['## '+heading,'']
        for page in group:
            domain, label = labels[page]
            title = f'{domain} / {label}' if domain and kind!='Domains' else label
            home.append(f'- {link(HOME,page,title)}（{len(members[page])} 篇）')
            lines = [link(page,HOME,'知识导航')]
            if domain and kind!='Domains':
                lines[0] += ' / '+link(page,facet_path('Domains',domain,domain),domain)
            lines += ['', '# '+text(label), '']
            if kind == 'Concepts':
                aliases = members[page][0][3]['aliases']
                if aliases:
                    lines += ['已确认别名　'+'、'.join(map(text,aliases)), '']
            for title,note,original,match in members[page]:
                entry = '- '+link(page,original,title)+' · '+link(page,note,'单篇导航')
                if match:
                    entry += '　原称 '+ '、'.join(map(text,match['originals']))
                lines.append(entry)
            pages[page] = '\n'.join(lines)+'\n'
        home.append('')
    if docs:
        home += ['## 全部笔记','']
        for nid,doc in docs.items():
            if 'title' not in doc:
                raise Conflict('索引正在更新，请重新预览')
            note = ROOT/'Notes'/(nid+'.md')
            home.append('- '+link(HOME,note,doc['title'])+' · '+link(HOME,Path(doc['path']),'原稿'))
    pages[HOME] = '\n'.join(home).rstrip()+'\n'
    return {page:encode(page,body.encode()) for page,body in pages.items()}, pending, docs


def current(path):
    task.safe(path)
    if not path.exists():
        return None
    if not path.is_file() or path.stat().st_nlink != 1:
        raise Conflict(f'导航路径不是独立文件 {path}')
    return path.read_bytes()


def replace(path, before, data):
    if data is None:
        if current(path) != before:
            raise Conflict(f'导航页已变更 {path}')
        path.unlink()
        return
    task.safe(path.parent).mkdir(parents=True,exist_ok=True)
    tmp = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
    try:
        with tmp:
            tmp.write(data)
        if current(path) != before:
            raise Conflict(f'导航页已变更 {path}')
        if before is None:
            install(tmp.name,path)
        else:
            os.replace(tmp.name,path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def plan(lib, apply):
    base = task.safe(lib.root/ROOT)
    if lib.videos.relative_to(lib.root).parts[0].casefold() == ROOT.name.casefold():
        raise Conflict('导航与公开笔记目录重叠')
    pages, pending, _ = render(lib)
    if len({p.as_posix().casefold() for p in pages}) != len(pages):
        raise Conflict('导航路径大小写冲突')
    existing = set()
    for folder in (base, *(base/k for k in [*GROUPS,'Notes'])):
        if task.safe(folder).exists():
            if not folder.is_dir():
                raise Conflict(f'目录冲突 {folder}')
            existing.update(p.relative_to(lib.root) for p in folder.glob('*.md'))
    report = dict(created=[], updated=[], removed=[], preserved=[], conflicts=[], unconfirmed=pending)
    changes = []
    for page in sorted(existing | pages.keys()):
        path = lib.root/page
        before, data = current(path), pages.get(page)
        if before == data:
            continue
        if before is not None and not managed(page,before):
            # A retained header proves the intended generated version is unchanged.
            if data is not None and before.partition(b'\n')[0] == data.partition(b'\n')[0]:
                report['preserved'].append(page.as_posix())
            elif data is not None or before.startswith(MARK):
                report['conflicts'].append(page.as_posix())
            continue
        action = 'created' if before is None else 'removed' if data is None else 'updated'
        report[action].append(page.as_posix())
        changes.append((path,before,data))
    if apply and not report['conflicts']:
        # Install new targets before replacing links and remove obsolete pages last.
        for change in sorted(changes, key=lambda c: (c[2] is None, c[1] is not None)):
            replace(*change)
    return report


def navigate(lib, apply):
    if not apply:
        return plan(lib, False)
    task.safe(lib.path.with_suffix('.lock'))
    with queue_store.locked(lib.path):
        return plan(lib, True)
