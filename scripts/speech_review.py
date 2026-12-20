"""Checked subtitles and one local retry for an explicitly disputed span."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from task import safe, write
from transcribe import write_outputs


def seconds(s):
    h, m, sec = s.replace(',', '.').split(':')
    if int(m) >= 60 or float(sec) >= 60:
        raise ValueError(s)
    return int(h)*3600 + int(m)*60 + float(sec)


def subtitles(path):
    rows = []
    previous = -1
    for block in re.split(r'\n\s*\n',path.read_text(encoding='utf-8-sig').strip()):
        lines = block.splitlines()
        if lines and lines[0].isdigit():
            lines.pop(0)
        if not lines or not re.fullmatch(r'\d+:\d\d:\d\d[,.]\d{3} --> \d+:\d\d:\d\d[,.]\d{3}',lines[0]):
            raise ValueError('字幕格式错误，请核对 SRT')
        a,b = map(seconds,lines[0].split(' --> '))
        if a>=b or a<previous:
            raise ValueError('字幕时间无效')
        previous = a
        text = ' '.join(lines[1:]).strip()
        if text:
            rows.append((a,b,text))
    if not rows:
        raise ValueError('字幕没有有效文字')
    return rows


def candidates(segs, start, end):
    rows = []
    for s in segs:
        a,b = max(start,start+s['start']),min(end,start+s['end'])
        if a>=b:
            continue
        text = s['raw'].strip()
        if rows and rows[-1]['text']==text and rows[-1]['end']>a:
            rows[-1]['end'] = max(rows[-1]['end'],b)
        else:
            rows.append(dict(start=a,end=b,text=text))
    return rows


def retry(args):
    a,b = args.retry
    if not 0<=a<b or not args.reason.strip():
        raise ValueError('指定有效区间及存疑原因')
    if not shutil.which('ffmpeg'):
        raise FileNotFoundError('缺少 ffmpeg')
    if not args.input.is_file():
        raise FileNotFoundError(args.input)
    # A work-local exclusive record also survives interruption.
    args.out.mkdir(parents=True, exist_ok=True)
    key = f'retry-{a:.6f}-{b:.6f}'
    write(args.out/(key+'.json'),dict(start=a,end=b,reason=args.reason,status='存疑'))
    print(f'存疑 {a:g}–{b:g}s {args.reason}',flush=True)
    with tempfile.TemporaryDirectory(dir=args.out) as tmp:
        clip = Path(tmp)/'clip.wav'
        subprocess.run(['ffmpeg','-v','error','-ss',str(a),'-i',args.input,
                        '-t',str(b-a),'-ar','16000','-ac','1',clip],check=True)
        cmd = [sys.executable,Path(__file__).with_name('transcribe.py'),clip,
               '--out',tmp,'--model',args.model,'--device',args.device,'--diagnostics',
               '--initial-prompt',args.prompt,'--single-attempt']
        result = subprocess.run(cmd)
        diag = Path(tmp)/'transcript.diagnostics.json'
        if not diag.is_file():
            raise ValueError(f'局部转写失败，退出码 {result.returncode}')
        data = json.loads(diag.read_text(encoding='utf8'))
        rows = candidates(data.pop('segments'),a,b)
        report = dict(start=a,end=b,reason=args.reason,run=data,candidates=rows,
                      status='存疑，候选须人工核对' if rows else '存疑，未识别')
        write(args.out/(key+'.review.json'),report)
        print(json.dumps(report,ensure_ascii=False,indent=2))
        return 0 if rows else 1


def main():
    p = argparse.ArgumentParser()
    p.add_argument('input',type=Path)
    p.add_argument('--out',type=Path,required=True)
    modes = p.add_mutually_exclusive_group(required=True)
    modes.add_argument('--verified-srt',action='store_true')
    modes.add_argument('--retry',type=float,nargs=2,metavar=('START','END'))
    p.add_argument('--reason',default='')
    p.add_argument('--model',default='auto')
    p.add_argument('--device',choices=['auto','cpu','cuda'],default='auto')
    p.add_argument('--prompt',default='')
    args = p.parse_args()
    try:
        args.out = safe(args.out)
        if args.verified_srt:
            rows = subtitles(args.input)
            args.out.mkdir(parents=True)
            write_outputs(rows,args.out,25)
            write(args.out/'transcript.origin.json',dict(source='verified-srt'))
            return 0
        return retry(args)
    except (ValueError,OSError,subprocess.CalledProcessError) as err:
        p.error(str(err))


if __name__ == '__main__':
    sys.exit(main())
