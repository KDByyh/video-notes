"""The source installer must fail before touching an existing installation."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class SetupTests(unittest.TestCase):
    def invoke(self, base, *args):
        return subprocess.run(
            ['bash', str(Path(__file__).resolve().parents[1] / 'setup.sh'), *args],
            cwd=base, capture_output=True, text=True,
            env=dict(os.environ, CODEX_HOME=str(base / 'codex home'),
                     DSH_HOME=str(base / 'dsh'), XDG_DATA_HOME=str(base / 'data')))

    def test_usage(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            for args in [(), ('unknown',), ('codex', 'extra')]:
                self.assertEqual(self.invoke(base, *args).returncode, 2)
            self.assertEqual(self.invoke(base, '--help').returncode, 0)
            self.assertEqual(list(base.iterdir()), [])

    def test_existing_skill_and_broken_link(self):
        with tempfile.TemporaryDirectory() as folder:
            base = Path(folder)
            skill = base / 'codex home/skills/video-notes'
            skill.mkdir(parents=True)
            note = skill / 'SKILL.md'
            note.write_text('local')
            link = base / 'dsh/skills/video-notes'
            link.parent.mkdir(parents=True)
            link.symlink_to(base / 'absent')
            for host in ('codex', 'dsh'):
                self.assertIn('未覆盖', self.invoke(base, host).stderr)
            self.assertEqual(note.read_text(), 'local')
            self.assertTrue(link.is_symlink())
            self.assertFalse((base / 'data').exists())
