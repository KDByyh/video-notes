"""Offline release checks. No original release or private materials required."""
from pathlib import Path
import tempfile
import unittest
import zipfile

import release


class Release(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/'候选 包.zip'
        release.build(self.path)

    def test_rebuild_and_exact_inventory(self):
        other = self.path.with_name('second.zip')
        release.build(other)
        self.assertEqual(other.read_bytes(), self.path.read_bytes())
        report = release.audit(other)
        self.assertEqual(report['version'], '4.0.0rc4.dev0')
        self.assertEqual(report['files'], 73)
        self.assertEqual(report['payload'], '6b87e711b9b247d1feb66ca06b9e42585b348c621e083f2c6bc0d43844d908c7')
        with self.assertRaises(FileExistsError):
            release.build(other)

    def test_check_original_container(self):
        expected = release.audit(self.path)['outer']
        with zipfile.ZipFile(self.path, 'a') as outer:
            outer.comment = b'changed metadata'
        with self.assertRaisesRegex(ValueError, 'SHA256'):
            release.audit(self.path, expected)

    def test_reject_extra_file(self):
        with zipfile.ZipFile(self.path, 'a') as outer:
            outer.writestr('token.txt', 'dummy')
        with self.assertRaisesRegex(ValueError, '成员'):
            release.audit(self.path)

    def test_reject_substitution(self):
        for name in ('package.py', 'INSTALL.md', 'manifest.json', 'SHA256SUMS', 'video-notes.zip'):
            with self.subTest(name=name):
                bad = self.path.with_name('tampered.zip')
                with zipfile.ZipFile(self.path) as src, zipfile.ZipFile(bad, 'w') as dst:
                    for entry in src.namelist():
                        data = src.read(entry)
                        if entry == name:
                            data = bytes([data[0] ^ 1]) + data[1:]
                        dst.writestr(entry, data)
                with self.assertRaises(ValueError):
                    release.audit(bad)

    def test_reject_personal_paths_and_live_token(self):
        for item in ('/home/alice/private', 'C:\\Users\\alice\\Desktop', '/Users/test/key', '/run/media/user/data'):
            with self.assertRaises(ValueError):
                release.review('x.md', item.encode())
        with self.assertRaises(ValueError):
            release.review('webhook/bili-notes.user.js', b"const TOKEN = 'example';")
