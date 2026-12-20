"""Opt-in Linux Codex discovery check. No model request or real user profile."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def discover(root, workspaces):
    env = dict(HOME=str(root), CODEX_HOME=str(root/'.codex'),
               PATH=os.environ['PATH'], LANG='C.UTF-8')
    proc = subprocess.Popen(['codex', 'app-server', '--listen', 'stdio://'],
                            cwd=workspaces[0], env=env, text=True,
                            stdin=subprocess.PIPE, stdout=subprocess.PIPE)

    def rpc(method, params=None, request_id=None):
        request = dict(method=method)
        if params is not None:
            request['params'] = params
        if request_id is not None:
            request['id'] = request_id
        print(json.dumps(request), file=proc.stdin, flush=True)
        if request_id is None:
            return
        for line in proc.stdout:
            reply = json.loads(line)
            if reply.get('id') == request_id:
                if 'error' in reply:
                    raise RuntimeError(reply['error'])
                return reply['result']
        raise RuntimeError('Codex closed the session')

    try:
        info = rpc('initialize', dict(clientInfo=dict(name='video-notes-audit', version='1')), 1)
        if Path(info['codexHome']) != root/'.codex':
            raise RuntimeError('Unexpected host profile')
        rpc('initialized')
        result = rpc('skills/list', dict(cwds=list(map(str, workspaces))), 2)
        found = {}
        for entry in result['data']:
            if entry.get('errors'):
                raise RuntimeError(entry['errors'])
            found[Path(entry['cwd']).name] = [
                (s['path'], s['scope'], s['enabled'], s['description'])
                for s in entry['skills'] if s['name'] == 'video-notes']
        print(json.dumps(dict(host=info['userAgent'], workspaces=found), ensure_ascii=False))
        return found
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=4)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()


def audit(root, skill):
    workspaces = [root/name for name in ('学员 一', '学员 二')]
    skills = root/'.codex/skills'
    skills.mkdir(parents=True)
    for path in workspaces:
        path.mkdir()
    target = skills/'video-notes'
    description = next(line.split(': ', 1)[1] for line in
                       (skill/'SKILL.md').read_text().splitlines() if line.startswith('description: '))
    for phase in ('before', 'installed', 'removed'):
        if phase == 'installed':
            shutil.copytree(skill, target)
        if phase == 'removed':
            target.rename(root/'inactive')
        expected = [(str(target/'SKILL.md'), 'user', True, description)] if phase == 'installed' else []
        print(phase, flush=True)
        if discover(root, workspaces) != {p.name: expected for p in workspaces}:
            raise RuntimeError(f'Unexpected discovery result during {phase}')
    print('DISCOVERY PASS')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('skill', type=Path, help='Freshly installed and verified skill directory')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='host-') as temp:
        audit(Path(temp).resolve(), args.skill.resolve())
