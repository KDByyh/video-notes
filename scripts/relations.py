"""Domain-scoped concept names. Only explicit public rules authorize aliases."""
import json
import re

import metadata
import task


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f'relations.json 重复键 {key}')
        result[key] = value
    return result


def name(value):
    if not isinstance(value, str) or not value.strip() or not value.isprintable():
        raise ValueError('领域、专题、概念及别名需要非空单行文本')
    return value.strip()


def names(values):
    if not isinstance(values, list):
        raise ValueError('专题、概念及别名需要文本列表')
    return sorted(set(name(v) for v in values))


class Rules:
    def __init__(self, state):
        path = task.safe(state/'relations.json')
        self.enabled = path.exists()
        self.lookup = {}
        self.notes = {}
        if not self.enabled:
            return
        data = json.loads(path.read_text(encoding='utf8'), object_pairs_hook=unique)
        if (not isinstance(data, dict) or type(data.get('version')) is not int
                or data['version'] != 1 or set(data) - {'version','concepts','notes'}
                or not isinstance(data.get('concepts'), list)
                or not isinstance(data.get('notes', {}), dict)):
            raise ValueError('relations.json 需要 version 1、concepts 列表和可选 notes 对象')
        for entry in data['concepts']:
            if not isinstance(entry, dict) or set(entry) - {'domain','name','aliases'}:
                raise ValueError('概念规则只接受 domain、name 和 aliases')
            domain = name(entry.get('domain'))
            canonical = name(entry.get('name'))
            aliases = names(entry.get('aliases', []))
            for term in [canonical, *aliases]:
                if (domain, term) in self.lookup:
                    raise ValueError(f'概念或别名冲突 {domain} / {term}')
                self.lookup[domain, term] = (canonical, aliases)
        for nid, values in data.get('notes', {}).items():
            if (not re.fullmatch(metadata.ID, nid) or not isinstance(values, dict)
                    or set(values) - {'domain','topics','concepts'}):
                raise ValueError('笔记规则需要有效 ID 和 domain、topics 或 concepts')
            self.notes[nid] = {k: name(v) if k == 'domain' else names(v)
                               for k,v in values.items()}

    def classify(self, doc, domain, topics, concepts):
        override = self.notes.get(doc['note_id'], {})
        if override and doc['provisional']:
            raise ValueError('临时标识不能配置笔记规则，请先确认映射')
        domain = override.get('domain', domain)
        domain = name(domain) if domain else ''
        topics = override.get('topics', topics)
        terms = override.get('concepts', concepts)
        matched = {}
        unknown = []
        for term in terms:
            match = self.lookup.get((domain, term))
            if match is None:
                unknown.append(term)
                continue
            canonical, aliases = match
            node = matched.setdefault(canonical, dict(aliases=aliases, originals=[]))
            node['originals'].append(term)
        # Without a catalog keep the 2b same-name candidates within one domain.
        return dict(domain=domain, topics=topics, matches=matched, unconfirmed=unknown,
                    catalog=self.enabled)
