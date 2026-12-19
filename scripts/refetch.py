"""Recover missing frames or populate a new stage from a previous article."""
import argparse
import hashlib
import image_paths
import subprocess
import sys

from frame_clock import frame
import material
import metadata
import quality
import task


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
    if not isinstance(records, dict):
        raise ValueError('images.json 应为逐图记录对象，请先修复')
    raw = a.note.read_bytes()
    _, body = metadata.split(raw.decode('utf8'))
    if a.revision:
        identity = metadata.inspect(a.note, a.library)
        if identity['status'] == 'unsupported':
            raise ValueError('不支持此版本的修订')
        # A standalone legacy revision can point to the exact prior file without
        # assigning an identity to the original or initializing a library.
        previous = identity['note_id'] or 'legacy-' + hashlib.sha256(raw).hexdigest()
        if not source.get('url'):
            raise ValueError('修订需要旧稿 source.json 中的来源链接或本地摘要')
    jobs = {}
    for line in image_paths.prose(body.splitlines()):
        for ref in image_paths.references(line, s):
            if (s/ref).exists() or ref in jobs:
                continue
            match = image_paths.STAMP.fullmatch(ref)
            if not match:
                raise ValueError(f'图片路径缺少有效时间戳，无法补图 {ref}')
            h,m,sec = map(int,match.groups()[:3])
            record = records.get(ref,{})
            if not isinstance(record, dict):
                raise ValueError(f'images.json 记录无效 {ref}')
            t = record.get('seconds',3600*h+60*m+sec)
            if type(t) not in (float, int) or not 0 <= t < float('inf'):
                raise ValueError(f'images.json 时间无效 {ref}')
            jobs[ref] = (t,match[4])
            print(ref,t)
    if a.dry_run or not jobs and not a.revision:
        return

    def copy_revision(info):
        task.write(w/'.revision.json', dict(note_id=previous))
        task.write(w/'source.json', dict(info, mode='revision', source_id=identity['source_id']))
        if (old/'plan.json').exists() and not (w/'plan.json').exists():
            task.write(w/'plan.json', quality.load(old/'plan.json'))
        with (s/a.note.name).open('xb') as out:
            out.write(raw)

    if not jobs:
        copy_revision(source)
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
        copy_revision(dict(info, frame_width=width))
    (s/'images').mkdir(exist_ok=True)
    for ref,(seconds,step) in jobs.items():
        actual = frame(src,seconds,s/ref,width)
        quality.record(s,s/ref,info,actual,step)
    print(f"补图 {len(jobs)} 张，源 {info['height']}P。请核对图注和步骤。")


if __name__=='__main__':
    ap = argparse.ArgumentParser()
    for arg in ('work','stage','note'):
        ap.add_argument(arg)
    ap.add_argument('--input')
    ap.add_argument('--library', type=task.cli_path)
    ap.add_argument('--revision',action='store_true')
    ap.add_argument('--preview',action='store_true')
    ap.add_argument('--min-width',type=int,default=1280)
    ap.add_argument('--dry-run',action='store_true')
    args = ap.parse_args()
    try:
        args.work, args.stage, args.note = map(task.cli_path, (args.work,args.stage,args.note))
        run(args)
    except material.Decision as e:
        print(e,file=sys.stderr)
        sys.exit(3)
    except (ValueError,OSError,KeyError,TypeError,subprocess.CalledProcessError) as e:
        print(e if type(e) is ValueError else '补图失败，请检查来源和时间',file=sys.stderr)
        sys.exit(4)
    finally:
        if getattr(args,'cleanup',False):
            task.cleanup(args.work)
