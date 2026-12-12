# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the umbrella quality-helper drift checker in a temporary checkout."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

CHECKER = Path(__file__).resolve().parents[1] / 'scripts/check-quality-copies.py'


class QualityCopies(unittest.TestCase):
    def test_reports_all_drift_and_succeeds_after_repair(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / '.gitmodules').write_text(
                '[submodule "first"]\n\tpath = first\n'
                '[submodule "second"]\n\tpath = second\n'
                '[submodule "holonight-wallpapers"]\n\tpath = holonight-wallpapers\n')
            (root / 'holonight-wallpapers').mkdir()
            scripts = root / 'scripts'
            scripts.mkdir()
            checker = scripts / CHECKER.name
            shutil.copyfile(CHECKER, checker)
            shutil.copyfile(CHECKER.with_name('install_catalog.py'), scripts / 'install_catalog.py')

            for name in ('quality.py', 'test-quality.py'):
                (scripts / name).write_bytes(name.encode())
            for component in ('first', 'second'):
                target = root / component / 'scripts'
                target.mkdir(parents=True)
                shutil.copyfile(scripts / 'quality.py', target / 'quality.py')
                shutil.copyfile(scripts / 'test-quality.py', target / 'test-quality.py')

            missing = Path('first/scripts/test-quality.py')
            differing = Path('second/scripts/quality.py')
            (root / missing).unlink()
            (root / differing).write_bytes(b'drift')

            command = [sys.executable, str(checker)]
            failed = subprocess.run(command, capture_output=True, text=True)
            self.assertNotEqual(failed.returncode, 0)
            self.assertEqual(failed.stderr.splitlines(), [
                f'Quality helper drift: {missing}',
                f'Quality helper drift: {differing}',
            ])
            self.assertEqual(failed.stdout, '')

            for path in (missing, differing):
                shutil.copyfile(scripts / path.name, root / path)
            passed = subprocess.run(command, capture_output=True, text=True, check=True)
            self.assertEqual(passed.stderr, '')
            self.assertEqual(passed.stdout.strip(),
                             'Quality helper copies match all declared software submodules')
