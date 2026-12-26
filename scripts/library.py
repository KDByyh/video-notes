"""Explicit, local-only video note library commands."""
import argparse
import json
import sqlite3
import sys

import library_index as index
import learning
import task


def run(a):
    root = task.cli_path(a.library)
    if a.op == 'init':
        return index.init(root, a.videos)
    lib = index.Library(root)
    if a.op == 'batch-review':
        import batch_review
        return batch_review.review(lib, a)
    if a.op == 'scan':
        return lib.scan()[1]
    if a.op in ('index','rebuild'):
        return lib.update(a.op=='rebuild', getattr(a,'no_fts',False))
    if a.op == 'compare':
        from comparison import compare
        return compare(lib, a)
    if a.op == 'route':
        from study_route import route
        return route(lib, a.save)
    if a.op == 'followup':
        from followup import retrieve
        return retrieve(lib, a)
    if a.op == 'obsidian':
        from obsidian import export
        return export(lib, a)
    if a.op == 'navigate':
        from navigation import navigate
        return navigate(lib, a.apply)
    if a.op == 'progress':
        return learning.progress(lib, a)
    if a.op == 'stats':
        return learning.stats(lib, a.limit)
    return lib.query(a.op,a.value,getattr(a,'chapter',None),a.limit,a.length,
                     per_note=getattr(a,'per_note',False))


def print_learning(result):
    if 'recent' in result:
        print(f"共 {result['count']} 篇，收藏 {result['favorites']} 篇，待解决问题 {result['open_questions']} 个")
        for name, key in [('阅读状态', 'statuses'), ('领域', 'domains')]:
            print(name, ' / '.join(f'{k} {v}' for k, v in result[key].items()) or '暂无')
        print('最近阅读' if result['recent'] else '尚无阅读时间记录')
        for item in result['recent']:
            print(item['last_read'], item['title'], item['note_id'])
        return
    print(result['note_id'], result['status'], '已收藏' if result['favorite'] else '未收藏')
    print('最近阅读', result['last_read'] or '未记录', '待解决问题', result['open_questions'])
    print('临时标识，仅供查阅' if result['provisional'] else '指纹 ' + result['fingerprint'])
    if result.get('body'):
        print(result['body'])
    for i, item in enumerate(result.get('questions', []), 1):
        print(i, '已解决' if item['resolved'] else '待解决', item['text'])


def main():
    p = argparse.ArgumentParser(description='本地笔记库')
    p.add_argument('--library')
    p.add_argument('--json',action='store_true')
    sub = p.add_subparsers(dest='op',required=True)
    sub.add_parser('init').add_argument('--videos',default='Videos')
    sub.add_parser('scan').add_argument('--dry-run',action='store_true',required=True)
    sub.add_parser('index')
    sub.add_parser('rebuild').add_argument('--no-fts',action='store_true')
    batch = sub.add_parser('batch-review', help='只读预检批次并归并候选证据')
    batch.add_argument('--incoming', required=True, type=task.cli_path)
    batch.add_argument('--evidence', type=task.cli_path)
    batch.add_argument('--transcripts', type=task.cli_path, help='按来源核对证据起点后 30 秒逐句转写')
    batch.add_argument('--verified-evidence', type=task.cli_path, help='人工核对过的摘要键和原话摘录')
    batch.add_argument('--manifest', type=task.cli_path)
    batch.add_argument('--review-existing', action='store_true', help='仅复核已入库且正文指纹一致的原稿')
    batch.add_argument('--selection', type=task.cli_path)
    nav = sub.add_parser('navigate',help='预览或生成通用 Markdown 导航')
    mode = nav.add_mutually_exclusive_group()
    mode.add_argument('--dry-run',action='store_true',help='仅预览（默认）')
    mode.add_argument('--apply',action='store_true',help='更新生成页，清理已失效且未手改的生成页')
    vault = sub.add_parser('obsidian',help='预览导出到独立 Vault 或解除管理')
    vault.add_argument('--vault',required=True,help='已有 Vault 根目录')
    vault.add_argument('--folder',required=True,help='Vault 内的相对子目录')
    vault.add_argument('--cards', action='store_true', help='从 cards.json 生成知识卡片和专题导航')
    vault.add_argument('--cards-gaps', action='store_true', help='只读列出缺少的卡片、出处及待核对项')
    vault.add_argument('--cards-check', action='store_true', help='只读核验已导出的卡片、笔记、附件与清单')
    vault.add_argument('--cards-patch', metavar='JSON', help='预览或追加已核对的卡片、出处、关系和路线')
    vault.add_argument('--detach',action='store_true',help='仅移除导出清单，保留全部内容')
    confirm = vault.add_mutually_exclusive_group()
    confirm.add_argument('--dry-run',action='store_true',help='只读预览（默认）')
    confirm.add_argument('--apply',metavar='TOKEN',help='按预览返回的 token 应用')
    follow = sub.add_parser('followup',help='只读核对单篇章节，按需附相交转写')
    follow.add_argument('note_id')
    follow.add_argument('--chapter',required=True,help='章节序号或完整标题')
    follow.add_argument('--offset',type=int,default=0,help='章内字符偏移')
    follow.add_argument('--length',type=int,default=600)
    follow.add_argument('--archive',help='用户指定的私有 JSONL')
    follow.add_argument('--range',dest='window',nargs=2,type=float,metavar=('START','END'))
    follow.add_argument('--source-unavailable',action='store_true',help='已知原片不可用')
    compare = sub.add_parser('compare',help='按编号引用多篇笔记的章节片段')
    compare.add_argument('--pick',action='append',required=True,nargs=3,
                         metavar=('NOTE_ID','ORDINAL','OFFSET'),help='重复指定笔记、章节序号和字符偏移')
    compare.add_argument('--point',action='append',default=[],nargs=3,
                         metavar=('类别','引用序号','结论'),help='例如 冲突 1,2 行数不一致')
    compare.add_argument('--length',type=int,default=360)
    route = sub.add_parser('route',help='根据收藏、进度及前置要求建议顺序')
    route.add_argument('--save',metavar='名称',help='在 Learning/Routes 新建 Markdown，默认只读')
    progress = sub.add_parser('progress',help='查看或显式更新学习记录')
    progress.add_argument('note_id')
    progress.add_argument('--status',choices=learning.STATES)
    progress.add_argument('--favorite',action=argparse.BooleanOptionalAction)
    read = progress.add_mutually_exclusive_group()
    read.add_argument('--touch',action='store_true',help='记录当前阅读时间')
    read.add_argument('--last-read',help='带时区的 ISO 8601 阅读时间')
    progress.add_argument('--comment',help='追加个人批注')
    progress.add_argument('--question',help='追加待解决问题')
    progress.add_argument('--resolve',type=int,help='标记第 N 个问题已解决')
    progress.add_argument('--private',action='store_true',help='显示私人批注和问题')
    progress.add_argument('--if-match',help='仅在学习记录指纹一致时写入')
    sub.add_parser('stats',help='汇总学习记录').add_argument('--limit',type=int,default=5)
    for op in ('search','find-source','show','related'):
        q = sub.add_parser(op)
        q.add_argument('value')
        q.add_argument('--limit',type=int,default=5)
        q.add_argument('--length',type=int,default=240)
        if op == 'search':
            q.add_argument('--per-note',action='store_true',help='每篇只列一个命中，正文优先')
        if op == 'show':
            q.add_argument('--chapter')
    for command in sub.choices.values():
        command.add_argument('--library',default=argparse.SUPPRESS)
        command.add_argument('--json',action='store_true',default=argparse.SUPPRESS)
    a = p.parse_args()
    try:
        if not a.library:
            raise index.Missing('请用 --library 指定知识库目录')
        result = run(a)
        code = 3 if result.get('conflicts') else 0
    except (index.Missing, ValueError, OSError, TypeError, KeyError, sqlite3.Error) as exc:
        code = 2 if isinstance(exc,index.Missing) else 3 if isinstance(exc,ValueError) else 1
        result = dict(error=str(exc))
    if a.json or a.op == 'batch-review':
        print(json.dumps(dict(result,ok=not code,code=code),ensure_ascii=False))
    elif a.op == 'compare' and not code:
        from comparison import display
        display(result)
    elif a.op == 'route' and not code:
        from study_route import render
        print(render(result))
        if 'saved' in result:
            print('已保存',result['saved'])
    elif a.op == 'followup' and not code:
        from followup import display
        display(result)
    elif a.op == 'navigate' and not code:
        print('已应用' if a.apply else '仅预览', 'Navigation/index.md')
        for key, title in [('created','新增'), ('updated','更新'), ('removed','移除'), ('preserved','保留手改'), ('unconfirmed','待确认')]:
            for value in result[key]:
                print(title, value)
    elif not code and a.op in ('progress', 'stats'):
        print_learning(result)
    else:
        for row in result.pop('results',[]):
            print(row['title'],row['path'],row['note_id'],row['domain'],row['ordinal'],row['chapter'],row['time'] or '')
            for concept in row.get('shared',[]):
                print('共享概念' if concept['confirmed'] else '同名候选', concept['domain'], concept['name'])
            print(row['snippet'])
        for name,value in result.items():
            if value or name=='count':
                print(name, ' / '.join(value) if isinstance(value,list) else value)
    return code


if __name__ == '__main__':
    sys.exit(main())
