import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

S = Path(__file__).resolve().parents[1] / 'scripts'


class Files(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(prefix="中文 空格")
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.env = dict(os.environ, VIDEO_NOTES_QUEUE_DIR=str(self.root/'queue'))
        for name in ['old/video.mp4','old/personal.m4a','old/frames/f_00001.jpg',
                     'dest/index.md','dest/images/a.jpg']:
            p = self.root/name
            p.parent.mkdir(exist_ok=True, parents=True)
            p.write_text('手改')
        self.originals = self.snapshot()

    def snapshot(self):
        return {p.relative_to(self.root): hashlib.sha256(p.read_bytes()).digest()
                for p in self.root.rglob('*') if p.is_file()}

    def tearDown(self):
        self.assertLessEqual(self.originals.items(), self.snapshot().items())

    def cmd(self, script, *args, code=0):
        r = subprocess.run(['bash' if script.endswith('.sh') else 'python3',
                            S/script,*args], cwd=self.root, env=self.env,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, code, r.stderr+r.stdout)
        return r.stdout.strip()

    def test_conflict(self):
        self.cmd('assemble-notes.sh','old','dest',code=1)

    def test_boundary(self):
        self.cmd('task.py','init','old',code=1)
        self.cmd('task.py','init','新 工作')
        self.cmd('task.py','stage','新 工作','新 工作',code=1)
        stage = Path(self.cmd('task.py','stage','新 工作','new'))
        (stage/'images').symlink_to(self.root/'dest/images')
        self.cmd('task.py','check','新 工作',stage,code=1)

    def test_cleanup(self):
        self.cmd('task.py','init','work')
        for i in range(3):
            p = self.root/'work'/f'video.{i}'
            p.write_text('data')
            self.cmd('task.py','record','work',p,'download',str(int(i==1)))
        p.write_text('edited')
        self.cmd('task.py','cleanup','work')
        self.assertFalse((p.parent/'video.0').exists())
        self.assertTrue((p.parent/'video.1').exists())
        self.assertEqual(p.read_text(),'edited')

    def test_fetch(self):
        self.env['PATH'] = str(self.root)+':'+self.env['PATH']
        self.env['VIDEO_NOTES_YTDLP'] = str(self.root/'yt-dlp')
        for name, body in {
            'yt-dlp':"""if [[ "$*" == *--version* ]]; then echo 2026.10.26
elif [[ "$*" == *skip-download* ]]; then
echo '{"formats":[{"height":480},{"height":1080}],"subtitles":{"danmaku":[1]}}'
else [[ "$*" == *height=1080* ]] && touch video.mp4 && echo video.mp4; fi""",
            'ffprobe':"""echo '{"streams":[{"codec_type":"video","width":'"$W"',"height":'"$H"',"duration":"90"}]}'""",
            'ffmpeg':'kill -TERM "$PPID"; exit 1',
        }.items():
            p = self.root/name
            p.write_text('#!/bin/bash\n'+body)
            p.chmod(0o700)
        (self.root/"plan.json").write_text(self.cmd("plan.py","quick","math-code"))
        self.env["PLAN"] = "plan.json"
        for work,width,status in [('低 清','640',3),('中 断','1920',130)]:
            self.env.update(W=width,H='480' if status==3 else '1080', KEEP_VIDEO='0')
            self.cmd('fetch-hd.sh','https://example.com/video/test?p=2&access=private',work,code=status)
            self.assertFalse((self.root/work/'video.mp4').exists())
            if status==3:
                import json
                data = json.loads((self.root/work/'decision.json').read_text())
                self.assertEqual(data['url'],'https://example.com/video/test?p=2')
                self.assertEqual(data['subtitle_source'],'none')
                self.assertEqual(data['height'],480)
