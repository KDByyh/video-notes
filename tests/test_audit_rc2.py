import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile


class Probe(unittest.TestCase):
    def test_reject_untrusted_installer_before_execution(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'非候选 包.zip'
            with zipfile.ZipFile(path, 'w') as z:
                z.writestr('package.py', 'raise RuntimeError("must not execute")')
            result = subprocess.run([sys.executable, Path(__file__).with_name('audit_rc2.py'), path],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            report = json.loads(result.stdout)
            self.assertFalse(report['ok'])
            self.assertEqual(report['passed'], [])
            self.assertIn('digest', report['error'])
