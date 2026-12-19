"""Order unfinished favorites without adding courses or altering learning records."""
from collections import defaultdict
from graphlib import CycleError, TopologicalSorter
import heapq
import json
from pathlib import Path
import re

import learning
from library_index import Conflict, strings
import navigation
import task


ROOT = Path('Learning/Routes')
STATUS = dict(reading='在读', unread='未读', done='已读')


def catalog(lib):
    docs, report = lib.scan()
    if any(report[k] for k in ('added','changed','removed','conflicts','pending','upgrade')):
        raise Conflict('笔记或关系与索引不一致，请核对 scan 并更新 index')
    providers = defaultdict(list)
    courses = {}
    with lib.reader() as db:
        for row in db.execute('SELECT note_id,title,fingerprint FROM notes ORDER BY note_id'):
            nid = row['note_id']
            doc = docs.get(nid)
            if not doc or doc['fingerprint'] != row['fingerprint']:
                raise Conflict('索引正在更新，请重试')
            raw = None if doc['provisional'] else learning.read_bytes(lib.root/'Learning'/f'{nid}.md')
            legacy = doc['route_fields']
            state, _ = learning.decode(raw,doc,legacy)
            info = json.loads(doc['taxonomy'])
            domain = info['domain']
            for name,match in info['matches'].items():
                for term in [name,*match['aliases']]:
                    providers[domain,term].append(nid)
            courses[nid] = dict(note_id=nid,title=row['title'],path=doc['path'],domain=domain,
                                status=state['status'],favorite=state['favorite'],
                                prerequisites=strings(legacy,'prerequisites'),requires=[],reasons=[])
    if len(courses)!=len(docs):
        raise Conflict('索引正在更新，请重试')
    return courses, providers, len(report['unsupported'])


def dependencies(course, courses, providers):
    gaps = []
    for term in course['prerequisites']:
        if term.startswith('note:'):
            ids = [term[5:]] if term[5:] in courses else []
        else:
            ids = [i for i in providers[course['domain'],term] if i!=course['note_id']]
        if not ids:
            gaps.append(f'{term} 缺少已确认的前置笔记')
            continue
        if len(ids)>1:
            gaps.append(f'{term} 有多个候选，请指定 note_id（{"、".join(ids)}）')
            continue
        nid, = ids
        target = courses[nid]
        label = f"《{target['title']}》（{nid}）"
        if not term.startswith('note:'):
            label = f'「{term}」对应的'+label
        if target['status']=='done':
            course['reasons'].append(f'已读前置课程{label}')
        elif not target['favorite']:
            gaps.append(f'前置课程{label}未收藏且未读完')
        else:
            if nid not in course['requires']:
                course['requires'].append(nid)
            course['reasons'].append(f'先读{label}')
    return gaps


def schedule(courses, providers, unsupported):
    graph = TopologicalSorter()
    active = {}
    completed = []
    for nid,item in courses.items():
        if not item['favorite']:
            continue
        if item['status']=='done':
            completed.append(item)
            continue
        active[nid] = item
        item['gaps'] = dependencies(item,courses,providers)
        graph.add(nid,*item['requires'])
    warnings = []
    if unsupported:
        warnings.append(f'有 {unsupported} 篇不支持的笔记未参与排序，请核对 scan')
    try:
        graph.prepare()
    except CycleError as exc:
        # Unaffected courses are still available via get_ready().
        warnings.append('前置循环：'+' → '.join(exc.args[1]))
    steps, ready = [], []
    while True:
        for nid in graph.get_ready():
            item = active[nid]
            # Leave unresolved courses unfinished so their dependents remain blocked.
            if not item['gaps']:
                heapq.heappush(ready,(item['status']!='reading',item['title'],nid))
        if not ready:
            break
        _,_,nid = heapq.heappop(ready)
        item = active.pop(nid)
        if not item['prerequisites']:
            item['reasons'].append('未声明前置要求')
        if item['status']=='reading':
            item['reasons'].append('继续在读')
        steps.append(item)
        graph.done(nid)
    for item in active.values():
        waiting = [nid for nid in item['requires'] if nid in active]
        if waiting:
            item['gaps'].append('等待前置：'+'、'.join(waiting))
    if not (steps or active or completed):
        warnings.append('尚无收藏')
    return dict(steps=steps,blocked=list(active.values()),completed=completed,warnings=warnings)


def render(result, page=None):
    lines = ['# 收藏学习路线','','只安排未完成的收藏。先满足前置要求，再优先续读。已读仅表示阅读状态。','']
    for warning in result['warnings']:
        lines += [navigation.text(warning),'']
    for key,label in [('steps','建议顺序'),('blocked','待核对'),('completed','已读收藏')]:
        lines += ['## '+label,'']
        if not result[key]:
            lines += ['暂无']
        for n,item in enumerate(result[key],1):
            name = item['title']+'（'+item['note_id']+'）'
            title = navigation.link(page,Path(item['path']),name) if page else name+' '+item['path']
            reason = '。'.join(item['reasons']+item.get('gaps',[]))
            prefix = f'{n}.' if key=='steps' else '-'
            lines.append(f"{prefix} {title} · {STATUS[item['status']]}　{navigation.text(reason)}".rstrip())
        lines.append('')
    return '\n'.join(lines).rstrip()+'\n'


def route(lib, save):
    result = schedule(*catalog(lib))
    if save is not None:
        if not re.fullmatch(r'[\w-][\w -]{0,79}',save) or save.endswith(' '):
            raise Conflict('请用文字、数字、空格、下划线或短横线命名，不含路径和扩展名')
        if not any(result[k] for k in ('steps','blocked','completed')):
            raise Conflict('暂无收藏，不保存空路线')
        page = ROOT/(save+'.md')
        path = task.safe(lib.root/page)
        if path.exists():
            raise Conflict('路线已存在，请使用新名称')
        learning.save(path,None,render(result,page).encode())
        result['saved'] = page.as_posix()
    return result
