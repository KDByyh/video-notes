"""Optional local JSONL archive, kept outside the published note."""
import argparse
import json
import math
from pathlib import Path
import re
import sys
from task import safe


def segments(path):
    if path.name.endswith('.diagnostics.json'):
        for s in json.loads(path.read_text(encoding='utf8'))['segments']:
            yield dict(start=s['start'],end=s['end'],kind='asr',
                       raw=s['raw'],text=s['text'])
        return
    origin = path.with_name('transcript.origin.json')
    kind = 'processed'
    if origin.is_file() and json.loads(origin.read_text(encoding='utf8'))['source']=='verified-srt':
        kind = 'verified-srt'
    for line in path.read_text(encoding='utf8').splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        m = re.fullmatch(r'\[([\d.]+)-([\d.]+)\] (.+)',line)
        if not m:
            raise ValueError('无效转写行')
        yield dict(start=float(m[1]),end=float(m[2]),kind=kind,text=m[3])


def valid_interval(row):
    return (isinstance(row,dict)
            and all(type(row.get(k)) in (float,int) and math.isfinite(row[k]) for k in ('start','end'))
            and 0 <= row['start'] < row['end'])


def archive(source, transcript, target):
    info = json.loads(source.read_text(encoding='utf8'))
    origin = dict(source=info['url'])
    for key in ('part','source_id'):
        if info.get(key) is not None:
            origin[key] = info[key]
    rows = list(segments(transcript))
    if not rows or not origin['source'] or not all(map(valid_interval,rows)):
        raise ValueError('缺少可用的转写或来源')
    with safe(target).open('x',encoding='utf8') as out:
        for s in rows:
            print(json.dumps(dict(s,**origin),ensure_ascii=False),file=out)


def lookup(path, start, end):
    if not path.is_file():
        return
    with path.open(encoding='utf8') as f:
        for line in f:
            s = json.loads(line)
            if not valid_interval(s):
                raise ValueError('无效转写区间')
            if s['start']<end and s['end']>start:
                yield s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('archive',type=Path)
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument('--store',nargs=2,type=Path,metavar=('SOURCE_JSON','TRANSCRIPT'))
    group.add_argument('--range',nargs=2,type=float,metavar=('START','END'))
    args = ap.parse_args()
    try:
        path = safe(args.archive)
        if args.store:
            archive(*args.store,path)
            return 0
        a,b = args.range
        if not 0<=a<b or not math.isfinite(b):
            ap.error('需原片起止秒数')
        found = False
        for row in lookup(path,a,b):
            print(json.dumps(row,ensure_ascii=False))
            found = True
        if found:
            return 0
        print('没有该段转写证据。请查笔记时间轴、相对路径截图及原片。', file=sys.stderr)
        return 1
    except (OSError,ValueError,KeyError,TypeError,OverflowError) as err:
        ap.error(str(err))


if __name__ == '__main__':
    sys.exit(main())
