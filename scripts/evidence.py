"""Optional local JSONL archive, kept outside the published note."""
import argparse
import json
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


def archive(source, transcript, target):
    url = json.loads(source.read_text(encoding='utf8'))['url']
    rows = list(segments(transcript))
    if not rows or not url or any(not 0<=s['start']<s['end'] for s in rows):
        raise ValueError('缺少可用的转写或来源')
    with safe(target).open('x',encoding='utf8') as out:
        for s in rows:
            print(json.dumps(dict(s,source=url),ensure_ascii=False),file=out)


def lookup(path, start, end):
    if not path.is_file():
        return
    with path.open(encoding='utf8') as f:
        for line in f:
            s = json.loads(line)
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
        if not 0<=a<b:
            ap.error('需原片起止秒数')
        found = False
        for row in lookup(path,a,b):
            print(json.dumps(row,ensure_ascii=False))
            found = True
        if found:
            return 0
        print('没有该段转写证据。请查笔记时间轴、相对路径截图及原片。', file=sys.stderr)
        return 1
    except (OSError,ValueError,KeyError,TypeError) as err:
        ap.error(str(err))


if __name__ == '__main__':
    sys.exit(main())
