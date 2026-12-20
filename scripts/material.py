"""Anonymous or read-only local media. Keep private locators out of artifacts."""
import argparse
import datetime
import hashlib
import json
import os
import re
from pathlib import Path
import downloader
import subprocess
import sys
from urllib.parse import parse_qs, urlsplit
from public_source import public_url, public_title

import frame_clock
import quality
import task


class Decision(ValueError):
    pass


def local_id(path):
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            digest.update(block)
    return 'local:'+digest.hexdigest()


def remote(url, *options, cwd=None):
    command, _ = downloader.checked()
    run = subprocess.run([*command,
                          *options,'--',url],cwd=cwd,capture_output=True,encoding='utf8',errors='replace')
    if run.returncode:
        raise ValueError('匿名探测或下载失败，可重试或改用本地文件')
    return run.stdout.strip()


def inspect(src, *, allow_audio=False):
    data = json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries',
        'stream=codec_type,width,height,start_time:stream_disposition=attached_pic:format=duration','-of','json',src],stderr=subprocess.DEVNULL))
    video = next((s for s in data['streams'] if s['codec_type']=='video'
                  and not s.get('disposition',{}).get('attached_pic')),None)
    if not video and allow_audio and any(s['codec_type']=='audio' for s in data['streams']):
        duration = float(data.get('format',{}).get('duration',0))
        if not 0 < duration < float('inf'):
            raise ValueError('音频时长异常')
        return dict(kind='audio',levels=[],duration=duration,subtitle_source='none')
    if not video:
        raise ValueError('无视频轨道')
    duration = frame_clock.duration(src)
    if duration <= 0:
        raise ValueError('时长异常')
    return dict(width=video['width'],height=video['height'],duration=duration,
                start=float(video.get('start_time',0)),
                embedded=any(s['codec_type']=='subtitle' for s in data['streams']))


def probe(locator):
    if not locator.startswith(('http://','https://')):
        path = Path(locator).resolve(strict=True)
        if not path.is_file():
            raise ValueError('无本地文件')
        info = dict(url=local_id(path),title='本地素材',part=None,kind='local')
        if path.suffix.lower() in ('.srt','.vtt','.ass'):
            if not path.stat().st_size:
                raise ValueError('字幕为空')
            return dict(info,levels=[],subtitle_source='local',kind='subtitle')
        info.update(inspect(path, allow_audio=True))
        if info['kind']=='audio':
            return info
        return dict(info,levels=[info['height']],subtitle_source='embedded' if info['embedded'] else 'none')
    url = public_url(locator)
    data = json.loads(remote(locator,'--skip-download','--simulate','--write-subs','--write-auto-subs','-J'))
    if data.get('_type') in ('playlist','multi_video'):
        raise Decision('请指定目标分集')
    levels = sorted({f['height'] for f in data.get('formats',[]) if f.get('height')
                     and f.get('vcodec')!='none' and not f.get('has_drm')})
    def available(k):
        return any(v for name,v in (data.get(k) or {}).items() if name.lower()!='danmaku')
    subs = 'platform' if available('subtitles') else 'automatic' if available('automatic_captions') else 'none'
    languages = sorted({name for k in ('subtitles','automatic_captions')
                        for name, tracks in (data.get(k) or {}).items()
                        if tracks and name.lower() != 'danmaku'
                        and re.fullmatch(r'[A-Za-z]{2,3}(?:-[A-Za-z0-9]{2,8})*', name)})
    part = int(parse_qs(urlsplit(url).query).get('p',['1'])[0])
    return dict(url=url,kind='anonymous',yt_dlp_version=downloader.checked()[1],
                title=public_title(data.get('title') or ''),part=part,
                bvid=urlsplit(url).path.split('/video/')[-1].split('/')[0] if '/video/' in url else '',
                levels=levels,subtitle_source=subs,subtitle_languages=languages,
                danmaku=bool((data.get('subtitles') or {}).get('danmaku')))


def decide(info, target, choice, work=None):
    height = info.get('height') or max(info['levels'],default=0)
    if height < target and choice != 'preview':
        message = (f'当前 {height}P，目标 {target}P，小字可能无法辨认。可提供本地高清、'
                   '改用文字摘要、明确选择本次低清预览或暂停。')
        if work:
            task.write(work/'decision.json',dict(info,state='pending',reason=message))
        raise Decision(message)


def acquire(locator, work, target, choice, keep=False, level=None, pending=False):
    return acquire_probed(locator,probe(locator),work,target,choice,keep,level,pending)


def acquire_probed(locator, metadata, work, target, choice, keep=False, level=None, pending=False):
    info = metadata.copy()
    info.update(requested_height=target,choice=choice,
                fetched_at=datetime.datetime.now().isoformat(timespec='seconds'))
    if choice=='text':
        return None,dict(info,degradation='仅文字，缺少画面证据')
    if not info['levels']:
        raise Decision('没有可用视频，请选择文字或提供本地视频')
    decide(info,target,choice,work if pending else None)
    if info['kind']=='local':
        src = Path(locator).resolve(strict=True)
    else:
        selected = level or min(info['levels'],key=lambda h:(h<target,abs(h-target)))
        if selected not in info['levels']:
            raise Decision('所选档位不可用')
        import tempfile
        cache = Path(tempfile.mkdtemp(dir=work,prefix='download-'))
        name = remote(locator,'-f',f'bv*[height={selected}]','--print','after_move:filepath',
                      '-o','video.%(ext)s',cwd=cache)
        src = task.safe(cache/name)
        src.relative_to(cache)
        task.record(work,src,'download',keep)
        info.update(inspect(src))
        if info['embedded'] and info['subtitle_source']=='none':
            info['subtitle_source']='embedded'
    decide(info,target,choice,work if pending else None)
    info['degradation'] = '原生画质低于请求' if info['height']<target else ''
    return src, info


def match(original, new):
    if (original['url'] != new['url'] or original.get('part',new['part'])!=new['part']
            or abs(float(original['duration'])-new['duration'])>.1
            or abs(float(original.get('start',0))-new['start'])>.001):
        raise Decision('来源、分集或时间轴不一致，禁止复用')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('input')
    ap.add_argument('--work',type=task.safe)
    ap.add_argument('--mode')
    ap.add_argument('--width',type=int)
    args = ap.parse_args()
    w = args.work
    if not w:
        print(json.dumps(probe(args.input),ensure_ascii=False,indent=2))
        return
    task.read(w)
    policy = quality.load(w/'plan.json').get('delivery',{})
    choice = policy.get('choice','original')
    if os.getenv('ALLOW_LOWRES')=='1' and not policy:
        choice='preview'
    src, info = acquire(args.input,w,policy.get('height',1080),choice,
                        os.getenv('KEEP_VIDEO')=='1',pending=True)
    info.update(mode=args.mode,frame_width=args.width if src else None)
    task.write(w/'source.json',info)
    if src:
        print(src)


if __name__=='__main__':
    try:
        main()
    except Decision as e:
        print(e,file=sys.stderr)
        sys.exit(3)
    except (OSError,ValueError,KeyError,IndexError,subprocess.CalledProcessError) as e:
        print(e if type(e) is ValueError else '读取素材失败',file=sys.stderr)
        sys.exit(4)
