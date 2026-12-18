# SPDX-License-Identifier: GPL-3.0-or-later
"""Wallpaper preparations and deployments against disposable package inventories."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_install_state import asset_checkout, installer
from install_catalog import select
from install_state import STATE, read_manifest

WALLPAPERS = 'holonight-wallpapers'
COLLECTION = 'usr/share/backgrounds/holonight'
GLASS = f'{COLLECTION}/abstract/glass-neon-waves.png'
NEON = f'{COLLECTION}/abstract/neon-vawes.png'
VIOLET = f'{COLLECTION}/abstract/violet-nebula-waves.png'
FOREST = f'{COLLECTION}/fantasy/magic-forest.png'


class WallpaperInstaller(unittest.TestCase):
    def test_selection_is_independent_of_settings(self):
        self.assertIn(WALLPAPERS, select([], set()))
        self.assertEqual(select([WALLPAPERS], {'holonight-settings'}), [WALLPAPERS])
        self.assertEqual(select([WALLPAPERS], {'holonight-settings', WALLPAPERS}, removing=True),
                         [WALLPAPERS])

    def test_prepare_resume_and_remove_on_arch_and_fedora(self):
        for platform in ('arch', 'fedora'):
            with self.subTest(platform=platform), tempfile.TemporaryDirectory() as directory:
                self.exercise_install(platform, Path(directory))

    def exercise_install(self, platform, directory):
        checkout = asset_checkout(directory / 'checkout', WALLPAPERS)
        root = directory / 'target'
        work = directory / 'work'
        manifest = root / STATE / 'manifest.tsv'
        glass = root / GLASS
        neon = root / NEON
        glass.parent.mkdir(parents=True)
        glass.write_bytes(b'owned by another package')
        admin = root / 'usr/local/share/backgrounds/holonight/admin.png'
        admin.parent.mkdir(parents=True)
        admin.write_bytes(b'administrator addition')

        # Keep the real staging, Git pin checks and transaction code. Fake the
        # package databases and dispatch the unprivileged deploy in-process.
        release = installer.distribution
        run = installer.run
        claimed = True
        if platform == 'fedora':
            database = root / 'var/lib/rpm/rpmdb.sqlite'
            database.parent.mkdir(parents=True)
            database.touch()

        def command(*args, **kwargs):
            args = tuple(map(str, args))
            if args[0] == 'git':
                return run(*args, **kwargs)
            if args[0] == 'python3' and args[2] == 'deploy':
                invoke(*args[2:])
                return subprocess.CompletedProcess(args, 0)
            if args[:2] == ('pacman', '-Q'):
                output = 'fixture 1\n'
            elif args[:2] == ('pacman', '--root'):
                output = f'{glass}\n' if claimed else ''
            elif args[:2] == ('rpm', '-qa'):
                output = 'fixture 0:1-1.x86_64 1\n'
            elif args[:2] == ('rpm', '--eval'):
                output = '/var/lib/rpm\n'
            elif args[0] == 'rpmdb':
                output = ''
            elif args[:2] == ('rpm', '--root'):
                output = f'/{GLASS}\n' if claimed else ''
            else:
                self.fail(f'unexpected command for asset-only installation: {args}')
            return subprocess.CompletedProcess(args, 0, output, '')

        def invoke(*args):
            with patch.object(sys, 'argv', ['installer', *args]):
                installer.main()

        options = ('--root', str(root), '--yes')
        with patch.dict(os.environ, {'HOLONIGHT_EXTERNAL_PREFIX': ''}), \
                patch.object(installer, 'ROOT', checkout), \
                patch.object(installer, 'WORK', work), \
                patch.object(installer, 'distribution', side_effect=lambda path=None: platform if path is None else release(path)), \
                patch.object(installer.shutil, 'which', side_effect=lambda tool: f'/usr/bin/{tool}'), \
                patch.object(installer, 'run', side_effect=command):
            with self.assertRaisesRegex(ValueError, 'package-owned collision'):
                invoke('install', WALLPAPERS, *options)
            self.assertEqual(glass.read_bytes(), b'owned by another package')
            self.assertFalse(neon.exists())
            self.assertFalse(manifest.exists())

            claimed = False
            invoke('install', '--resume', *options)
            rows = read_manifest(manifest)
            source = installer.ROOT / WALLPAPERS / 'wallpapers'
            files = {name for name, row in rows.items() if row[2] != 'd'}
            expected = {f'/{COLLECTION}/{path.relative_to(source)}' for path in source.rglob('*.png')}
            self.assertTrue({f'/{path}' for path in (GLASS, NEON, VIOLET, FOREST)} <= expected)
            self.assertEqual(files, expected)
            for path in sorted(name.lstrip('/') for name in expected):
                image = root / path
                self.assertEqual(rows[f'/{path}'][0], WALLPAPERS)
                self.assertEqual(image.read_bytes(), (source / image.relative_to(root / COLLECTION)).read_bytes())

            glass.write_bytes(b'locally modified')
            invoke('uninstall', WALLPAPERS, *options)
            self.assertEqual(glass.read_bytes(), b'locally modified')
            self.assertEqual(admin.read_bytes(), b'administrator addition')
            rows = read_manifest(manifest)
            self.assertIn(f'/{GLASS}', rows)
            for path in sorted(name.lstrip('/') for name in expected - {f'/{GLASS}'}):
                self.assertFalse((root / path).exists())
                self.assertNotIn(f'/{path}', rows)
            self.assertNotIn('/' + str(admin.relative_to(root)), rows)
