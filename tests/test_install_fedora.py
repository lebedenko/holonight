"""Fedora installer boundaries exercised without changes to the host."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from test_install_state import installer
from install_state import STATE, inventory
import install_fedora


class FedoraInstaller(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.work = Path(temporary.name)

    def test_read_only_check_and_interactive_refusal_skip_dnf(self):
        for check in (True, False):
            with self.subTest(check=check), patch('builtins.input', return_value='n') as prompt:
                def command(executable, *_args, **_kwargs):
                    self.assertEqual(executable, 'rpm')
                    return subprocess.CompletedProcess([], 0, '', '')

                with self.assertRaisesRegex(ValueError, 'missing|cancelled'):
                    install_fedora.prerequisites(
                        command, installer.ROOT, self.work, ['holonight-config'], check, False)
                self.assertEqual(prompt.called, not check)
                self.assertEqual(list(self.work.iterdir()), [])

    def test_preflight_continues_after_prerequisite_approval(self):
        commands = []

        def command(executable, *args, **_kwargs):
            commands.append((executable, *args))
            return subprocess.CompletedProcess([], 0, '', '')

        with patch.object(installer, 'distribution', return_value='fedora'), \
                patch.object(installer, 'run', side_effect=command), \
                patch.object(installer, 'validate_pin') as validate_pin, \
                patch.object(installer.shutil, 'which', return_value='/usr/bin/command'), \
                patch.object(install_fedora, 'native_qt'), \
                patch('builtins.input', return_value='yes') as prompt:
            installer.preflight(['holonight-config'], pinned=False)
        prompt.assert_called_once()
        validate_pin.assert_called_once_with('holonight-config', True)
        self.assertIn('tomlplusplus-devel', commands[1])
        self.assertEqual(commands[-1][0], 'c++')

    def test_missing_compositor_and_uwsm_are_covered_by_the_prerequisite_approval(self):
        commands = []

        def command(executable, *arguments, **_kwargs):
            commands.append((executable, *arguments))
            return subprocess.CompletedProcess([], 0, '', '')

        with patch.object(install_fedora, 'compositor', return_value=None), \
                patch.object(install_fedora, 'build_rpm', return_value=self.work / 'uwsm.rpm') as build, \
                patch('builtins.input', return_value='y') as prompt:
            install_fedora.prerequisites(
                command, installer.ROOT, self.work, ['holonight-shell'], False, False)
        prompt.assert_called_once()
        self.assertTrue({'sway', 'xdg-desktop-portal-wlr', 'rpm-build'}.issubset(commands[-2]))
        self.assertEqual(build.call_args.args[3:5], ('uwsm', '0.26.1'))
        self.assertEqual(commands[-1][-1], self.work / 'uwsm.rpm')

    def test_check_leaves_no_build_state_and_reads_no_package_metadata(self):
        with patch.object(installer, 'WORK', self.work / 'build'), \
                patch.object(installer, 'distribution', return_value='fedora'), \
                patch.object(installer, 'validate_pin'), \
                patch.object(installer, 'run', return_value=subprocess.CompletedProcess([], 0, '', '')) as run, \
                patch.object(sys, 'argv', ['installer', 'install', '--check', '--root', str(self.work)]):
            with self.assertRaisesRegex(ValueError, 'prerequisites are missing'):
                installer.main()
        self.assertTrue(all(call.args[0] == 'rpm' for call in run.call_args_list))
        self.assertEqual(list(self.work.iterdir()), [])

    def test_staged_module_and_service_paths_use_their_respective_qt_roots(self):
        core = self.work / 'usr/lib64/qt6/qml/Holonight/Core'
        core.mkdir(parents=True)
        (core / 'qmldir').write_text('module Holonight.Core\noptional plugin core_plugin\n')
        with self.assertRaisesRegex(ValueError, 'Holonight.Core module and plugin'):
            install_fedora.qml_root(self.work)
        (core / 'libcore_plugin.so').touch()
        qml = install_fedora.qml_root(self.work)
        vendor = self.work / 'usr/share/systemd/user'
        vendor.mkdir(parents=True)
        for name in ('holonight-shell.service', 'holonight-polkit-agent@.service'):
            (vendor / name).write_text('[Service]\nEnvironment="QML_IMPORT_PATH=/usr/lib/qt6/qml" '
                                       '"QT_PLUGIN_PATH=/usr/lib/qt6/plugins"\n')
        qt = install_fedora.Qt(Path('/usr/lib64/cmake/Qt6'), Path('/usr/lib64/native/qml'),
                               Path('/usr/lib64/native/plugins'), '6.11.2')
        install_fedora.normalize_payload(self.work, qt, qml, 'lib64')
        units = self.work / 'usr/lib/systemd/user'
        self.assertEqual(len(list(units.iterdir())), 2)
        for unit in units.iterdir():
            self.assertIn('QML_IMPORT_PATH=/usr/lib64/qt6/qml:/usr/lib64/native/qml', unit.read_text())
            self.assertIn('/usr/lib64/native/plugins', unit.read_text())

    def test_prepared_build_is_bound_to_rpm_state_and_selected_qt(self):
        qt = install_fedora.Qt(Path('/usr/lib64/cmake/Qt6'), Path('/usr/lib64/qt6/qml'),
                               Path('/usr/lib64/qt6/plugins'), '6.11.2')
        packages = subprocess.CompletedProcess([], 0, 'qt6-qtbase 0:6.11.2-1.x86_64 1\n', '')
        with patch.object(installer, 'distribution', return_value='fedora'), \
                patch.object(installer, 'run', return_value=packages), \
                patch.object(install_fedora, 'native_qt', return_value=qt) as selected_qt:
            record = {'host': installer.host_identity(), 'components': {}}
            installer.validate_prepared(self.work, record)
            packages.stdout = packages.stdout.replace('x86_64 1', 'x86_64 2')
            with self.assertRaisesRegex(ValueError, 'host dependencies changed'):
                installer.validate_prepared(self.work, record)
            packages.stdout = packages.stdout.replace('x86_64 2', 'x86_64 1')
            selected_qt.return_value = install_fedora.Qt(
                qt.cmake, qt.qml, Path('/usr/lib64/qt6/other-plugins'), qt.version)
            with self.assertRaisesRegex(ValueError, 'host dependencies changed'):
                installer.validate_prepared(self.work, record)

    def test_rpm_ownership_is_rechecked_after_interruption(self):
        root = self.work / 'target'
        (root / 'etc').mkdir(parents=True)
        (root / 'etc/os-release').write_text('ID=fedora\n')
        dbpath = '/usr/lib/sysimage/rpm'
        database = root / dbpath.lstrip('/')
        database.mkdir(parents=True)
        (database / 'rpmdb.sqlite').touch()
        prepared = self.work / 'prepared'
        stage = prepared / 'holonight-config'
        name = '/usr/lib64/libholonight-fixture.so'
        installed = root / name.lstrip('/')
        file = stage / name.lstrip('/')
        file.parent.mkdir(parents=True)
        file.write_text('staged')
        component = {'revision': 'fixture', 'inventory': inventory(stage, 'holonight-config', 'fixture')}
        (prepared / 'prepared.json').write_text(json.dumps({
            'root': str(root), 'host': 'fixture', 'selection': ['holonight-config'],
            'components': {'holonight-config': component}, 'protected_images': False,
        }))
        args = argparse.Namespace(root=root, prepared=prepared)
        claimed = False
        unreadable = False

        def command(executable, *arguments, **_kwargs):
            if arguments == ('--eval', '%{_dbpath}'):
                return subprocess.CompletedProcess([], 0, dbpath + '\n', '')
            self.assertEqual(arguments[:4], ('--root', root, '--dbpath', Path(dbpath)))
            if executable == 'rpmdb':
                return subprocess.CompletedProcess([], 0, '', 'corrupt index' if unreadable else '')
            return subprocess.CompletedProcess([], 0, name + '\n' if claimed else '', '')

        save = installer.save_transaction

        def interrupt(state, transaction):
            if installed.exists():
                raise InterruptedError('after atomic replacement')
            save(state, transaction)

        with patch.object(installer, 'run', side_effect=command), \
                patch.object(installer, 'host_identity', return_value='fixture'):
            claimed = True
            with self.assertRaisesRegex(ValueError, 'package-owned collision'):
                installer.deploy(args)
            self.assertFalse(installed.exists())
            claimed = False
            unreadable = True
            with self.assertRaisesRegex(ValueError, 'cannot read RPM file inventory.*corrupt index'):
                installer.deploy(args)
            self.assertFalse(installed.exists())
            unreadable = False
            with patch.object(installer, 'save_transaction', side_effect=interrupt), \
                    self.assertRaises(InterruptedError):
                installer.deploy(args)
            inode = installed.stat().st_ino
            claimed = True
            with self.assertRaisesRegex(ValueError, 'package-owned collision'):
                installer.deploy(args)
            claimed = False
            installer.deploy(args)
        self.assertEqual(installed.stat().st_ino, inode)
        self.assertIn(name, (root / STATE / 'manifest.tsv').read_text())


if __name__ == '__main__':
    unittest.main()
