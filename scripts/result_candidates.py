"""Offline B6.3 experiment. Suggestions require independent visual review."""
import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time

try:
    import PIL
    from PIL import Image, ImageChops
    import frame_clock
    from plan import LIMITS
    import refetch
    import task
except ImportError as exc:
    raise SystemExit(2) from exc

RULES = dict(pixel=32, tiles=8, minimum_pixels=48, local_min=.012,
             stable_max=.008, global_max=.30, covered=.85, settle=.5)


def can_show(lines, kind):
    """Pre-display check only. Callers log each actual display separately."""
    counts = Counter()
    for line in lines:
        fields = line.split()
        if len(fields) < 2 or fields[0] not in ('sheet','frame','crop'):
            return False
        counts[fields[0]] += 1
    return (kind in ('frame','crop') and counts[kind] < LIMITS[kind]
            and sum(counts.values()) < LIMITS['total'])


def valid_time(t):
    return type(t) in (float, int) and math.isfinite(t) and t >= 0


def requests(path, duration):
    seen = set()
    with path.open(encoding='utf8') as f:
        for n,line in enumerate(f,1):
            row = json.loads(line)
            if not isinstance(row,dict) or set(row)-{'id','seconds','end','question','roi'}:
                raise ValueError
            for key in ('id','question'):
                v = row[key]
                if not isinstance(v,str) or not v.strip() or re.search(
                        r'://|(?:^|\s)/|[A-Za-z]:[\\/]|(?:token|password|signature)=',v,re.I):
                    raise ValueError
            end = row.get('end',duration)
            start = row['seconds']
            if (not valid_time(start) or not valid_time(end) or not start < end <= duration
                    or row['id'] in seen):
                raise ValueError
            seen.add(row['id'])
            if 'roi' in row:
                roi = row['roi']
                if (not isinstance(roi,list) or len(roi)!=4
                        or any(type(i)!=int or i<0 for i in roi) or min(roi[2:])==0):
                    raise ValueError
            yield n,row
    if not seen:
        raise ValueError


def changes(a,b,roi):
    """Fraction of pixels with a significant change in any RGB channel."""
    if a.size != b.size:
        raise ValueError
    r,g,blue = ImageChops.difference(a,b).split()
    mask = ImageChops.lighter(ImageChops.lighter(r,g),blue).point(
        lambda v: int(v >= RULES['pixel']))
    w,h = mask.size
    total = count = mask.histogram()[1]
    grid = min(w,h,RULES['tiles'])
    peak = mask.convert('F').resize((grid,grid),Image.Resampling.BOX).getextrema()[1]
    local = peak
    if roi:
        x,y,rw,rh = roi
        count = mask.crop((x,y,x+rw,y+rh)).histogram()[1]
        local = count/(rw*rh)
    return dict(local=local,peak=peak, global_fraction=total/(w*h), pixels=count)


def assess(base, candidate, check, roi):
    change = changes(base,candidate,roi)
    drift = changes(candidate,check,roi)
    after = changes(base,check,roi)
    if max(m['global_fraction'] for m in (change,drift,after)) >= RULES['global_max']:
        reason = 'switch'
    elif roi and max(change['local'],after['local']) >= RULES['covered']:
        reason = 'occlusion'
    elif change['pixels'] < RULES['minimum_pixels'] or change['local'] < RULES['local_min']:
        reason = 'unchanged'
    elif max(drift['local'], drift['peak']) > RULES['stable_max'] or after['local'] < RULES['local_min']:
        reason = 'editing'
    else:
        reason = 'eligible'
    return dict(change=change,drift=drift,after=after,reason=reason)


def sample(video, target, path, tick):
    # ffmpeg rounds -ss to stream ticks. Round the result back to that
    # grid so sub-tick requests for the same frame share one timestamp.
    try:
        raw = refetch.frame(video,target,path)
    except (ValueError,subprocess.CalledProcessError):
        # A last frame can end well after its PTS. Only treat a failed
        # seek as EOF when a clean independent probe confirms the gap.
        probe = subprocess.run([
            'ffprobe','-v','error','-select_streams','v:0','-show_frames',
            '-show_entries','frame=best_effort_timestamp','-of','json',video
        ],check=True,capture_output=True)
        frames = json.loads(probe.stdout)['frames']
        if probe.stderr or not frames:
            raise
        times = [f['best_effort_timestamp'] for f in frames]
        if (max(times)-min(times))*tick >= target-tick/2:
            raise
        return None,None
    actual = round(round(raw/tick)*tick,9)
    if not valid_time(actual):
        raise ValueError
    with Image.open(path) as img:
        return actual,img.convert('RGB')


def search(video, row, duration, offsets, folder, n, scratch, tick):
    start = row['seconds']
    end = row.get('end',duration)
    roi = row.get('roi')
    original = folder/f'{n:04d}-original.jpg'
    t,base = sample(video,start,original,tick)
    if base is not None and roi and (roi[0]+roi[2]>base.width or roi[1]+roi[3]>base.height):
        raise ValueError
    attempts = []
    result = dict(request=row,status='no_candidate',path=None,seconds=None,
                  original=dict(seconds=t,path=original.name,size=base.size if base else None),
                  attempts=attempts,reason='boundary')
    if t is None or not start <= t < end:
        original.unlink(missing_ok=True)
        result['original']['path'] = None
        return result
    seen = {t}
    choices = []
    for i,offset in enumerate(offsets):
        target = round(start+offset,9)
        follow = round(target+RULES['settle'],9)
        entry = dict(target=target,check_target=follow,actual=None,check_actual=None,
                     reason='boundary')
        attempts.append(entry)
        if target < start or follow >= end:
            break
        path = scratch/f'{n}-{i}.jpg'
        u,candidate = sample(video,target,path,tick)
        entry['actual'] = u
        if u is None or not start <= u < end:
            break
        if u in seen:
            entry['reason'] = 'duplicate'
            continue
        seen.add(u)
        v,check = sample(video,follow,scratch/f'{n}-{i}-check.jpg',tick)
        entry['check_actual'] = v
        if v is None or not start <= v < end:
            break
        if v <= u:
            entry['reason'] = 'duplicate'
            continue
        entry.update(assess(base,candidate,check,roi))
        reason = entry['reason']
        if reason in ('switch','occlusion'):
            result['reason'] = reason
            break
        if reason == 'eligible':
            drift = max(entry['drift']['local'],entry['drift']['peak'])
            choices.append((drift,-entry['change']['local'],u,path,entry))
        elif result['reason'] != 'editing':
            result['reason'] = reason
    if choices:
        _,_,u,path,winner = min(choices)
        chosen = folder/f'{n:04d}-suggested.jpg'
        shutil.copyfile(path,chosen)
        winner['reason'] = 'selected'
        result.update(status='suggested',path=chosen.name,seconds=u,
                      reason='min_drift_max_change_earliest')
    return result


def digest(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):
            h.update(chunk)
    return h.hexdigest()


def canonical(raw):
    p = task.safe(raw)
    if str(p) != raw or str(p.resolve()) != raw:
        raise ValueError
    return p


def run(args):
    started = time.monotonic()
    video,source,out = map(canonical,(args.video,args.requests,args.output))
    if (not video.is_file() or not source.is_file() or out.exists()
            or Path(__file__).resolve().parents[1] in out.parents):
        raise ValueError
    versions = dict(python=platform.python_version(),pillow=PIL.__version__)
    for tool in ('ffmpeg','ffprobe'):
        versions[tool] = subprocess.check_output([tool,'-version'],text=True).split()[2]
    fingerprints = [task.fingerprint(p) for p in (video,source)]
    duration = frame_clock.duration(video)
    if not valid_time(duration) or not duration:
        raise ValueError
    tick = float(Fraction(subprocess.check_output([
        'ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=time_base',
        '-of','csv=p=0',video],text=True,stderr=subprocess.DEVNULL).strip()))
    if not math.isfinite(tick) or tick <= 0:
        raise ValueError
    offsets = sorted(set(args.offsets))
    counts = Counter()
    originals = 0
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        scratch = Path(tmp)
        folder = scratch/'ready'
        folder.mkdir()
        with (folder/'manifest.jsonl').open('x',encoding='utf8') as f:
            for n,row in requests(source,duration):
                try:
                    record = search(video,row,duration,offsets,folder,n,scratch,tick)
                except (ValueError,OSError,subprocess.SubprocessError):
                    print('处理失败 ID',json.dumps(row['id']),file=sys.stderr)
                    raise
                originals += record['original']['seconds'] is not None
                counts[record['status']] += 1
                print(json.dumps(record,ensure_ascii=False,allow_nan=False),file=f)
        hashes = dict(video=digest(video),requests=digest(source),script=digest(Path(__file__)))
        if fingerprints != [task.fingerprint(p) for p in (video,source)]:
            raise ValueError
        decoded = len(list(scratch.glob('*.jpg'))) + originals
        task.write(folder/'run.json',dict(sha256=hashes,versions=versions,duration=duration,tick=tick,
                   offsets=offsets,rules=RULES,counts=counts,decoded=decoded,
                   elapsed=time.monotonic()-started))
        task.safe(out).mkdir(mode=0o700)
        for file in sorted(folder.iterdir()):
            with file.open('rb') as src, (out/file.name).open('xb') as dst:
                shutil.copyfileobj(src,dst)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('video','requests','output'):
        parser.add_argument(name)
    parser.add_argument('--offsets',type=float,nargs='+',default=[1,2,4,6])
    args = parser.parse_args()
    if any(not valid_time(i) or not i for i in args.offsets):
        parser.error('偏移必须为有限正数')
    if not all(shutil.which(tool) for tool in ('ffmpeg','ffprobe')):
        parser.error('缺少 ffmpeg 或 ffprobe')
    try:
        run(args)
    except (ValueError,KeyError,IndexError,ArithmeticError,OSError,subprocess.SubprocessError):
        print('请检查路径、JSONL、素材与解码。禁止使用不完整输出评分。',file=sys.stderr)
        return 4
    return 0


if __name__ == '__main__':
    sys.exit(main())
