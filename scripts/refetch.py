"""Recover missing frames or populate a new stage from a previous article."""
import argparse
import re
import subprocess
import sys

import frame_clock
import material
import quality
import task


def frame(src, seconds, dst, width=None):
    filters = 'showinfo' + (f',scale={width}:-2' if width else '')
    result = subprocess.run(['ffmpeg','-nostdin','-v','info','-n','-ss',str(seconds),
                             '-i',src,'-map','0:v:0','-frames:v','1','-vf',filters,
                             '-q:v','2',dst],check=True,capture_output=True)
    pts = next(frame_clock.times(result.stderr.decode(errors='replace').splitlines()),None)
    if not dst.is_file() or pts is None:
        raise ValueError('指定时刻没有画面')
    return round(seconds+float(pts),9)


def run(a):
    w,s = a.work,a.stage
    task.check(w,s)
    old = a.note.parent
    if a.revision:
        if old == s or any(s.iterdir()) or (w/'source.json').exists():
            raise ValueError('修订需要新 WORK 和空 STAGE')
    elif old != s:
        raise ValueError('正文必须在 STAGE')
    source = quality.load((old if a.revision else w)/'source.json')
    records = quality.load(old/'images.json')
    body = a.note.read_text(encoding='utf8')
    jobs = {}
    for ref in re.findall(r'!\[[^\]]*\]\((images/[^)]+)\)',body):
        match = re.fullmatch(r'images/\d+-(\d+)-(\d\d)-(\d\d)-([^/\\]+)\.jpg',ref)
        if not match:
            raise ValueError('图片路径或时间戳不合法')
        if not (s/ref).exists():
            h,m,sec = map(int,match.groups()[:3])
            t = records.get(ref,{}).get('seconds',3600*h+60*m+sec)
            jobs[ref] = (t,match[4])
            print(ref,t)
    if a.dry_run or not jobs:
        return
    locator = a.input or source['url']
    if locator.startswith('local:'):
        raise material.Decision('请用 --input 提供只读本地原片')
    policy = quality.load(w/'plan.json').get('delivery',{})
    target = policy.get('height',source.get('requested_height',1080))
    a.cleanup = True
    src,info = material.acquire(locator,w,target,'preview' if a.preview else 'original')
    material.match(source,info)
    width = max(a.min_width,1920)
    if a.revision:
        task.write(w/'source.json',dict(info,mode='revision',frame_width=width))
        if (old/'plan.json').exists() and not (w/'plan.json').exists():
            task.write(w/'plan.json',quality.load(old/'plan.json'))
        with (s/a.note.name).open('xb') as out:
            out.write(a.note.read_bytes())
    (s/'images').mkdir(exist_ok=True)
    for ref,(seconds,step) in jobs.items():
        actual = frame(src,seconds,s/ref,width)
        quality.record(s,s/ref,info,actual,step)
    print(f"补图 {len(jobs)} 张，源 {info['height']}P。请核对图注和步骤。")


if __name__=='__main__':
    ap = argparse.ArgumentParser()
    for arg in ('work','stage','note'):
        ap.add_argument(arg,type=task.safe)
    ap.add_argument('--input')
    ap.add_argument('--revision',action='store_true')
    ap.add_argument('--preview',action='store_true')
    ap.add_argument('--min-width',type=int,default=1280)
    ap.add_argument('--dry-run',action='store_true')
    args = ap.parse_args()
    try:
        run(args)
    except material.Decision as e:
        print(e,file=sys.stderr)
        sys.exit(3)
    except (ValueError,OSError,KeyError,subprocess.CalledProcessError) as e:
        print(e if type(e) is ValueError else '补图失败，请检查来源和时间',file=sys.stderr)
        sys.exit(4)
    finally:
        if getattr(args,'cleanup',False):
            task.cleanup(args.work)
