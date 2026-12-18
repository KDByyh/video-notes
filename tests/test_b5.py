import json
from pathlib import Path
import unittest
from PIL import Image
from test_files import Files as _Files


class Benchmark(unittest.TestCase):
    setUp = _Files.setUp
    tearDown = _Files.tearDown
    snapshot = _Files.snapshot
    cmd = _Files.cmd

    def test_publish(self):
        for mode in ('normal','b5','missing','empty','wrong','broken'):
            with self.subTest(mode=mode):
                w = self.root/mode
                self.cmd('task.py','init',w)
                flag = [] if mode=='normal' else ['--b5-excel']
                (w/'plan.json').write_text(self.cmd('plan.py','quick','tutorial','--reason','样本',*flag))
                url = 'https://www.bilibili.com/video/BV1LhjozjEqS/?p=1'
                (w/'source.json').write_text(json.dumps(dict(url=url,part=2 if mode=='wrong' else 1)))
                log = w/'readlog.txt'
                if mode=='missing':
                    log.unlink()
                elif mode!='empty':
                    log.write_text('sheet 1\n'*4+'frame 2\n'*7+'crop 3\n'*5)
                dest = self.root/(mode+'-out')
                s = Path(self.cmd('task.py','stage',w,dest))
                (s/'images').mkdir()
                if mode!='broken':
                    Image.new('RGB',(1920,1080)).save(s/'images/01-00-00-01-图.jpg')
                (s/'index.md').write_text('# x\n## a\n## b\n## c\n![](images/01-00-00-01-图.jpg)\n*00:01 示例（1080P）*')
                ok = mode=='b5'
                self.cmd('assemble-notes.sh',w,s,code=0 if ok else 1)
                self.assertEqual(dest.exists(),ok)
                if ok:
                    result = json.loads(self.cmd('check-notes.py',dest/'index.md','--budget-log',log,'--json'))
                    self.assertEqual(result['numbers']['超额次数'],dict(sheet=1,frame=1,crop=1,total=7))
                    self.assertEqual(result['numbers']['读图总数'],16)


del _Files
