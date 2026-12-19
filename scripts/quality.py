"""Separate file validity, native resolution and visual review."""
import hashlib
import json
import math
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


def dimensions(value):
    return (isinstance(value, list) and len(value) == 2
            and all(type(n) is int and n > 0 for n in value))


def check_record(item, path, output, cap):
    if not isinstance(item, dict):
        raise ValueError('记录应为对象')
    native = item.get('native')
    if not dimensions(native):
        raise ValueError('native 需要两个正整数')
    w, h = native
    crop = item.get('crop')
    if crop is None:
        crop = [0, 0, w, h]
    if not (isinstance(crop, list) and len(crop) == 4 and all(type(n) is int for n in crop)):
        raise ValueError('crop 需要四个整数或 null')
    x, y, cw, ch = crop
    if not (0 <= x < x+cw <= w and 0 <= y < y+ch <= h):
        raise ValueError('crop 裁切越界')
    upscaled = output[0] > cw or output[1] > ch
    if not dimensions(item.get('output')) or item['output'] != list(output):
        raise ValueError('output 与图片尺寸不符')
    if item.get('upscaled') is not upscaled:
        raise ValueError('upscaled 与实际放大情况不符')
    if item.get('sha256') != hashlib.sha256(path.read_bytes()).hexdigest():
        raise ValueError('sha256 与图片摘要不符')
    seconds = item.get('seconds')
    finite = type(seconds) is int or (type(seconds) is float and math.isfinite(seconds))
    if not finite or seconds < 0:
        raise ValueError('seconds 需要非负有限数')
    if not cap or int(cap[1])*60 + int(cap[2]) != int(seconds):
        raise ValueError('缺少对应时间的图注')
    if item.get('review', 'pending') not in ('pending', 'verified', 'unreadable'):
        raise ValueError('review 状态无效')
    for key in ('step', 'evidence'):
        if not isinstance(item.get(key, ''), str):
            raise ValueError(f'{key} 需要字符串')
    verified = (item.get('review') == 'verified' and bool(item.get('step', '').strip())
                and bool(item.get('evidence', '').strip()))
    return native, upscaled, verified


def assess(base, work, config, sizes, captions, fails):
    source = load(work/'source.json')
    try:
        items = load(base/'images.json')
        if not isinstance(items, dict):
            raise ValueError('顶层应为对象')
    except (ValueError, OSError, RecursionError) as exc:
        fails.append(f'images.json 无法读取（{exc}），请修复或重新选图生成记录')
        items = None
    policy = config.get('delivery', {})
    target = policy.get('height',source.get('requested_height',1080))
    choice = policy.get('choice',source.get('choice','original'))
    if source.get('choice') in ('preview','text'):
        choice = source['choice']
    rows = []
    for ref in sorted((items or {}).keys() - sizes.keys()):
        fails.append(f'images.json 多余记录 {ref}，请核对正文引用与图片')
    required = items is None or bool(items) or 'requested_height' in source
    for ref, output in sizes.items():
        cap = captions.get(ref)
        native, upscaled, reviewed = None, None, False
        height = None
        if required:
            try:
                if items is None or ref not in items:
                    raise ValueError('缺少逐图记录')
                native, upscaled, reviewed = check_record(items[ref], base/ref, output, cap)
                height = native[1]
            except (ValueError, OSError) as exc:
                fails.append(f'{ref}：{exc}，请核对 images.json 或重新选图后复核')
        else:
            # 旧稿只有整片尺寸时，按原规则估算放大情况，不推断已复核。
            size = [int(source.get(k) or 0) for k in ('width', 'height')]
            height = size[1]
            if dimensions(size):
                native = size
                upscaled = output[0] > size[0] or output[1] > size[1]
        if height and cap and int(cap[4]) != height:
            fails.append(f'{ref} 图注 {cap[4]}P 与来源 {height}P 不符')
            reviewed = False
        rows.append(dict(path=ref, native=native, output=output, upscaled=upscaled,
                         verified=reviewed))
    known = rows and all(r['native'] for r in rows)
    met = all(r['native'][1]>=target for r in rows) if known else None
    verified = bool(rows) and all(r['verified'] for r in rows)
    visual = config.get('kind') in ('tutorial','math-code') or bool(rows)
    complete = choice == 'original' and (not visual or (met is True and verified))
    return dict(choice=choice,requested_height=target,target_met=met,verified=verified,
                original_complete=complete and not fails,images=rows)
