"""Report observed quantities only. Unknown metrics are JSON null."""
import argparse
import json
from pathlib import Path
import subprocess
import sys


def measure(note, log, observed):
    cmd = [sys.executable,Path(__file__).with_name('check-notes.py'),note,'--json']
    if log:
        cmd.extend(['--budget-log',log])
    result = subprocess.run(cmd,capture_output=True,text=True)
    if result.returncode:
        raise ValueError(result.stdout or result.stderr)
    counts = json.loads(result.stdout)['numbers']
    data = {k:observed.get(k) for k in ('minutes','correct','questions','missed_steps',
            'input_tokens','output_tokens','peak_context','interventions')}
    for name,value in data.items():
        if value is None:
            continue
        if type(value) not in (int,float) or value<0 or (name!='minutes' and type(value)!=int):
            raise ValueError(name)
    n,k = data['questions'], data['correct']
    if n == 0 or (k is not None and (n is None or k>n)):
        raise ValueError('答题数据无效')
    data.update(accuracy=k/n if k is not None else None, chars=counts['中文字数'],
                images=counts['图片去重'], reads=counts.get('读图 拼图/单帧/裁切'))
    return data


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('standard',type=Path)
    p.add_argument('layered',type=Path)
    p.add_argument('--logs',type=Path,nargs=2)
    p.add_argument('--observations',type=Path)
    args = p.parse_args()
    try:
        obs = json.loads(args.observations.read_text(encoding='utf8')) if args.observations else {}
        reports = {}
        sources = []
        for i,key in enumerate(('standard','layered')):
            note = getattr(args,key)
            sources.append(json.loads((note.parent/'source.json').read_text(encoding='utf8'))['url'])
            reports[key] = measure(note,args.logs[i] if args.logs else None,obs.get(key,{}))
        if not sources[0] or sources[0]!=sources[1]:
            raise ValueError('两份笔记来源不一致')
        print(json.dumps(reports,ensure_ascii=False,indent=2))
    except (ValueError,OSError,KeyError,TypeError) as err:
        p.error(str(err))
