"""Separate file validity, native resolution and visual review."""
import hashlib
import json
import os
import tempfile
from PIL import Image
import task


def load(path):
    path = task.safe(path)
    return json.loads(path.read_text(encoding='utf8')) if path.exists() else {}


def record(stage, file, source, seconds, step):
    if not source.get('height'):
        return
    path = task.safe(stage/'images.json')
    items = load(path)
    with Image.open(file) as image:
        output = list(image.size)
    native = [int(source[k]) for k in ('width','height')]
    items[file.relative_to(stage).as_posix()] = dict(
        seconds=seconds, native=native, output=output, crop=None,
        upscaled=any(a>b for a,b in zip(output,native)), step=step,
        review='pending', evidence='', sha256=hashlib.sha256(file.read_bytes()).hexdigest())
    with tempfile.NamedTemporaryFile('w', dir=stage, delete=False, encoding='utf8') as f:
        json.dump(items,f,ensure_ascii=False,indent=2)
    os.replace(f.name,path)


def assess(base, work, config, sizes, captions, fails):
    source = load(work/'source.json')
    items = load(base/'images.json')
    policy = config.get('delivery', {})
    target = policy.get('height',source.get('requested_height',1080))
    choice = policy.get('choice',source.get('choice','original'))
    if source.get('choice') in ('preview','text'):
        choice = source['choice']
    rows = []
    if set(items)-set(sizes):
        fails.append('逐图记录与正文不一致')
    for ref, output in sizes.items():
        item = items.get(ref)
        native = [int(source.get(k) or 0) for k in ('width','height')]
        reviewed = False
        if item:
            native = item['native']
            w,h = native
            crop = item.get('crop') or [0,0,w,h]
            x,y,cw,ch = crop
            if not (0 <= x < x+cw <= w and 0 <= y < y+ch <= h):
                fails.append(f'裁切越界 {ref}')
            if (item['output'] != list(output) or
                    item['upscaled'] != (output[0]>cw or output[1]>ch) or
                    item['sha256'] != hashlib.sha256((base/ref).read_bytes()).hexdigest()):
                fails.append(f'图片与逐图记录不符 {ref}')
            reviewed = bool(item.get('step') and item.get('review')=='verified'
                            and item.get('evidence','').strip())
        elif items or source.get('requested_height'):
            fails.append(f'缺少逐图记录 {ref}')
        else:
            cw,ch = native
        cap = captions.get(ref)
        if native[1] and cap and int(cap[4]) != native[1]:
            fails.append(f'{ref} 图注 {cap[4]}P 与来源 {native[1]}P 不符')
        if item and (not cap or int(cap[1])*60+int(cap[2]) != int(item['seconds'])):
            fails.append(f'缺少对应时间的图注 {ref}')
        rows.append(dict(path=ref,native=native if all(native) else None,output=output,
                         upscaled=(output[0]>cw or output[1]>ch) if cw and ch else None,
                         verified=reviewed))
    known = rows and all(r['native'] for r in rows)
    met = all(r['native'][1]>=target for r in rows) if known else None
    verified = bool(rows) and all(r['verified'] for r in rows)
    visual = config.get('kind') in ('tutorial','math-code') or (not config and bool(rows))
    complete = choice == 'original' and (not visual or (met is True and verified))
    return dict(choice=choice,requested_height=target,target_met=met,verified=verified,
                original_complete=complete and not fails,images=rows)
