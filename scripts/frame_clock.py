"""Read original decoder ticks instead of rounded showinfo pts_time strings."""
from fractions import Fraction
import json
import re
import subprocess
import sys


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


if __name__ == '__main__':
    if sys.argv[1] == 'duration':
        print(duration(sys.argv[2]))
    else:
        with open(sys.argv[1],errors='replace') as log:
            for t in times(log):
                print(f'{float(t):.9f}')
