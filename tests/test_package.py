import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def package(*args, code=0, tool=ROOT/'package.py'):
    result = subprocess.run([sys.executable, tool, *args], capture_output=True, text=True)
    if result.returncode != code:
        raise AssertionError(result.stdout + result.stderr)
    return result.stdout.strip()


def install(base, target):
    archive = base/'bundle.zip'
    digest = package('build', archive)
    package('install', archive, digest, target)


class Package(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.archive = self.base/'技能.zip'
        self.digest = package('build', self.archive)
        self.target = self.base/'video-notes'

    def test_reproducible(self):
        self.assertEqual(self.digest, hashlib.sha256(self.archive.read_bytes()).hexdigest())
        self.assertEqual(package('build', self.base/'second.zip'), self.digest)
        with zipfile.ZipFile(self.archive) as z:
            manifest = json.loads(z.read('manifest.json'))
            self.assertEqual(manifest['version'], '4.0.0rc4.dev0')
            self.assertEqual(sorted(z.namelist()), sorted([*manifest['files'], 'manifest.json']))
            for name, digest in manifest['files'].items():
                self.assertNotRegex(name, r'(^\.|__pycache__|token.txt|queue.jsonl|trial|result_candidates|hd_retest|^tests/|AGENTS)')
                self.assertEqual(hashlib.sha256(z.read(name)).hexdigest(), digest)

    def test_isolated_update(self):
        tool = self.base/'package.py'
        shutil.copy(ROOT/'package.py', tool)
        package('install', self.archive, self.digest, self.target, tool=tool)
        note = self.target/'SKILL.md'
        note.write_text('手改')
        package('install', self.archive, self.digest, self.target, code=1, tool=tool)
        package('verify', self.target, code=1, tool=tool)
        new = self.base/'new'
        package('install', self.archive, self.digest, new, tool=tool)
        package('verify', new, tool=tool)
        self.assertEqual(note.read_text(), '手改')

    def test_corrupt(self):
        package('install', self.archive, '0'*64, self.target, code=1)
        with zipfile.ZipFile(self.archive,'a') as z:
            z.writestr('../escape','bad')
        package('install', self.archive, hashlib.sha256(self.archive.read_bytes()).hexdigest(),
                self.target, code=1)
        self.assertFalse(self.target.exists())
        self.assertFalse((self.base/'escape').exists())

    def test_bad_manifest_cleanup_and_existing_target(self):
        bad = self.base/'bad.zip'
        with zipfile.ZipFile(self.archive) as src, zipfile.ZipFile(bad, 'w') as out:
            for name in src.namelist():
                out.writestr(name, b'changed' if name == 'SKILL.md' else src.read(name))
        package('install', bad, hashlib.sha256(bad.read_bytes()).hexdigest(), self.target, code=1)
        self.assertFalse(self.target.exists())
        self.target.symlink_to(self.base, target_is_directory=True)
        package('install', self.archive, self.digest, self.target, code=1)
        self.assertFalse((self.base/'SKILL.md').exists())

    def test_portable_member_names(self):
        import re
        import unicodedata
        reserved = re.compile(r'^(con|prn|aux|nul|com[1-9]|lpt[1-9])(\.|$)', re.I)
        seen = set()
        with zipfile.ZipFile(self.archive) as archive:
            for member in archive.namelist():
                key = unicodedata.normalize('NFD', member).casefold()
                self.assertNotIn(key, seen, member)
                seen.add(key)
                for part in member.split('/'):
                    self.assertNotIn(part, ('', '.', '..'))
                    self.assertNotRegex(part, reserved)
                    self.assertNotRegex(part, r'[\\:*?"<>|\x00-\x1f]|[. ]$')
