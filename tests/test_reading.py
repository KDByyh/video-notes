import json
import sys
import tempfile
import unittest
from pathlib import Path
from test_files import S
sys.path.append(str(S))
from evidence import archive, lookup
from reading_trial import measure


class Reading(unittest.TestCase):
    def test_private_archive(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/'transcript.jsonl'
            src = Path(d)/'source.json'
            src.write_text('{"url":"test"}')
            self.assertEqual(list(lookup(path,0,2)),[])
            diag = Path(d)/'transcript.diagnostics.json'
            diag.write_text(json.dumps(dict(segments=[
                dict(start=i,end=i+1,text='修正',raw=str(i)) for i in range(3)])))
            archive(src,diag,path)
            self.assertEqual([r['raw'] for r in lookup(path,1,2)],['1'])
            with self.assertRaises(FileExistsError):
                archive(src,diag,path)

    def test_unknown(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            note = root/'index.md'
            note.write_text('# 访谈\n## 观点\n## 时间轴\n## 追问')
            (root/'plan.json').write_text('{"images":{"min":0,"max":0,"target":0}}')
            self.assertIsNone(measure(note,None,{})['accuracy'])
            self.assertEqual(measure(note,None,dict(correct=3,questions=4))['accuracy'],.75)
            with self.assertRaises(ValueError):
                measure(note,None,dict(correct=5,questions=4))
