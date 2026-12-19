"""Read original decoder ticks instead of rounded showinfo pts_time strings."""
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
import math
import json
import re
import subprocess
import sys

import task


def duration(src):
    data = json.loads(subprocess.check_output([
        'ffprobe','-v','error','-select_streams','v:0','-show_entries',
        'stream=duration,start_time:format=duration','-of','json',src],stderr=subprocess.DEVNULL))
    stream = data['streams'][0]
    if stream.get('duration'):
        return float(stream['duration'])
    return float(data['format']['duration']) - float(stream.get('start_time',0))


def times(lines):
    unit = None
    for line in lines:
        if 'showinfo' not in line:
            continue
        base = re.search(r'config in time_base:\s*(\d+/\d+)',line)
        if base:
            unit = Fraction(base[1])
        m = re.search(r'\bn:\s*\d+\s+pts:\s*(-?\d+)',line)
        if m:
            if not unit:
                raise ValueError('缺少源时间基')
            yield int(m[1])*unit


@lru_cache(maxsize=16)
def video_clock(src, fingerprint):
    """Cache the stream origin and tick only while the source identity is unchanged."""
    data = json.loads(subprocess.check_output([
        'ffprobe','-v','error','-select_streams','v:0','-show_entries',
        'stream=start_pts,time_base','-of','json',src]))
    if not data.get('streams'):
        raise ValueError('缺少视频流')
    stream = data['streams'][0]
    tick = Fraction(stream['time_base'])
    if tick <= 0 or 'start_pts' not in stream:
        raise ValueError('缺少视频流时间基或起点')
    return stream['start_pts'], tick


def frame(src, seconds, dst, width=None, *, overwrite=False):
    """First frame at or after a video-relative request, using original decoder ticks."""
    if type(seconds) not in (int, float) or not math.isfinite(seconds) or seconds < 0:
        raise ValueError('取帧时间必须是非负有限数')
    src = Path(src).absolute()
    origin, tick = video_clock(src, tuple(task.fingerprint(src)))
    # The frame index serializes seconds to nine decimal places. Allow only
    # half of that final decimal for round-tripping a recorded timestamp.
    target = origin + math.ceil((Fraction(str(seconds))-Fraction(1, 2_000_000_000))/tick)
    # Seek near the target for speed. Select by absolute PTS, never by the
    # container's (possibly negative or audio-relative) start time.
    seek = []
    if seconds > 1:
        start = float(origin*tick) + seconds - 1
        seek = ['-seek_timestamp','1','-noaccurate_seek','-ss',f'{start:.6f}']
    filters = f"select='gte(pts,{target})',showinfo,setpts=PTS-STARTPTS"
    if width:
        filters += f',scale={width}:-2'
    result = subprocess.run(['ffmpeg','-nostdin','-v','info','-y' if overwrite else '-n',
                             '-copyts',*seek,'-i',src,'-map','0:v:0','-frames:v','1',
                             '-vf',filters,'-q:v','2','-update','1',dst],check=True,capture_output=True)
    pts = next(times(result.stderr.decode(errors='replace').splitlines()),None)
    if not dst.is_file() or pts is None:
        raise ValueError('指定时刻没有画面')
    return round(float(pts-origin*tick),9)


if __name__ == '__main__':
    if sys.argv[1] == 'duration':
        print(duration(sys.argv[2]))
    else:
        with open(sys.argv[1],errors='replace') as log:
            for t in times(log):
                print(f'{float(t):.9f}')
