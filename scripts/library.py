"""Explicit, local-only video note library commands."""
import argparse
import json
import sqlite3
import sys

import library_index as index
import task


def run(a):
    root = task.cli_path(a.library)
    if a.op == 'init':
        return index.init(root, a.videos)
    lib = index.Library(root)
    if a.op == 'scan':
        return lib.scan()[1]
    if a.op in ('index','rebuild'):
        return lib.update(a.op=='rebuild', getattr(a,'no_fts',False))
    return lib.query(a.op,a.value,getattr(a,'chapter',None),a.limit,a.length)


def main():
    p = argparse.ArgumentParser(description='本地笔记库')
    p.add_argument('--library')
    p.add_argument('--json',action='store_true')
    sub = p.add_subparsers(dest='op',required=True)
    sub.add_parser('init').add_argument('--videos',default='Videos')
    sub.add_parser('scan').add_argument('--dry-run',action='store_true',required=True)
    sub.add_parser('index')
    sub.add_parser('rebuild').add_argument('--no-fts',action='store_true')
    for op in ('search','find-source','show','related'):
        q = sub.add_parser(op)
        q.add_argument('value')
        q.add_argument('--limit',type=int,default=5)
        q.add_argument('--length',type=int,default=240)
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
    if a.json:
        print(json.dumps(dict(result,ok=not code,code=code),ensure_ascii=False))
    else:
        for row in result.pop('results',[]):
            print(row['title'],row['path'],row['note_id'],row['chapter'],row['time'] or '')
            print(row['snippet'])
        for name,value in result.items():
            if value or name=='count':
                print(name, ' / '.join(value) if isinstance(value,list) else value)
    return code


if __name__ == '__main__':
    sys.exit(main())
