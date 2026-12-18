"""B4.4.1 only. Check an explicitly chosen source, never infer playback rights."""
import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

from PIL import Image

import downloader
import material
from refetch import frame
import task

SAMPLE = 'https://www.bilibili.com/video/BV1LhjozjEqS/?p=1'
REPO = Path(__file__).resolve().parents[1]
POINT = 2764


def version(tool):
    if tool == 'yt-dlp':
        return downloader.checked()[1]
    option = '-version'
    return subprocess.check_output([tool,option],text=True,stderr=subprocess.DEVNULL).splitlines()[0]


def verify(locator, work, level, report):
    tools = ['ffmpeg','ffprobe']
    if locator == SAMPLE:
        tools.append('yt-dlp')
    report['tools'] = {name:version(name) for name in tools}
    report['stage'] = 'probe'
    meta = material.probe(locator)
    report['source'] = {k:v for k,v in meta.items() if k not in ('title','embedded')}
    if level not in meta['levels']:
        return 'level_unavailable'
    if meta['kind'] == 'anonymous' and (meta['url'] != SAMPLE or meta['part'] != 1):
        return 'source_mismatch'
    report['stage'] = 'obtain'
    src, info = material.acquire_probed(locator,meta,work,level,'original',level=level)
    report['stream'] = {k:info[k] for k in ('width','height','duration','start','embedded')}
    if info['height'] != level or info['width'] < {1080:1920,720:1280}[level]:
        return 'size_mismatch'
    # Loose screen for recuts. Exact alignment and native detail still need review.
    if abs(info['duration']-3574.76)>1 or abs(info['start'])>.1:
        return 'timeline_review'
    dst = work/'46-04.jpg'
    report['stage'] = 'decode'
    actual = frame(src,POINT,dst)
    with Image.open(dst) as im:
        im.load()
        report['decoded'] = dict(seconds=actual,width=im.width,height=im.height)
        if im.size != (info['width'],info['height']):
            return 'size_mismatch'
    if not 0 <= actual-POINT <= .1:
        return 'timeline_review'
    return 'decoded_pending_visual_review'


def run(locator, work, level):
    work = task.safe(os.path.abspath(work))
    if work.is_relative_to(REPO):
        raise ValueError('请在仓库外使用新目录')
    task.init(work)
    report = dict(date=datetime.now().astimezone().isoformat(timespec='seconds'),
                  platform=platform.system(),sample=SAMPLE,requested_height=level,
                  access='anonymous' if locator==SAMPLE else 'local',
                  player='untested',subtitle_review='untested',content_review='untested',
                  decoded=None,status='error',stage='dependencies')
    try:
        report['status'] = verify(locator,work,level,report)
    except SystemExit as error:
        if error.code != 2:
            raise
        report['status'] = 'dependencies_failed'
    except material.Decision:
        report['status'] = 'selection_required'
    except KeyboardInterrupt:
        report['status'] = 'cancelled'
    except (ValueError,KeyError,IndexError,TypeError,OSError,subprocess.SubprocessError):
        report['status'] = report['stage']+'_failed'
    finally:
        if any(work.glob('.owned-*.json')):
            task.cleanup(work)
        task.write(work/'report.json',report)
    return report


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument('--anonymous',action='store_true',help='仅本次复查指定教程第 1 P')
    group.add_argument('--local',type=Path,help='有权使用的本地文件')
    p.add_argument('--level',type=int,default=1080,choices=(720,1080))
    p.add_argument('work',type=Path)
    args = p.parse_args()
    try:
        result = run(SAMPLE if args.anonymous else str(args.local.absolute()),
                     args.work,args.level)
    except (ValueError,OSError):
        p.error('请使用仓库外不存在的可写目录，避免符号链接')
    print(json.dumps(result,ensure_ascii=False,indent=2))
    status = result['status']
    if status == 'decoded_pending_visual_review':
        print('已解码，仍需核对画面内容和原生清晰度。',file=sys.stderr)
        sys.exit(0)
    print('已停止，未确认可用高清片源。可另选本地原片或暂停。',file=sys.stderr)
    sys.exit({'dependencies_failed':2,'cancelled':130,'level_unavailable':3,'selection_required':3}.get(status,4))
