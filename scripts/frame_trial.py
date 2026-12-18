"""Create a read-only comparison set, separate from any published article."""
import argparse
import json
import os
import sys
from PIL import Image, ImageOps

import material
from refetch import frame
import task


def sheet(files, width, dest):
    with Image.open(files[0]) as first:
        height = round(first.height*width/first.width)
    out = Image.new('RGB',(2*width,2*height))
    for i,path in enumerate(files):
        with Image.open(path) as im:
            out.paste(ImageOps.contain(im,(width,height)),(i%2*width,i//2*height))
    out.save(dest)


def trial(locator, work, level, times, width, extra):
    task.init(work)
    try:
        src, info = material.acquire(locator,work,1080,'preview',level=level)
        if info['height']!=level or max(times+extra)>=info['duration']:
            raise ValueError('档位不符或时间越界')
        files = []
        actual = {}
        for seconds in times+extra:
            file = work/f'{seconds//60:02}-{seconds%60:02}.jpg'
            actual[file.name] = frame(src,seconds,file)
            files.append(file)
        sheet(files[:4],width,work/'display.png')
        sheet(files[:4],info['width'],work/'native.png')
        task.write(work/'source.json',dict(info,seconds=times,display_width=width,actual=actual,upscaled=False))
        print(json.dumps(info,ensure_ascii=False))
    finally:
        task.cleanup(work)


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('locator')
    p.add_argument('work',type=lambda path:task.safe(os.path.abspath(path)))
    p.add_argument('--preview-level',required=True,type=int)
    p.add_argument('--seconds',nargs=4,type=int,default=[418,921,1808,2764])
    p.add_argument('--width',type=int,default=760)
    p.add_argument('--extra',nargs='+',type=int,default=[])
    a = p.parse_args()
    if min(a.seconds+a.extra)<0 or len(set(a.seconds+a.extra))<4+len(a.extra) or a.width<=0:
        p.error('需要四个不同的非负秒数及正宽度')
    try:
        trial(a.locator,a.work,a.preview_level,a.seconds,a.width,a.extra)
    except material.Decision as e:
        print(e,file=sys.stderr)
        sys.exit(3)
    except (ValueError,OSError) as e:
        print(e,file=sys.stderr)
        sys.exit(4)
