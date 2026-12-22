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
from relations import name, unique
import task


GUIDE = Path('00 使用说明.md')
HOME = Path('01 知识导航.md')
ROUTE = Path('学习路线/从这里开始.md')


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


def render(lib, public, docs):
    config = json.loads(task.safe(lib.state/'cards.json').read_text(encoding='utf8'),
                        object_pairs_hook=unique)
    if not isinstance(config, dict) or config.get('version') != 1:
        raise Conflict('需要 cards.json version 1')
    pages = {}
    names = set()
    paths = {}
    sections = defaultdict(list)
    matches = defaultdict(dict)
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
        info = json.loads(doc['taxonomy'])
        for concept, match in info['matches'].items():
            matches[info['domain'], concept][nid] = match['aliases']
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
            raise Conflict(f'卡片重复或出处与确认关系不符 {key}')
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
        lines.append('## 视频中的例子')
        for nid, evidence in card['sources'].items():
            if not isinstance(evidence, list):
                raise Conflict('每条视频出处需要时间和内容')
            stamp, point = evidence
            if not re.fullmatch(r'\d{2,}:[0-5]\d', stamp):
                raise Conflict(f'时间应为累计分钟和秒 {stamp}')
            seconds = int(stamp[:-3])*60+int(stamp[-2:])
            if durations[nid] is not None and seconds >= durations[nid]:
                raise Conflict(f'出处超出原片 {stamp}')
            lines.append(f'- {jump(page, videos[nid])} · {stamp}　{paragraph(point)}')
        if card.get('extra'):
            fact, url = card['extra']
            if len(fact) > 100 or not re.fullmatch(r'https://[\w.-]+/[^\s()<>]*', url):
                raise Conflict('AI 补充须在 100 字以内并带 HTTPS 来源')
            lines.append('**AI 补充**　'+paragraph(fact)+f' [核对来源]({url})')
        if card.get('dispute'):
            lines.append('**待核实**　'+paragraph(card['dispute']))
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
