import json
import unittest
from test_files import Files as _Files


class Downloader(unittest.TestCase):
    setUp = _Files.setUp
    tearDown = _Files.tearDown
    snapshot = _Files.snapshot
    cmd = _Files.cmd

    def test_version_gate(self):
        binary = self.root/'fake downloader'
        self.env['VIDEO_NOTES_YTDLP'] = str(binary)
        self.cmd('downloader.py',code=2)
        binary.write_text("""#!/bin/bash
echo "$*" >> calls
if [[ "$*" == *--version* ]]; then echo "$FAKE_VERSION"; exit; fi
echo '{"formats":[{"height":1080}]}'
""")
        binary.chmod(0o700)
        self.env['FAKE_VERSION']='2026.03.17'
        self.cmd('material.py','https://example.org/video',code=2)
        self.cmd('hd_retest.py','--anonymous','old-tool',code=2)
        self.assertEqual(json.loads((self.root/'old-tool/report.json').read_text())['status'],'dependencies_failed')
        calls = self.root/'calls'
        self.assertNotIn('https://',calls.read_text())
        self.env['FAKE_VERSION']='2026.10.26'
        data = json.loads(self.cmd('material.py','https://example.org/video'))
        self.assertEqual(data['yt_dlp_version'],'2026.10.26')
        self.assertEqual(data['levels'],[1080])
        for line in calls.read_text().splitlines():
            for opt in ('--ignore-config','--no-plugin-dirs','--no-cache-dir'):
                self.assertIn(opt,line)

    def test_local_without_downloader(self):
        self.env['VIDEO_NOTES_YTDLP'] = str(self.root/'missing')
        (self.root/'local.srt').write_text('字幕')
        self.assertEqual(json.loads(self.cmd('material.py','local.srt'))['kind'],'subtitle')


del _Files
