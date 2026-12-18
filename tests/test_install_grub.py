# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the optional GRUB archive transaction with disposable roots."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_install_state import asset_checkout, installer
from install_catalog import DESKTOP_COMPONENTS, GRUB, select
from install_state import STATE, read_manifest

ARCHIVE = 'usr/share/holonight-grub/holonight-grub.tar.gz'


class GrubInstaller(unittest.TestCase):
    def test_explicit_install_and_manifest_driven_uninstall(self):
        self.assertNotIn(GRUB, DESKTOP_COMPONENTS)
        self.assertNotIn(GRUB, select([], {GRUB}))
        self.assertEqual(select([GRUB], set()), [GRUB])
        self.assertEqual(select([GRUB], {GRUB}, removing=True), [GRUB])
        self.assertEqual(select([], {GRUB}, removing=True), [GRUB])

    def test_read_only_checks_and_archive_transaction_on_arch_and_fedora(self):
        for platform in ('arch', 'fedora'):
            with self.subTest(platform=platform), tempfile.TemporaryDirectory() as directory:
                self.exercise_install(platform, Path(directory))

    def exercise_install(self, platform, directory):
        checkout = asset_checkout(directory / 'checkout', GRUB)
        root = directory / 'target'
        work = directory / 'work'
        manifest = root / STATE / 'manifest.tsv'
        archive = root / ARCHIVE
        archive.parent.mkdir(parents=True)
        archive.write_bytes(b'owned by another package')
        boot_files = {'boot/grub/grub.cfg': b'generated config\n',
                      'etc/default/grub': b'GRUB_THEME="another"\n',
                      'etc/default/grub.d/50-theme.cfg': b'GRUB_THEME="third"\n'}
        for name, contents in boot_files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(contents)
        if platform == 'fedora':
            database = root / 'var/lib/rpm/rpmdb.sqlite'
            database.parent.mkdir(parents=True)
            database.touch()

        release = installer.distribution
        run = installer.run
        claimed = True
        missing_tools = set()
        version = 'ImageMagick 7.1'
        prepare_scripts = []

        def which(tool):
            if platform == 'fedora' and tool in ('grub-mkfont', 'grub-script-check'):
                return None
            if tool not in missing_tools:
                return f'/usr/bin/{tool}'

        def command(*args, **kwargs):
            args = tuple(map(str, args))
            if args[0] == 'git':
                return run(*args, **kwargs)
            if args[:2] == ('magick', '-version'):
                output = f'Version: {version}\n'
            elif args[0] == 'python3':
                script = Path(args[1]).name
                if args[2] == 'deploy':
                    invoke(*args[2:])
                else:
                    prepare_scripts.append(script)
                    if script == 'build.py':
                        self.assertEqual(args[3], '--bundled-only')
                        theme = Path(args[2])
                        self.assertTrue(theme.is_relative_to(work))
                        theme.mkdir(parents=True)
                    elif script == 'check.py':
                        self.assertTrue(Path(args[2]).is_dir())
                    elif script == 'package.py':
                        self.assertTrue(Path(args[2]).is_dir())
                        Path(args[3]).write_bytes(b'fixture theme archive')
                    else:
                        self.fail(f'unexpected GRUB script: {args}')
                output = ''
            elif args[:2] == ('pacman', '-Q'):
                output = 'fixture 1\n'
            elif args[:2] == ('pacman', '--root'):
                output = f'{archive}\n' if claimed else ''
            elif args[:2] == ('rpm', '-qa'):
                output = 'fixture 0:1-1.x86_64 1\n'
            elif args[:2] == ('rpm', '--eval'):
                output = '/var/lib/rpm\n'
            elif args[0] == 'rpmdb':
                output = ''
            elif args[:2] == ('rpm', '--root'):
                output = f'/{ARCHIVE}\n' if claimed else ''
            else:
                self.fail(f'unexpected command for GRUB installation: {args}')
            return subprocess.CompletedProcess(args, 0, output, '')

        def invoke(*args):
            with patch.object(sys, 'argv', ['installer', *args]):
                installer.main()

        options = ('--root', str(root), '--yes')
        check = ('install', GRUB, '--check', *options)
        with patch.dict(os.environ, {'HOLONIGHT_EXTERNAL_PREFIX': ''}), \
                patch.object(installer, 'ROOT', checkout), \
                patch.object(installer, 'WORK', work), \
                patch.object(installer, 'distribution', side_effect=lambda path=None: platform if path is None else release(path)), \
                patch.object(installer.shutil, 'which', side_effect=which), \
                patch.object(installer, 'run', side_effect=command):
            invoke(*check)
            missing_tools.update(('grub-mkfont', 'grub2-mkfont', 'grub-script-check', 'grub2-script-check'))
            hint = r'grub2-tools-extra.*grub2-tools\)' if platform == 'fedora' else r'package grub\)'
            with self.assertRaisesRegex(ValueError, hint):
                invoke(*check)
            missing_tools.clear()
            version = 'ImageMagick 6.9'
            hint = 'ImageMagick' if platform == 'fedora' else 'imagemagick'
            with self.assertRaisesRegex(ValueError, rf'ImageMagick 7 \(package {hint}\)'):
                invoke(*check)
            version = 'ImageMagick 7.1'
            self.assertFalse(work.exists())
            self.assertFalse((root / STATE).exists())
            self.assertEqual(prepare_scripts, [])
            self.assertEqual(archive.read_bytes(), b'owned by another package')

            with self.assertRaisesRegex(ValueError, 'package-owned collision'):
                invoke('install', GRUB, *options)
            self.assertEqual(archive.read_bytes(), b'owned by another package')
            self.assertFalse(manifest.exists())

            claimed = False
            invoke('install', '--resume', *options)
            self.assertEqual(prepare_scripts, ['build.py', 'check.py', 'package.py'])
            self.assertEqual(archive.read_bytes(), b'fixture theme archive')
            self.assertEqual(archive.stat().st_mode & 0o777, 0o644)
            rows = read_manifest(manifest)
            self.assertEqual({name: row[0] for name, row in rows.items() if row[2] != 'd'},
                             {f'/{ARCHIVE}': GRUB})

            archive.write_bytes(b'locally modified')
            invoke('uninstall', *options)
            self.assertEqual(archive.read_bytes(), b'locally modified')
            self.assertEqual(read_manifest(manifest)[f'/{ARCHIVE}'], rows[f'/{ARCHIVE}'])
            for name, contents in boot_files.items():
                self.assertEqual((root / name).read_bytes(), contents)
            self.assertEqual({str(path.relative_to(root)) for base in ('boot', 'etc')
                              for path in (root / base).rglob('*') if path.is_file()}, set(boot_files))
