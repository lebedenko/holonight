# SPDX-License-Identifier: GPL-3.0-or-later
"""Selection and runtime contracts for the experimental Arch session."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from test_install_state import installer
from install_catalog import WM, select


class DesktopInstaller(unittest.TestCase):
    def test_runtime_dependency_and_opt_in(self):
        shell = 'holonight-shell'
        self.assertNotIn(WM, select([], {WM}))
        self.assertEqual(select([shell], {WM}), [shell])
        self.assertEqual(select([WM], {shell}), [WM])
        self.assertEqual(select([WM, shell], set()), [shell, WM])
        with self.assertRaisesRegex(ValueError, WM):
            select([shell], {WM, shell}, removing=True)

    def test_fedora_rejects_before_package_changes(self):
        with patch.object(installer, 'distribution', return_value='fedora'):
            with self.assertRaisesRegex(ValueError, 'Arch-only'):
                installer.preflight([WM], False)

    def test_incompatible_launcher(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            binary = root / 'usr/bin'
            binary.mkdir(parents=True)
            for name in ('holonight-shell', 'holonight-session'):
                path = binary / name
                path.write_text('exec labwc')
                path.chmod(0o755)
            with self.assertRaisesRegex(ValueError, 'compatible Shell'):
                installer.check_wm_shell(root)
            path.write_text('exec /usr/lib/holonight-wm/labwc')
            installer.check_wm_shell(root)

    def test_foreign_files_are_protected_even_when_identical(self):
        for relative in ('usr/lib/holonight-wm/labwc',
                         'usr/share/wayland-sessions/holonight-desktop.desktop'):
            with self.subTest(path=relative), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                target = root / relative
                target.parent.mkdir(parents=True)
                target.write_text('foreign')
                rows = installer.inventory(root, WM, 'a' * 40)
                with self.assertRaisesRegex(ValueError, 'unmanaged collision'):
                    installer.new_transaction(root, root / installer.STATE, [WM], rows, False)
                self.assertEqual(target.read_text(), 'foreign')
