"""Read-only review of published notes and separately supplied evidence."""
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re

import cards
import image_paths
import library_index as index
import metadata
import navigation
import publish
import relations
from relations import name
import task


def load(path):
    raw = navigation.current(task.safe(path))
    if raw is None:
        raise ValueError(f'缺少文件 {path.name}')
    value = json.loads(raw, object_pairs_hook=relations.unique)
    if not isinstance(value, dict) or type(value.get('version')) is not int or value['version'] != 1:
        raise ValueError(f'{path.name} 需要 version 1')
    return value


def safe_title(title, used):
    stem = re.sub(r'[\\/:*?"<>|#\[\]^\x00-\x1f]', ' ', title)
    stem = ' '.join(stem.split()).strip('. ') or '视频笔记'
    stem = stem[:64].rstrip(' .')
    if re.fullmatch(r'(?i:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?', stem):
        stem = '视频 '+stem
    result = stem
    suffix = 2
    while result.casefold() in used:
        result = f'{stem} · {suffix}'
        suffix += 1
    used.add(result.casefold())
    return cards.label(result)


def published(folder, root, rules):
    pub = json.loads(navigation.current(task.safe(folder/'publication.json')) or b'{}',
                     object_pairs_hook=relations.unique)
    if (not isinstance(pub, dict) or pub.get('original_complete') is not True
            or not isinstance(pub.get('files'), dict) or not isinstance(pub.get('note'), str)
            or Path(pub['note']).name != pub['note'] or pub['note'] not in pub['files']):
        raise ValueError('缺少完整发布记录')
    if (publish.inventory(folder) != pub['files']
            or [f for f in pub['files'] if f.endswith('.md')] != [pub['note']]):
        raise ValueError('交付目录与发布记录不符')
    path = task.safe(folder/pub['note'])
    doc = index.document(path, root, {}, {}, rules)
    if (not doc or doc['provisional'] or not doc['source_id']
            or pub.get('source_id') != doc['source_id'] or pub.get('note_id') != doc['note_id']):
        raise ValueError('需要完整来源与稳定笔记标识')
    fields, body = metadata.split(path.read_text(encoding='utf8'))
    for line in image_paths.prose(body.splitlines()):
        for ref in image_paths.references(line, folder):
            if ref not in pub['files']:
                raise ValueError(f'图片未登记 {ref}')
    doc['duration'] = fields.get('duration_seconds')
    doc['matrices'] = [i for i, line in enumerate(image_paths.prose(body.splitlines()), 1)
                       for _ in cards.MATRIX.finditer(line)]
    return doc


def validate_native(data, doc):
    if data['fingerprint'] != doc['fingerprint']:
        raise ValueError('交接与当前成稿版本不符')
    terms = set()
    for item in data['items']:
        if not isinstance(item, dict) or not isinstance(item.get('evidence'), list):
            raise ValueError('每个原词需要 evidence 列表')
        term = name(item['term'])
        if term in terms:
            raise ValueError('同一原词的证据应合并')
        terms.add(term)
        if not item['evidence'] and (not item.get('defer') or item.get('relations')):
            raise ValueError('无证据时需暂缓且不提关系')
        for ev in item['evidence']:
            if not isinstance(ev, dict) or ev.get('type') not in cards.TYPES:
                raise ValueError(f'{term} 的证据类别应为 ' + '、'.join(cards.TYPES))
            name(ev.get('location'))
    if terms != set(doc['concepts']):
        raise ValueError('交接需覆盖成稿所有概念原词')


def candidates(folder, notes, rules, catalog, *, native=None):
    groups = {}
    for nid, doc in notes.items():
        tax = json.loads(doc['taxonomy'])
        for term in doc['concepts']:
            domain = tax['domain']
            canonical = rules.lookup.get((domain, term), (term, []))[0]
            pair = domain, canonical
            group = groups.setdefault(pair, dict(domain=domain, concept=canonical,
                existing_key=catalog.get(pair), confirmed=canonical in tax['matches'],
                sources={}, suggested_keys=[], relations=[], disputes=[]))
            row = group['sources'].setdefault(nid, dict(terms=[], evidence=[]))
            row['terms'].append(term)
    covered = set()
    if folder is not None or native is not None:
        if folder is not None and not folder.is_dir():
            raise ValueError('请选择仅包含逐篇 JSON 的证据目录')
        inputs = [('DSH', native)] if native is not None else (
            (p.name, load(p)) for p in sorted(folder.glob('*.json')))
        for filename, data in inputs:
            nid = data.get('note_id')
            if (nid not in notes or nid in covered or data.get('source_id') != notes[nid]['source_id']
                    or not isinstance(data.get('items'), list)
                    or set(data) - {'version','note_id','source_id','items','fingerprint'}):
                raise ValueError(f'交接标识重复、来源不符或字段错误 {filename}')
            if 'fingerprint' in data:
                validate_native(data, notes[nid])
            covered.add(nid)
            for item in data['items']:
                if not isinstance(item, dict) or set(item) - {
                        'domain','term','key','evidence','relations','dispute','defer'}:
                    raise ValueError(f'候选字段错误 {filename}')
                domain, term = name(item['domain']), name(item['term'])
                pair = domain, rules.lookup.get((domain, term), (term, []))[0]
                group = groups.get(pair)
                if not group or term not in group['sources'].get(nid, {}).get('terms', []):
                    raise ValueError(f'候选与原稿领域或原词不符 {nid} {term}')
                row = group['sources'][nid]
                if 'key' in item:
                    key = name(item['key'])
                    if key not in group['suggested_keys']:
                        group['suggested_keys'].append(key)
                if 'defer' in item:
                    row.setdefault('deferred', []).append(name(item['defer']))
                if 'dispute' in item:
                    group['disputes'].append(dict(note_id=nid, reason=name(item['dispute'])))
                if not all(isinstance(item.get(f, []), list) for f in ('evidence','relations')):
                    raise ValueError('evidence 和 relations 需要列表')
                for ev in item.get('evidence', []):
                    if (not isinstance(ev, dict) or set(ev) - {'time','end','type','point','location'}
                            or ev.get('type') not in cards.TYPES):
                        raise ValueError('证据格式或类别无效')
                    duration = notes[nid]['duration']
                    if cards.stamp(ev.get('end', ev['time']), duration) < cards.stamp(ev['time'], duration):
                        raise ValueError('证据结束早于开始')
                    name(ev['point'])
                    if 'location' in ev:
                        name(ev['location'])
                    if ev not in row['evidence']:
                        row['evidence'].append(ev)
                for edge in item.get('relations', []):
                    if (not isinstance(edge, dict) or set(edge) != {'type','target','reason'}
                            or edge['type'] not in ('同义','上下位','前置','组成','应用','推导','对比','关联')
                            or name(edge['target']) == term):
                        raise ValueError('关系类型或目标错误')
                    name(edge['reason'])
                    proposal = dict(edge, note_id=nid)
                    if proposal not in group['relations']:
                        group['relations'].append(proposal)
    owners = defaultdict(set)
    for pair, group in groups.items():
        for key in group['suggested_keys'] + ([catalog[pair]] if pair in catalog else []):
            owners[key].add(pair)
    for pair, key in catalog.items():
        owners[key].add(pair)
    for pair, group in groups.items():
        keys = group['suggested_keys']
        group['key_conflict'] = len(keys)>1 or any(len(owners[key])>1 for key in keys)
        group['review'] = '已有卡片' if group['existing_key'] else (
            '已确认缺卡' if group['confirmed'] else '待确认')
        group['missing_evidence'] = [n for n, row in group['sources'].items() if not row['evidence']]
    return [groups[k] for k in sorted(groups)], sorted(set(notes)-covered)


def domain_hints(groups, rules, catalog):
    """Flag exact names in other domains without adding candidates or linking cards."""
    names = defaultdict(set)
    for (domain, concept), key in catalog.items():
        names[concept].add((domain, concept, key))
    for (domain, alias), (concept, _) in rules.lookup.items():
        key = catalog.get((domain, concept))
        if key:
            names[alias].add((domain, concept, key))
    hints = []
    for group in groups:
        if group['existing_key'] or group['confirmed']:
            continue
        for nid, row in group['sources'].items():
            for term in row['terms']:
                for domain, concept, key in sorted(names.get(term, ())):
                    if domain != group['domain']:
                        hints.append(dict(note_id=nid, term=term, domain=group['domain'],
                                          other_domain=domain, concept=concept, key=key))
    return hints


def audit_evidence(path, verified, notes, groups):
    """Expose source windows for human review. Text similarity cannot establish entailment."""
    manifest = load(path)
    sources = manifest.get('sources')
    if not isinstance(sources, dict) or set(sources) != {d['source_id'] for d in notes.values()}:
        raise ValueError('转写清单需逐一对应本批来源及分集')
    claims = load(verified).get('quotes') if verified else {}
    if not isinstance(claims, dict):
        raise ValueError('复核记录需要 quotes 对象')
    transcripts = {}
    used = set()
    for sid, filename in sources.items():
        if not isinstance(filename, str) or Path(filename).name != filename or not filename.endswith('.txt'):
            raise ValueError('转写需为清单同目录的 txt 文件名')
        if filename.casefold() in used:
            raise ValueError('不同来源应分别指定转写文件')
        used.add(filename.casefold())
        raw = navigation.current(task.safe(path.parent/filename))
        if not raw:
            raise ValueError(f'缺少转写 {sid}')
        rows = []
        for line in raw.decode('utf-8-sig').splitlines():
            if not line.strip() or line.startswith('#'):
                continue
            match = re.fullmatch(r'\[(\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)\]\s+(.+)', line)
            if not match or float(match[1]) > float(match[2]):
                raise ValueError(f'逐句转写格式或区间错误 {sid}')
            rows.append((float(match[1]), line))
        if not rows:
            raise ValueError(f'缺少逐句转写 {sid}')
        transcripts[sid] = rows
    audit = []
    for group in groups:
        for nid, row in group['sources'].items():
            doc = notes[nid]
            sid = doc['source_id']
            for pos, ev in enumerate(row['evidence']):
                start = cards.stamp(ev['time'], doc['duration'])
                lines = [line for t, line in transcripts[sid] if start <= t < start+30]
                record = dict(note_id=nid, source_id=sid, fingerprint=doc['fingerprint'],
                              domain=group['domain'], concept=group['concept'], terms=row['terms'],
                              evidence=ev, lines=lines)
                key = hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()
                if key in claims:
                    quote = claims[key]
                    if (not isinstance(quote, str) or not quote.strip()
                            or not any(quote in line.split(']',1)[1] for line in lines)):
                        raise ValueError(f'摘录未命中证据窗口 {nid} {ev["time"]}')
                audit.append(dict(**record, index=pos, key=key, verified=key in claims))
    if set(claims)-{a['key'] for a in audit}:
        raise ValueError('复核记录已过期或不属于本批')
    return audit


def review(lib, args):
    _, _, existing = navigation.render(lib)
    rules = relations.Rules(lib.state)
    spec = lib.state/'cards.json'
    config = load(spec) if spec.exists() else {'cards':{}}
    catalog = {(c['domain'],c['name']):k for k,c in config['cards'].items()}
    used = {p.stem.casefold() for p in (cards.GUIDE, cards.HOME, cards.ROUTE)}
    for card in config['cards'].values():
        used.update((card.get('title',card['name']).casefold(), (card['area']+'概览').casefold()))
    used.update(config.get('titles',{}).get(n,d['title']).casefold() for n,d in existing.items())
    sources = {d['source_id'] for d in existing.values() if d['source_id']}
    aliases = relations.source_aliases(config, sources)
    conflicts, notes, duplicates, titles = [], {}, [], {}
    if not args.incoming.is_dir() or args.incoming.is_relative_to(lib.root):
        raise ValueError('成稿目录不存在')
    for folder in sorted(args.incoming.iterdir()):
        if folder.name.startswith('.') or not folder.is_dir():
            continue
        try:
            doc = published(task.safe(folder), args.incoming, rules)
            nid, sid = doc['note_id'], doc['source_id']
            if args.review_existing:
                previous = existing.get(nid)
                if (not previous or nid in notes or sid != previous['source_id']
                        or doc['fingerprint'] != previous['fingerprint']):
                    raise ValueError('库内标识、来源或正文不匹配，或输入重复')
                notes[nid] = doc
                continue
            if sid in sources or sid in aliases:
                duplicates.append(dict(source=sid, primary=aliases.get(sid,{}).get('primary',sid)))
                raise ValueError('重复来源 '+sid)
            if nid in notes or nid in existing:
                raise ValueError('重复笔记标识 '+nid)
            title = safe_title(doc['title'], used)
            if title != doc['title']:
                titles[nid] = title
            sources.add(sid)
            notes[nid] = doc
        except (ValueError, OSError, TypeError, KeyError) as exc:
            conflicts.append(f'{folder.name} {exc}')
    if not notes:
        conflicts.append('没有可预检的成稿')
    manifest = load(args.manifest) if args.manifest else {}
    if set(manifest)-{'version','expected','source_aliases'}:
        raise ValueError('清单字段无效')
    proposals = relations.source_aliases(manifest, sources)
    for sid in proposals:
        if sid in aliases and proposals[sid] != aliases[sid]:
            conflicts.append('已有来源映射不同 '+sid)
    expected = manifest.get('expected', [])
    if not isinstance(expected,list) or any(not re.fullmatch(metadata.KEY,s) for s in expected):
        raise ValueError('expected 需要来源键列表')
    missing = sorted(set(expected)-sources-set(aliases)-set(proposals))
    conflicts.extend('缺分集或来源 '+s for s in missing)
    if expected:
        conflicts.extend('清单外来源 '+d['source_id'] for d in notes.values()
                         if d['source_id'] not in expected)
    evidence = args.evidence if not conflicts else None
    groups, absent = candidates(evidence, notes, rules, catalog)
    gaps = cards.gaps(config, {**existing, **notes})
    if args.verified_evidence and not args.transcripts:
        raise ValueError('复核记录需配合转写清单')
    selected = {}
    checked = None
    if args.transcripts and not conflicts:
        if not evidence or absent:
            raise ValueError('核对转写需要逐篇交接')
        audit = audit_evidence(args.transcripts, args.verified_evidence, notes, groups)
        selected['evidence_audit'] = audit
        checked = {(a['domain'], a['concept'], a['note_id'], a['index'])
                   for a in audit if a['verified']}
    if args.selection and not conflicts:
        selected.update(draft(args.selection, groups, catalog, config, checked))
    return dict(**selected, review_existing=args.review_existing, evidence_skipped=bool(args.evidence and conflicts), status='仅预检，候选未批准', conflicts=conflicts, duplicates=duplicates,
        missing_sources=missing, missing_handoffs=absent, proposed_source_aliases=proposals,
        domain_hints=domain_hints(groups, rules, catalog),
        suggested_titles=titles, notes={nid:dict(path=d['path'], source_id=d['source_id'],
            matrix_body_lines=d['matrices']) for nid,d in notes.items()},
        confirmed_gaps=gaps, groups=groups, counts=dict(notes=len(notes), concepts=len(groups),
            unconfirmed=sum(not g['confirmed'] for g in groups),
            existing=sum(bool(g['existing_key']) for g in groups),
            deferred=sum(bool(s.get('deferred')) for g in groups for s in g['sources'].values()),
            synonyms=sum(r['type']=='同义' for g in groups for r in g['relations']),
            repeated=sum(len(g['sources'])>1 for g in groups),
            evidence=sum(len(s['evidence']) for g in groups for s in g['sources'].values()),
            key_conflicts=sum(g['key_conflict'] for g in groups),
            missing_evidence=sum(len(g['missing_evidence']) for g in groups),
            relations=sum(len(g['relations']) for g in groups),
            disputes=sum(len(g['disputes']) for g in groups)))


def draft(selection, groups, catalog, config, checked=None):
    """Compile only explicitly selected evidence. Rules and patch remain separate."""
    data = load(selection)
    if set(data) != {'version','cards'} or not isinstance(data['cards'], dict):
        raise ValueError('选取文件仅接受 version 和 cards')
    by_pair = {(g['domain'],g['concept']):g for g in groups}
    patch, proposed, seen = {}, [], set()
    for key, choice in data['cards'].items():
        name(key)
        if not isinstance(choice, dict) or set(choice)-{
                'domain','name','area','topic','summary','title','pick','links','sections'}:
            raise ValueError(f'卡片选取字段无效 {key}')
        pair = name(choice['domain']), name(choice['name'])
        g = by_pair.get(pair)
        if not g or pair in seen or g['key_conflict'] or catalog.get(pair,key) != key:
            raise ValueError(f'请先核对概念或键冲突 {key}')
        seen.add(pair)
        item = {}
        if key in config['cards']:
            if key != g['existing_key'] or set(choice)-{'domain','name','pick','links','sections'}:
                raise ValueError(f'已有卡片不可覆盖 {key}')
        else:
            item = {f:name(choice[f]) for f in ('domain','name','area','topic','summary')}
            cards.label(item['area'])
            cards.label(item['topic'])
            cards.label(choice.get('title', item['name']))
            if 'title' in choice:
                item['title'] = cards.label(choice['title'])
            if not g['confirmed']:
                proposed.append(dict(domain=pair[0], name=pair[1]))
        pick = choice['pick']
        prior = config['cards'].get(key, {}).get('sources', {})
        if (not isinstance(pick, dict) or set(pick)-set(g['sources'])
                or set(g['sources'])-set(prior)-set(pick)):
            raise ValueError(f'新增来源需要主证据 {key}')
        for nid, selection in pick.items():
            values = g['sources'][nid]['evidence']
            positions = selection if isinstance(selection,list) else [selection]
            if not positions:
                raise ValueError('证据序号不能为空')
            main = prior.get(nid)
            for pos in positions:
                if type(pos) is not int or not 0 <= pos < len(values):
                    raise ValueError(f'证据序号无效 {key} {nid}')
                if checked is not None and (*pair, nid, pos) not in checked:
                    raise ValueError(f'所选证据尚未复核 {key} {nid} {pos}')
                ev = values[pos]
                point = [ev['time'], ev['point']]
                if main is None:
                    main = point
                    item.setdefault('sources',{})[nid] = point
                elif point != main:
                    part = {k:ev[k] for k in ('end','type','point') if k in ev}
                    saved = config['cards'].get(key, {}).get('segments', {}).get(nid, {})
                    if ev['time'] in saved:
                        if saved[ev['time']] != part:
                            raise ValueError(f'已有片段内容冲突 {nid} {ev["time"]}')
                        continue
                    segments = item.setdefault('segments',{}).setdefault(nid,{})
                    if main[0] == ev['time'] or segments.setdefault(ev['time'],part) != part:
                        raise ValueError(f'同一时间内容冲突 {nid} {ev["time"]}')
        if 'sections' in choice:
            prior_sections = config['cards'].get(key,{}).get('sections',{})
            if not isinstance(choice['sections'],dict):
                raise ValueError('卡片说明应为对象')
            for heading, block in choice['sections'].items():
                if heading in prior_sections and prior_sections[heading] != block:
                    raise ValueError(f'已有说明不同 {key} {heading}')
            item['sections'] = choice['sections']
        combined = {**prior, **item.get('sources',{})}
        cards.details(dict(sources=combined, sections=item.get('sections',{}),
                           segments=item.get('segments',{})),dict.fromkeys(combined))
        if not item and 'links' not in choice:
            continue
        if 'links' in choice:
            item['links'] = choice['links']
        patch[key] = item
    for key, item in patch.items():
        if not isinstance(item.get('links',{}), dict):
            raise ValueError('links 应为对象')
        for other, reason in item.get('links',{}).items():
            name(reason)
            if (key == other or other not in patch and other not in config['cards']
                    or key in patch.get(other,{}).get('links',{})
                    or key in config['cards'].get(other,{}).get('links',{})):
                raise ValueError(f'无效关联 {key} {other}')
    return dict(proposed_concepts=proposed, proposed_patch=dict(version=1, cards=patch))
