"""Exercise shipped Bash examples from a workspace outside the skill tree."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.parse import unquote

import yaml


ROOT = Path(__file__).resolve().parents[1]


class Entry(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix='安装 空格 ')
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.skill = self.base/'独立 技能/video-notes'
        self.cwd = self.base/'工作 区'
        self.cwd.mkdir()
        for name in ('scripts','references','examples'):
            shutil.copytree(ROOT/name,self.skill/name,ignore=shutil.ignore_patterns('__pycache__','b*-reading-trial.md'))
        for src in [ROOT/'SKILL.md',*ROOT.glob('requirements*.txt')]:
            shutil.copy(src,self.skill)
        self.queue = self.base/'临时 队列'
        self.env = dict(os.environ,SKILL=str(self.skill),PYTHON=sys.executable,
                        VIDEO_NOTES_QUEUE_DIR=str(self.queue),PYTHONDONTWRITEBYTECODE='1',
                        PYTHONPATH='',VIDEO_NOTES_YTDLP='/no/online/download')

    def blocks(self, name):
        return re.findall(r'^ *```bash\n(.*?)^ *```', (self.skill/name).read_text(),re.M|re.S)

    def example(self, name, needle):
        found = [b for b in self.blocks(name) if needle in b]
        self.assertEqual(len(found),1,(name,needle))
        return found[0]

    def execute(self,*steps,code=0,**env):
        program = '\n'.join(['set -eu',self.example('SKILL.md','runtime.sh'),*steps])
        result = subprocess.run(['bash','-c',program],env=dict(self.env,**env),
                                cwd=self.cwd,text=True,capture_output=True,timeout=30)
        self.assertEqual(result.returncode,code,result.stderr+result.stdout)
        return result.stdout

    def test_discovery(self):
        _,head,body = (self.skill/'SKILL.md').read_text().split('---',2)
        meta = yaml.safe_load(head)
        self.assertEqual(meta['name'],self.skill.name)
        self.assertLessEqual(meta.keys(),{'name','description','metadata','license','allowed-tools'})
        self.assertLess(len(body.splitlines()),80)
        for ref in ('queue','production','library','followup','synthesis','obsidian'):
            self.assertIn(f'(references/{ref}.md',body)

    def test_portable_links_and_commands(self):
        pending = [self.skill/'SKILL.md']
        seen = set()
        while pending:
            page = pending.pop()
            if page in seen:
                continue
            seen.add(page)
            content = page.read_text()
            for block in self.blocks(page):
                check = subprocess.run(['bash','-n'],input=block,capture_output=True,text=True)
                self.assertEqual(check.returncode,0,(page,check.stderr))
                self.assertNotRegex(block,r'\bpython3? |<skill>|\{skill\}|--cookies')
                for script in re.findall(r'\$S/([\w.-]+)',block):
                    self.assertTrue((self.skill/'scripts'/script).is_file(),script)
            for link in re.findall(r'(?<!!)\[[^\]\n]*\]\(([^)\n]+)\)',content):
                if link.startswith('https://'):
                    continue
                file,_,anchor = unquote(link).partition('#')
                target = (page.parent/file).resolve() if file else page
                self.assertTrue(target.is_relative_to(self.skill) and target.exists(),(page,link))
                if anchor:
                    titles = re.findall(r'^#+ (.+)$',target.read_text(),re.M)
                    self.assertIn(anchor,[t.lower().replace(' ','-') for t in titles])
                if target.suffix=='.md':
                    pending.append(target)
        self.assertEqual(len([p for p in seen if p.name.startswith('summary-template-')]),5)

    def test_queue_selection(self):
        add = self.example('references/queue.md','queue.py" add')
        for i in (1,2):
            self.execute(add,URL=f'https://www.bilibili.com/video/BV1234567890?p={i}')
        self.assertEqual(list(self.cwd.iterdir()),[])
        path = self.queue/'queue.jsonl'
        before = [json.loads(x) for x in path.read_text().splitlines()]
        self.assertEqual([x['status'] for x in before],['pending','pending'])
        self.execute(self.example('references/queue.md','queue.py" claim'),
                     '"$PY" "$S/task.py" init work',KEY=before[1]['id'])
        after = [json.loads(x) for x in path.read_text().splitlines()]
        self.assertEqual(before[0],after[0])
        self.assertEqual(after[1]['status'],'processing')
        self.assertEqual(json.loads((self.cwd/'work/.task.json').read_text())['id'],after[1]['id'])

    def test_direct_interview(self):
        srt = self.cwd/'来源 字幕.srt'
        text = '1\n00:00:01,000 --> 00:00:03,000\n先复习错题。\n'
        srt.write_text(text)
        def cmd(key):
            return self.example('references/production.md',key)
        out = self.execute(cmd('mktemp -d'),cmd('interview --zero'),cmd('--verified-srt'),
                           cmd('task.py" stage'),
                           """printf '# 复习\\n## 概览\\n先复习错题（讲述 00:01）。\\n## 时间轴\\n00:01 复习\\n## 追问\\n如何查漏？\\n' > "$NOTE" """,
                           cmd('check-notes.py'),cmd('assemble-notes.sh'),cmd('assemble-notes.sh'),
                           INPUT=str(srt),SRT=str(srt),DEST=str(self.cwd/'交付 稿'),
                           VIDEO_NOTES_TASK_ID='q-unrelated')
        self.assertNotIn('frames_index.txt',out)
        self.assertNotIn('720P',out)
        self.assertIn('零图',out)
        self.assertIn('PUBLISHED',out)
        self.assertIn('REUSED',out)
        receipt = json.loads((self.cwd/'交付 稿/publication.json').read_text())
        self.assertNotEqual(receipt['task_id'],'q-unrelated')
        self.assertTrue(receipt['original_complete'])
        self.assertEqual(json.loads((self.cwd/'交付 稿/plan.json').read_text())['reads'],
                         dict(sheet=3,frame=6,crop=4,total=9))
        self.assertFalse(self.queue.exists())
        self.assertEqual(srt.read_text(),text)

    def test_library_without_downloads(self):
        self.execute(self.example('references/obsidian.md','"$LIB" init'),
                     self.example('references/obsidian.md','export_cmd='),
                     'test ! -e "$VAULT/$FOLDER"',TMPDIR=str(self.cwd))
        self.assertFalse(self.queue.exists())

    def test_runtime_override(self):
        self.execute('exit 77',PYTHON='/no/interpreter',code=2)

    def test_search_followup_progress_and_navigation(self):
        setup = self.example('references/obsidian.md','"$LIB" init')
        self.execute(setup,'printf "%s" "$LIB" > selected',TMPDIR=str(self.cwd))
        lib = Path((self.cwd/'selected').read_text())
        def query(*args):
            script = '"$PY" "$S/library.py" --library "$LIB" --json '+ ' '.join(args)
            return json.loads(self.execute(script,LIB=str(lib)))
        self.assertEqual(len(query('search','唯一键','--per-note')['results']),2)
        self.assertEqual(query('followup','check','--chapter','1')['status'],'not_requested')
        self.assertEqual(query('compare','--pick check 1 0','--pick join 1 0')['warnings'],
                         ['check 来源未确认','join 来源未确认'])
        self.assertTrue(query('navigate','--dry-run')['created'])
        self.assertFalse((lib/'Navigation').exists())
        self.assertFalse((lib/'Learning').exists())
        current = query('progress','check')
        query('progress','check','--if-match',current['fingerprint'],'--favorite','--status','reading')
        self.assertEqual(query('route')['steps'][0]['note_id'],'check')
        self.assertEqual(query('stats')['favorites'],1)
        self.assertFalse((lib/'Learning/Routes').exists())
        self.assertFalse(self.queue.exists())

    def test_low_resolution_stops(self):
        source = self.cwd/'低清 片.mp4'
        subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','color=s=320x180:d=3',
                        '-c:v','mpeg4',str(source)],check=True)
        before = source.read_bytes()
        self.execute(self.example('references/production.md','mktemp -d'),
                     self.example('references/production.md','fetch-hd.sh'),
                     INPUT=str(source),code=3)
        decision, = self.cwd.glob('.video-notes-*/work/decision.json')
        self.assertEqual(json.loads(decision.read_text())['state'],'pending')
        self.assertEqual(source.read_bytes(),before)
        self.assertFalse(self.queue.exists())
