"""Resolve and check the exact yt-dlp executable used for this task."""
from functools import lru_cache
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PIN = ROOT / 'requirements-download.txt'
FLAGS = ('--ignore-config', '--no-plugin-dirs', '--no-cache-dir', '--no-playlist', '--no-overwrites')


def fail(reason):
    print(f'[依赖] {reason}。请在项目环境执行 python -m pip install -r requirements-download.txt，'
          '然后运行 python scripts/downloader.py 复查。', file=sys.stderr)
    raise SystemExit(2)


@lru_cache(maxsize=1)
def checked():
    try:
        spec = PIN.read_text(encoding='utf8').strip()
    except OSError:
        fail('缺少 requirements-download.txt')
    if not re.fullmatch(r'yt-dlp==[0-9]{4}\.[0-9]{2}\.[0-9]{2}',spec):
        fail('yt-dlp 版本锁定格式错误')
    expected = spec.split('==')[1]
    local = ROOT/'.venv'/('Scripts/yt-dlp.exe' if os.name=='nt' else 'bin/yt-dlp')
    explicit = os.environ.get('VIDEO_NOTES_YTDLP')
    candidate = explicit or (str(local) if local.is_file() else 'yt-dlp')
    path = shutil.which(candidate)
    if not path:
        fail(f'未找到 yt-dlp，项目要求 {expected}')
    command = (os.path.abspath(path), *FLAGS)
    try:
        actual = subprocess.check_output([*command,'--version'],text=True,timeout=15,
                                         stderr=subprocess.DEVNULL).strip()
    except (OSError,ValueError,subprocess.SubprocessError):
        fail(f'无法执行 yt-dlp 版本预检，项目要求 {expected}')
    if actual != expected:
        shown = actual if re.fullmatch(r'[0-9.]+',actual) else '未知'
        fail(f'yt-dlp 实际 {shown}，项目锁定 {expected}，尚未联网')
    return command, actual


if __name__=='__main__':
    command, version = checked()
    if sys.argv[1:]:
        sys.exit(subprocess.call([*command,*sys.argv[1:]]))
    print(f'yt-dlp {version} · {command[0]}')
