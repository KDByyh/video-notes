"""Public note identity, front matter and read-only legacy inspection."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import re
import tempfile
from urllib.parse import parse_qs, urlsplit
import uuid

from public_source import public_url, public_title
import task

BV = r'BV[A-Za-z0-9]{10}'
YT = r'[A-Za-z0-9_-]{11}'
LOCAL = r'local:[0-9a-f]{64}'
KEY = rf'(?:{LOCAL}|bilibili:{BV}:p[1-9][0-9]*|youtube:{YT})'
ID = r'[A-Za-z0-9_-]{1,128}'


def locator(value):
    if not isinstance(value, str) or not value:
        raise ValueError('缺少公开来源')
    if re.fullmatch(LOCAL, value) or re.fullmatch(ID, value):
        return value
    return public_url(value)


def source_id(info):
    """Only trust recognized media identifiers. Cross-check redundant records."""
    value = info.get('url') or ''
    if not isinstance(value, str):
        raise ValueError('无效来源链接')
    key = info.get('source_id')
    if key is not None and not re.fullmatch(KEY, str(key)):
        raise ValueError('来源标识格式未知')
    derived = None
    if re.fullmatch(LOCAL, value):
        derived = value
    elif value.startswith(('https://', 'http://')):
        u = urlsplit(public_url(value))
        q = parse_qs(u.query)
        if u.hostname in ('bilibili.com','www.bilibili.com','m.bilibili.com'):
            match = re.fullmatch(rf'/video/({BV})/?', u.path)
            if match:
                bv = match[1]
                part = q.get('p', [str(1 if info.get('part') is None else info['part'])])[0]
                if (not re.fullmatch('[1-9][0-9]*', part)
                        or info.get('part') is not None and str(info['part']) != part
                        or info.get('bvid') and info['bvid'] != bv):
                    raise ValueError('BV 或分集冲突')
                derived = f'bilibili:{bv}:p{part}'
        elif u.hostname == 'youtu.be':
            if re.fullmatch(YT, u.path.strip('/')):
                derived = 'youtube:' + u.path.strip('/')
        elif u.hostname in ('youtube.com','www.youtube.com','m.youtube.com','music.youtube.com'):
            if u.path == '/watch' and 'v' in q:
                derived = 'youtube:' + q['v'][0]
            elif match := re.fullmatch(rf'/(?:shorts|embed)/({YT})/?', u.path):
                derived = 'youtube:' + match[1]
    elif not value and re.fullmatch(BV, info.get('bvid') or ''):
        return source_id(dict(info, url='https://www.bilibili.com/video/'+info['bvid']))
    if key and derived and key != derived:
        raise ValueError('来源标识冲突')
    return derived or key


def yaml_module():
    try:
        import yaml
    except ImportError:
        raise ValueError('处理 YAML 文件头需要安装 PyYAML>=6') from None
    return yaml


def split(text):
    text = text.removeprefix('\ufeff')
    opening = re.match(r'---[ \t]*\r?\n', text)
    if not opening:
        return {}, text
    end = re.compile(r'^(?:---|\.\.\.)[ \t]*(?:\r?\n|$)', re.M).search(text, opening.end())
    if not end or end.start() > 65536:
        raise ValueError('YAML 文件头未闭合或超过 65536 字符')
    yaml = yaml_module()

    class Loader(yaml.SafeLoader):
        def compose_node(self, parent, index):
            if self.check_event(yaml.AliasEvent):
                raise ValueError('文件头不支持 YAML 别名')
            return super().compose_node(parent, index)

        def construct_mapping(self, node, deep=False):
            data = super().construct_mapping(node, deep)
            if len(data) != len(node.value):
                raise ValueError('文件头有重复键')
            return data

    try:
        raw = text[opening.end():end.start()]
        fields = yaml.load(raw, Loader=Loader) if raw.strip() else {}
    except (yaml.YAMLError, RecursionError, OverflowError, ValueError, TypeError):
        raise ValueError('YAML 文件头无效，请检查类型、重复键或别名') from None
    if not isinstance(fields, dict) or not all(isinstance(k, str) for k in fields):
        raise ValueError('文件头应为字符串键的映射')
    return fields, text[end.end():]


def supported(fields):
    version = fields.get('schema_version', 1)
    return type(version) is int and version == 1


def stage(note, info, note_id, previous=None):
    if not re.fullmatch(ID, note_id):
        raise ValueError('笔记标识无效')
    original = note.read_bytes()
    fields, body = split(original.decode('utf8'))
    if not supported(fields):
        raise ValueError('不支持此文件头版本，保留原件')
    sid = source_id(info)
    if fields.get('source_id') not in (None, sid):
        raise ValueError('正文与来源冲突')
    if fields.get('note_id') not in (None, note_id, previous):
        raise ValueError('已有笔记请显式另建修订')
    if previous:
        if not re.fullmatch(ID, previous) or previous == note_id:
            raise ValueError('前版标识无效')
        fields['revision_of'] = previous
    elif fields.get('revision_of'):
        raise ValueError('缺少修订依据')
    fields.update(schema_version=1, note_id=note_id, source_id=sid)
    heading = re.search(r'^#\s+(.+)$', body, re.M)
    fields.setdefault('title', heading[1].strip() if heading else info.get('title', ''))
    if not isinstance(fields['title'], str) or not isinstance(fields.get('domain'), (str, type(None))):
        raise ValueError('标题和领域需要文本')
    if info.get('duration') is not None:
        fields['duration_seconds'] = info['duration']
    fields.setdefault('domain', None)
    for key in ('topics','concepts','prerequisites','tags'):
        values = fields.setdefault(key, [])
        if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
            raise ValueError(f'{key} 应为文本列表')
    for key in ('duration_seconds','reading_minutes'):
        n = fields.setdefault(key, None)
        if n is not None and (type(n) not in (int, float) or not 0 <= n < math.inf):
            raise ValueError(f'{key} 应为非负数或 null')
    header = yaml_module().safe_dump(fields, allow_unicode=True, sort_keys=False)
    result = '---\n' + header + '---\n' + body
    split(result)
    if result.encode() == original:
        return
    with tempfile.NamedTemporaryFile(dir=note.parent, delete=False) as tmp:
        tmp.write(result.encode())
    try:
        if note.read_bytes() != original:
            raise ValueError('暂存正文已变更')
        os.replace(tmp.name, note)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def record(path):
    if not task.safe(path).exists():
        return {}
    data = json.loads(path.read_text(encoding='utf8'))
    if not isinstance(data, dict):
        raise ValueError(f'{path.name} 格式错误')
    return data


def prior_mappings(library):
    """Only consider missing originals. Never assign by title or digest alone."""
    folder = task.safe(library/'.video-notes'/'mappings')
    candidates = {}
    if folder.exists():
        for path in folder.glob('*.json'):
            data = record(path)
            relative = data['path']
            if (not isinstance(relative,str) or Path(relative).anchor or '..' in Path(relative).parts
                    or hashlib.sha256(relative.encode()).hexdigest() != path.stem):
                raise ValueError('旧稿映射路径无效')
            if not task.safe(library/relative).exists():
                candidates.setdefault((data['sha256'],data['source_id']),set()).add(data['note_id'])
    return candidates


def inspect(note, library=None, confirm=None, *, prior=None, content=None):
    note = task.safe(note)
    if note.name != 'index.md' and not note.name.endswith('-视频总结.md'):
        raise ValueError('只支持 index.md 或 *-视频总结.md')
    if content is None:
        raw = note.read_bytes()
        fields, _ = split(raw.decode('utf8'))
    else:
        raw, fields = content
    if not supported(fields):
        return dict(status='unsupported')
    digest = hashlib.sha256(raw).hexdigest()
    info = record(note.parent/'source.json')
    pub = record(note.parent/'publication.json')
    if pub and (pub.get('note') != note.name or not isinstance(pub.get('files', {}), dict)
                or 'files' in pub and pub['files'].get(note.name) != digest):
        raise ValueError('旧稿与发布记录冲突')
    receipt = dict(url=pub.get('source'), source_id=pub.get('source_id'))
    if receipt['url'] == info.get('url'):
        receipt['part'] = info.get('part')
    sources = {source_id(info), source_id(receipt),
               source_id(dict(source_id=fields.get('source_id')))}
    ids = {fields.get('note_id'), pub.get('note_id')}
    if library:
        library = task.safe(library)
        relative = note.relative_to(library).as_posix()
        name = hashlib.sha256(relative.encode()).hexdigest()
        path = task.safe(library/'.video-notes'/'mappings'/(name+'.json'))
        saved = record(path)
        if saved:
            if saved.get('sha256') != digest or saved.get('path') != relative:
                raise ValueError('映射已过期，请复核原稿')
            sources.add(saved['source_id'])
            ids.add(saved['note_id'])
        elif ids == {None} and len(sources - {None}) == 1:
            known = next(iter(sources - {None}))
            if prior is None:
                prior = prior_mappings(library)
            ids.update(prior.get((digest,known),()))
    sources.discard(None)
    ids.discard(None)
    if len(sources) > 1 or len(ids) > 1:
        raise ValueError('来源或笔记标识冲突')
    sid = next(iter(sources), None)
    nid = next(iter(ids), None)
    if (nid is not None and not re.fullmatch(ID, nid)) or (sid is not None and not re.fullmatch(KEY, sid)):
        raise ValueError('标识无效')
    if confirm:
        if not library or not re.fullmatch(KEY, confirm) or sid and confirm != sid:
            raise ValueError('确认映射需要库目录和一致的来源标识')
        if not nid or not sid:
            path.parent.mkdir(parents=True, exist_ok=True)
            task.write(path, dict(path=relative, sha256=digest, source_id=confirm,
                                  note_id=nid or uuid.uuid4().hex))
            return inspect(note, library)
    return dict(status='ok' if sid and nid else 'pending', source_id=sid, note_id=nid)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='只读预览单篇。显式确认时只写库内映射。')
    parser.add_argument('note', type=task.cli_path)
    parser.add_argument('--library', type=task.cli_path)
    parser.add_argument('--confirm-source')
    args = parser.parse_args()
    try:
        print(json.dumps(inspect(args.note, args.library, args.confirm_source)))
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.exit(1, f'[FAIL] {exc}\n')
