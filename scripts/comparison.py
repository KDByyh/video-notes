"""Validate references for host-authored comparisons without inferring claims."""
import re

from followup import GUIDANCE
from library_index import Conflict
import metadata


GROUPS = ('共同点','差异','前提','冲突','新增信息')


def compare(lib, args):
    if not 2 <= len(args.pick) <= 12 or len({p[0] for p in args.pick}) < 2:
        raise Conflict('请从至少两篇笔记选择 2～12 个片段')
    if lib.pending.exists():
        raise Conflict('索引待重建，请先更新索引')
    evidence = []
    for nid, chapter, offset in args.pick:
        if not re.fullmatch(metadata.ID,nid) or not chapter.isdecimal() or not offset.isdecimal():
            raise Conflict('需要完整笔记 ID、非负章节序号和字符偏移')
        rows = lib.query('show',nid,chapter,1,args.length,page_offset=int(offset))['results']
        if not rows or not rows[0]['snippet'].strip():
            evidence.append(dict(status='missing',note_id=nid,ordinal=int(chapter),offset=int(offset)))
        else:
            evidence.append(dict(rows[0],status='available'))

    sections = group_claims(args.point, evidence)
    return dict(evidence=evidence,sections=sections,warnings=source_warnings(evidence),
                guidance=GUIDANCE+' 结论由调用方提供，仅检查引用关系。空项为未知。')


def group_claims(points, evidence):
    sections = {key:[] for key in GROUPS}
    for category, numbers, claim in points:
        if category not in sections or not claim.strip() or not re.fullmatch(r'[1-9]\d*(,[1-9]\d*)*',numbers):
            raise Conflict('需要比较类别、从 1 开始的逗号分隔引用序号及结论')
        refs = list(map(int,numbers.split(',')))
        if len(set(refs)) != len(refs) or any(i>len(evidence) or evidence[i-1]['status']!='available'
                                             for i in refs):
            raise Conflict('引用重复、越界或对应证据缺失')
        cited = {evidence[i-1]['note_id'] for i in refs}
        if category in ('差异','冲突') and len(cited)<2:
            raise Conflict('差异和冲突需要至少两篇笔记的出处')
        if category=='共同点' and cited != {row['note_id'] for row in evidence}:
            raise Conflict('共同点需要每篇笔记的出处')
        sections[category].append(dict(claim=claim.strip(),refs=refs))
    return sections


def source_warnings(evidence):
    warnings = []
    sources = {}
    for row in evidence:
        if row['status']=='missing':
            warnings.append(f"{row['note_id']} 第 {row['ordinal']} 章片段缺失")
        elif not row['source_id']:
            warnings.append(f"{row['note_id']} 来源未确认")
        else:
            sources.setdefault(row['source_id'],set()).add(row['note_id'])
    for ids in sources.values():
        if len(ids)>1:
            warnings.append('同一来源，不能当作独立佐证：'+'、'.join(sorted(ids)))
    return warnings


def display(result):
    print(result['guidance'])
    for warning in result['warnings']:
        print(warning)
    for name,points in result['sections'].items():
        print(name if points else name+'　未知')
        for point in points:
            print('-',point['claim'],*(f'[{i}]' for i in point['refs']))
    for i,row in enumerate(result['evidence'],1):
        print(f'[{i}]',row['note_id'],row['ordinal'],'偏移',row['offset'])
        if row['status']=='missing':
            print('未找到片段')
            continue
        print(row['domain'],row['title'],row['path'],row['chapter'],row['time'] or '时间未知')
        print(row['snippet'])
