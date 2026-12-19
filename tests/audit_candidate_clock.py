"""Optional read-only replay of historical recommendations, outside unit discovery."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import frame_clock
import task


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def replay(video, manifest):
    origin, tick = frame_clock.video_clock(video, tuple(task.fingerprint(video)))
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for line in manifest.read_text(encoding='utf8').splitlines():
            item = json.loads(line)
            if item['status'] != 'suggested':
                continue
            name = item['path']
            if Path(name).name != name or not name.endswith('.jpg'):
                raise ValueError('非法推荐图路径')
            old_hash = digest(task.safe(manifest.parent/name))
            target, = [a['target'] for a in item['attempts'] if a['reason'] == 'selected']
            # Independent decode around the request to locate the first eligible PTS.
            start = max(0, float(origin*tick) + target - 1)
            end = float(origin*tick) + target + 5
            probe = json.loads(subprocess.check_output([
                'ffprobe','-v','error','-select_streams','v:0','-read_intervals',f'{start}%{end}',
                '-show_entries','frame=best_effort_timestamp','-of','json',video]))
            pts = ((f['best_effort_timestamp']-origin)*tick for f in probe['frames'])
            expected = next(t for t in pts if t >= Fraction(str(target)))
            row = dict(path=name, target=target, old_seconds=item['seconds'],
                       expected=round(float(expected),9), sha256=old_hash)
            for key, seconds in [('request',target), ('old_as_request',item['seconds'])]:
                dst = Path(tmp)/f'{len(rows)}-{key}.jpg'
                stamp = frame_clock.frame(video, seconds, dst)
                row[key] = dict(actual=stamp, same_hash=digest(dst)==old_hash,
                                changed_frame=stamp!=row['expected'],
                                changed_second=int(stamp)!=int(expected))
            rows.append(row)
    return rows


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('video', type=task.cli_path)
    parser.add_argument('manifest', type=task.cli_path)
    args = parser.parse_args()
    rows = replay(args.video,args.manifest)
    print(json.dumps(rows,indent=2))
    sys.exit(int(not rows or any(r['request']['changed_frame'] or not r['request']['same_hash']
                                 for r in rows)))
