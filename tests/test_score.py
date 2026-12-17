import sys
import unittest
from test_files import S
sys.path.append(str(S))
from score_asr import score, norm, edits


def row(i, text, **extra):
    return dict(start=i, end=i+1, text=text, **extra)


class Scores(unittest.TestCase):
    def test_middle(self):
        ref = [row(0,'甲'), row(1,'不变', key=True,negations=['不']),
               row(2,'-1.5%',numbers=['-1.5%']),row(3,''),row(4,'乙')]
        report = score(ref,dict(segments=[row(0,'甲',raw='甲'),row(4,'乙',raw='乙')]))
        self.assertEqual(report['longest_miss'],[1,3])
        self.assertEqual(report['key_hits'],0)
        self.assertEqual(report['raw']['deletions'],7)
        self.assertEqual(report['rows'][3]['status'],'silence')

    def test_terms_and_repeat(self):
        ref = [row(i,'Git',key=True) for i in range(2)]
        seg = [row(i,'gate',raw='git') for i in range(2)]
        report = score(ref,dict(segments=seg))
        self.assertEqual(report['key_hits'],2)
        self.assertTrue(report['corrected']['cer'] > report['raw']['cer'])
        self.assertEqual(report['repeat_segments'],[])
        self.assertEqual(score(ref[:1],dict(segments=seg))['repeat_segments'],[1])
        self.assertIsNone(score([row(0,'')],dict(segments=[]))['raw']['cer'])
        self.assertEqual(norm('Ａ， −3.50 kg，+2%！'), 'a-3.50kg+2%')
        self.assertEqual(edits('abcd','axcde')['cer'],0.5)
