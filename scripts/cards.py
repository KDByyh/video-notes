"""Render reviewed knowledge cards from public notes, without changing publications."""
from collections import defaultdict
import json
from pathlib import Path
import re
from urllib.parse import quote

import yaml

import image_paths
from library_index import Conflict
import metadata
from navigation import link, text
from relations import name, source_aliases


GUIDE = Path('00 使用说明.md')
HOME = Path('01 知识导航.md')
ROUTE = Path('学习路线/从这里开始.md')


# Only simple scalar matrices, never ordinary wikilinks, fenced code or inline code.
SCALAR = r'(?:\d+(?:\.\d*)?|\.\d+|[a-zA-Zα-ω])'
NUMBER = rf'[+−–-]?{SCALAR}(?:[+−–*/-]{SCALAR})*'
ROW = rf'\[\s*{NUMBER}(?:\s*,\s*{NUMBER})*\s*\]'
MATRIX = re.compile(rf'(?<![!\\])\[{ROW}(?:\s*,\s*{ROW})+\]')
INLINE = re.compile(r'(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)')


def protect_matrices(line):
    chunks = []
    end = 0
    for match in INLINE.finditer(line):
        chunks.extend([MATRIX.sub(r'`\g<0>`', line[end:match.start()]), match[0]])
        end = match.end()
    return ''.join(chunks) + MATRIX.sub(r'`\g<0>`', line[end:])


def label(value):
    value = name(value)
    if value.startswith('.') or value.endswith('.') or re.search(r'[\\/:*?"<>|#\[\]^]', value):
        raise Conflict(f'请更换文件名 {value}')
    return value


def paragraph(value):
    return text(name(value))


def video_body(lib, source, target, public, pages):
    """Move only actual image references. Keep code examples intact."""
    fields, body = metadata.split(public[source].decode())
    lines = body.splitlines(keepends=True)
    for i, visible in enumerate(image_paths.prose(lines)):
        if visible and MATRIX.search(visible):
            lines[i] = protect_matrices(lines[i])
        if not image_paths.START.search(visible):
            continue
        # Inline code is masked for detection. Replace from the right so offsets stay valid.
        masked = re.sub(r'(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)',
                        lambda m: ' ' * len(m[0]), lines[i])
        for start, end in reversed(list(image_paths.spans(masked))):
            ref = image_paths.canonical(lines[i][start:end], lib.root/source.parent)
            image = Path('附件')/target.stem/Path(ref).name
            pages[image] = public[source.parent/ref]
            url = '../'+quote(image.as_posix())
            lines[i] = lines[i][:start]+url+lines[i][end:]
    return fields, ''.join(lines).strip()


def confirmed(docs):
    matches = defaultdict(dict)
    for nid, doc in docs.items():
        info = json.loads(doc['taxonomy'])
        for concept, match in info['matches'].items():
            matches[info['domain'], concept][nid] = match['aliases']
    return matches


def gaps(config, docs):
    """Compare confirmed concepts and reviewed sources without proposing removals."""
    matches = confirmed(docs)
    covered = set()
    result = []
    for key, card in config['cards'].items():
        pair = (name(card['domain']), name(card['name']))
        if pair in covered or not isinstance(card.get('sources'), dict):
            raise Conflict(f'卡片重复或出处格式不符 {key}')
        covered.add(pair)
        expected = set(matches.get(pair, {}))
        actual = set(card['sources'])
        if expected != actual or not expected:
            result.append(dict(key=key, domain=pair[0], name=pair[1],
                               missing=sorted(expected-actual), review=sorted(actual-expected)))
    for domain, concept in sorted(set(matches)-covered):
        result.append(dict(key=None, domain=domain, name=concept,
                           missing=sorted(matches[domain, concept]), review=[]))
    return result


TYPES = ('定义','预告','直觉','推导','实例','应用','条件','分歧')
SECTIONS = ('综合理解', '适用条件', '容易混淆')


def stamp(value, duration):
    if not isinstance(value, str) or not re.fullmatch(r'\d{2,}:[0-5]\d', value):
        raise Conflict('证据时间需要累计 mm:ss')
    seconds = int(value[:-3])*60+int(value[-2:])
    if duration is not None and seconds >= duration:
        raise Conflict(f'证据时间越界 {value}')
    return seconds


def details(card, durations):
    sources = card['sources']
    sections = card.get('sections', {})
    if not isinstance(sections, dict) or set(sections)-set(SECTIONS):
        raise Conflict('卡片说明只接受综合理解、适用条件和容易混淆')
    for title in SECTIONS:
        if title not in sections:
            continue
        block = sections[title]
        if not isinstance(block, dict) or set(block) != {'text','refs'}:
            raise Conflict('卡片说明需要 text 和 refs')
        refs = block['refs']
        if (not isinstance(refs, list) or not refs or not all(isinstance(n,str) for n in refs)
                or len(set(refs)) != len(refs) or not set(refs) <= set(sources)
                or title == '综合理解' and len(refs) < 2):
            raise Conflict(f'{title} 需要可追溯的本卡来源，综合理解至少两篇')
        name(block['text'])
    segments = card.get('segments', {})
    if not isinstance(segments, dict) or not set(segments) <= set(sources):
        raise Conflict('补充片段须对应本卡来源')
    ordered = []
    for nid, main in sources.items():
        if not isinstance(main, list) or len(main) != 2:
            raise Conflict('每条视频出处需要时间和内容')
        duration = durations[nid]
        used = {stamp(main[0],duration)}
        entries = segments.get(nid,{})
        if not isinstance(entries, dict):
            raise Conflict('补充片段应按开始时间分组')
        for start, ev in sorted(entries.items(),key=lambda kv:stamp(kv[0],duration)):
            if (not isinstance(ev,dict) or set(ev)-{'end','type','point'}
                    or ev.get('type') not in TYPES):
                raise Conflict('补充片段字段或类别无效')
            seconds = stamp(start,duration)
            if seconds in used or stamp(ev.get('end',start),duration)<seconds:
                raise Conflict(f'片段起点重复或区间倒置 {nid} {start}')
            used.add(seconds)
            name(ev.get('point'))
            ordered.append((nid,start,ev))
    return ordered


def merge(config, patch, docs):
    """Only add reviewed data. Old values and ordering are authoritative."""
    if (not isinstance(patch, dict) or type(patch.get('version')) is not int
            or patch['version'] != 1 or set(patch) - {
                'version', 'cards', 'titles', 'route', 'source_aliases', 'domain_home'}):
        raise Conflict('增量文件需要 version 1，可含 cards、titles、route、source_aliases、domain_home')
    changes = []

    def insert(target, key, value, path):
        if not isinstance(target, dict):
            raise Conflict(f'已有配置应为对象 {path}')
        if key in target:
            if target[key] != value:
                raise Conflict(f'已有内容不同，保留原值，请人工核对 {path}')
        else:
            target[key] = value
            changes.append(path)

    def entries(data, field):
        values = data.get(field, {})
        if not isinstance(values, dict):
            raise Conflict(f'{field} 应为对象')
        return values.items()

    if 'domain_home' in patch:
        if patch['domain_home'] is not True:
            raise Conflict('domain_home 仅可启用')
        insert(config, 'domain_home', True, 'domain_home')
    for sid, item in entries(patch, 'source_aliases'):
        insert(config.setdefault('source_aliases', {}), sid, item, 'source_aliases/'+sid)
    source_aliases(config, {doc['source_id'] for doc in docs.values()})
    for nid, title in entries(patch, 'titles'):
        if nid not in docs:
            raise Conflict(f'未知视频 {nid}')
        insert(config.setdefault('titles', {}), nid, label(title), 'titles/'+nid)
    for key, update in entries(patch, 'cards'):
        name(key)
        if not isinstance(update, dict) or not update:
            raise Conflict(f'卡片增量为空或无效 {key}')
        card = config['cards'].setdefault(key, {})
        if not isinstance(card, dict):
            raise Conflict(f'卡片配置错误 {key}')
        nested = {'links', 'sources', 'disputes', 'sections'}
        for field, value in update.items():
            if field == 'segments':
                for nid, additions in entries(update, field):
                    if not isinstance(additions, dict) or not additions:
                        raise Conflict('需要按时间分组的片段')
                    target = card.setdefault(field, {})
                    if not isinstance(target, dict):
                        raise Conflict('已有片段格式错误')
                    for start, ev in additions.items():
                        insert(target.setdefault(nid, {}), start, ev, f'{key}/segments/{nid}/{start}')
            elif field in nested:
                for ref, addition in entries(update, field):
                    if field == 'links':
                        name(addition)
                    insert(card.setdefault(field, {}), ref, addition, f'{key}/{field}/{ref}')
            elif field in {'domain','name','area','topic','title','summary','extra','dispute'}:
                insert(card, field, value, f'{key}/{field}')
            else:
                raise Conflict(f'不支持的卡片字段 {key}/{field}')
        for field in ('domain','name','area','topic','summary','sources'):
            if field not in card:
                raise Conflict(f'新卡片缺少 {key}/{field}')
    steps = patch.get('route', [])
    if not isinstance(steps, list):
        raise Conflict('route 应为列表')
    for step in steps:
        if not isinstance(step, list) or len(step) != 2 or name(step[0]) not in config['cards']:
            raise Conflict('学习路线需要已有卡片键与问题')
        name(step[1])
        route = config.setdefault('route', [])
        if not isinstance(route, list):
            raise Conflict('已有 route 应为列表')
        if step not in route:
            route.append(step)
            changes.append('route/'+step[0])
    return changes


def render(lib, public, docs, config):
    if not isinstance(config, dict) or config.get('version') != 1:
        raise Conflict('需要 cards.json version 1')
    pages = {}
    names = set()
    paths = {}
    sections = defaultdict(list)
    matches = confirmed(docs)
    by_note = defaultdict(list)
    cards = config['cards']
    if not isinstance(cards, dict) or not cards:
        raise Conflict('需要已审核的知识卡片')

    def register(path):
        key = path.stem.casefold()
        if key in names:
            raise Conflict(f'请提供唯一短标题 {path.stem}')
        names.add(key)
        return path

    def put(path, lines, aliases=()):
        header = ''
        if aliases:
            header = '---\n'+yaml.safe_dump({'aliases': aliases}, allow_unicode=True)+'---\n'
        pages[path] = (header+'\n\n'.join(lines)+'\n').encode()

    def jump(page, target):
        return link(page, target, target.stem)

    register(GUIDE)
    register(HOME)
    route = config.get('route', [])
    if not isinstance(route, list) or not isinstance(config.get('titles', {}), dict):
        raise Conflict('route 应为列表，titles 应为对象')
    if route:
        register(ROUTE)
    videos = {}
    for nid, doc in docs.items():
        title = label(config.get('titles', {}).get(nid, doc['title']))
        videos[nid] = register(Path('视频笔记')/(title+'.md'))

    covered = set()
    for key, card in cards.items():
        if not isinstance(card, dict) or not isinstance(card.get('links', {}), dict):
            raise Conflict(f'卡片配置错误 {key}')
        pair = (name(card['domain']), name(card['name']))
        sources = card['sources']
        if (pair in covered or not matches[pair] or not isinstance(sources, dict)
                or set(sources) != set(matches[pair])):
            if not isinstance(sources, dict) or pair in covered:
                raise Conflict(f'卡片重复或出处格式不符 {key}')
            missing = sorted(set(matches[pair]) - set(sources))
            extra = sorted(set(sources) - set(matches[pair]))
            raise Conflict(f'卡片 {key} 出处与确认关系不符，缺少 {missing}，待核对 {extra}')
        covered.add(pair)
        section = (label(card['area']), label(card['topic']))
        sections[section].append(key)
        title = label(card.get('title', pair[1]))
        paths[key] = register(Path('知识体系', *section, title+'.md'))
        for nid in sources:
            by_note[nid].append(key)
    if set(matches) != covered:
        raise Conflict(f'请补齐已确认概念的卡片 {sorted(set(matches)-covered)}')

    durations = {}
    for nid, target in videos.items():
        fields, body = video_body(lib, Path(docs[nid]['path']), target, public, pages)
        durations[nid] = fields.get('duration_seconds')
        links = [jump(target, paths[k]) for k in by_note[nid]]
        put(target, [body]+(['## 相关知识', ' · '.join(links)] if links else []))

    index = ['# '+paragraph(config['title']), paragraph(config['intro'])]
    domains = defaultdict(list)
    if config.get('domain_home') is True:
        for nid, doc in docs.items():
            domain = json.loads(doc['taxonomy'])['domain'] or '未分类'
            domains[domain].append(videos[nid])
        index = ['# 视频知识导航', ' · '.join(
            f'{paragraph(d)}（{len(domains[d])} 篇）' for d in sorted(domains)),
            '## '+paragraph(config['title']), paragraph(config['intro'])]
    if route:
        index.append(jump(HOME, ROUTE))
    areas = {}
    for (area, topic), keys in sections.items():
        if area not in areas:
            areas[area] = register(Path('知识体系', area, area+'概览.md'))
            index.append('## '+jump(HOME, areas[area]))
        index.append('**'+text(topic)+'**　'+' · '.join(jump(HOME, paths[k]) for k in keys))
    for area, page in areas.items():
        lines = ['# '+text(page.stem)]
        for (group, topic), keys in sections.items():
            if group == area:
                lines.append('## '+text(topic))
                lines.extend('- '+jump(page, paths[k])+'　'+paragraph(cards[k]['summary']) for k in keys)
        put(page, lines)
    index.append('## 按视频找')
    if domains:
        for domain, items in sorted(domains.items()):
            index.extend(['### '+paragraph(domain), ' · '.join(jump(HOME, p) for p in sorted(items))])
    else:
        index.append(' · '.join(jump(HOME, p) for p in sorted(videos.values())))
    put(HOME, index)

    back = defaultdict(list)
    for key, card in cards.items():
        for other, reason in card.get('links', {}).items():
            if other == key or other not in paths or key in cards[other].get('links', {}):
                raise Conflict(f'关联目标缺失、重复或指向自己 {other}')
            back[key].append((other, reason))
            back[other].append((key, reason))
    for key, card in cards.items():
        page = paths[key]
        pair = (card['domain'], card['name'])
        aliases = next(iter(matches[pair].values()))
        lines = ['# '+text(page.stem), jump(page, areas[card['area']])+' / '+text(card['topic']),
                 '> '+paragraph(card['summary'])]
        if aliases:
            lines.append('也称　'+'、'.join(map(text, aliases)))
        more = details(card, durations)
        for title in SECTIONS:
            block = card.get('sections',{}).get(title)
            if block:
                refs = '、'.join(str(list(card['sources']).index(n)+1) for n in block['refs'])
                lines.append(f"**{title}**　{paragraph(block['text'])} 〔来源 {refs}〕")
        lines.append('## 视频中的例子')
        for i, (nid, (start, point)) in enumerate(card['sources'].items(), 1):
            bullet = f'{i}.' if card.get('sections') else '-'
            lines.append(f'{bullet} {jump(page, videos[nid])} · {start}　{paragraph(point)}')
        if more:
            box = [f'> [!example]- 更多片段（{len(more)}）']
            for nid, start, ev in more:
                span = start + ('–'+ev['end'] if 'end' in ev else '')
                box.append(f"> - {jump(page,videos[nid])} · {span} · {ev['type']}　{paragraph(ev['point'])}")
            lines.append('\n'.join(box))
        if 'extra' in card and (not isinstance(card['extra'], list) or len(card['extra']) != 2):
            raise Conflict('补充需要一句话和 HTTPS 来源')
        if card.get('extra'):
            fact, url = card['extra']
            if len(fact) > 100 or not re.fullmatch(r'https://[\w.-]+/[^\s()<>]*', url):
                raise Conflict('AI 补充须在 100 字以内并带 HTTPS 来源')
            lines.append('**AI 补充**　'+paragraph(fact)+f' [核对来源]({url})')
        if card.get('dispute'):
            lines.append('**待核实**　'+paragraph(card['dispute']))
        disputes = card.get('disputes', {})
        if not isinstance(disputes, dict) or not set(disputes) <= set(card['sources']):
            raise Conflict(f'待核实事项须对应本卡片已有出处 {key}')
        for nid, detail in disputes.items():
            lines.append(f'**待核实**　{jump(page, videos[nid])} · {card["sources"][nid][0]}　{paragraph(detail)}')
        if back[key]:
            lines.append('## 关联知识')
            lines.extend('- '+jump(page, paths[k])+'　'+paragraph(why) for k, why in back[key])
        put(page, lines, aliases)

    if route:
        lines = ['# 从这里开始', '按问题选读。每一步看完后，试着用自己的话回答。']
        for i, (key, question) in enumerate(route, 1):
            lines.append(f'{i}. {jump(ROUTE, paths[key])}　{paragraph(question)}')
        put(ROUTE, lines)
    guide = ['# 使用说明', '先打开 '+jump(GUIDE, HOME)+'，选一个专题。概览页列出每张卡片的一句话解释。',
             '## 查一个知识点', '按 Ctrl 或 Cmd 加 O，输入名称或别名。卡片中的时间取自原片，分钟数可超过 60。点击视频名，再用原片链接回看。',
             '## 按体系学习']
    if route:
        guide.append('第一次阅读可从 '+jump(GUIDE, ROUTE)+' 开始。')
    guide.extend(['在「知识体系」里按领域和专题展开。一个概念只维护一张卡片，通过关联知识和反向链接跨专题阅读。',
                  '## 换片与复习', '直接展开「视频笔记」切换文章。截图统一在「附件」。图谱中关闭附件，局部关系图先看一跳。',
                  '## 新视频与批注', '指定视频后先查重、总结，再核对新增关系。确认后合并出处，分歧标为待核实。AI 补充单独标记并附来源。',
                  '请在自己的笔记里链接卡片并写批注。手改生成页会使下次导出停下核对，个人笔记和源库学习记录不会被覆盖。'])
    put(GUIDE, guide)
    if len({p.as_posix().casefold() for p in pages}) != len(pages):
        raise Conflict('导出路径大小写冲突')
    return pages
