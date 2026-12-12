#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build explicitly selected sibling sources into one development prefix."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

from install_catalog import CATALOG, DESKTOP_COMPONENTS, stage_wallpapers

ROOT = Path(__file__).resolve().parents[1]
ORDER = list(DESKTOP_COMPONENTS)


def run(*args, **kwargs):
    subprocess.run(list(map(str, args)), check=True, **kwargs)


def run_tests(source, build, env):
    command = ['ctest', '--test-dir', build, '--output-on-failure', '--no-tests=error']
    if source.name == 'holonight-shell':
        run('python3', source / 'scripts/run-isolated-test.py', '--hide-host', '--build-dir', build,
            *command, env=env)
        return
    # A private address alone still permits activation of host-installed services.
    with tempfile.TemporaryDirectory(prefix='holonight-test-bus-') as directory:
        config = Path(directory) / 'bus.conf'
        config.write_text(f'''<busconfig><type>session</type><listen>unix:tmpdir={directory}</listen>
<policy context="default"><allow send_destination="*"/><allow receive_sender="*"/>
<allow own="*"/></policy></busconfig>''')
        run('dbus-run-session', f'--config-file={config}', '--', *command, env=env)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prefix', type=Path, default=ROOT / 'build/integration/prefix')
    parser.add_argument('--tests', action='store_true')
    args = parser.parse_args()
    prefix = args.prefix.resolve()
    env = dict(os.environ, CMAKE_PREFIX_PATH=str(prefix), QML_IMPORT_PATH=str(prefix / 'lib/qt6/qml'),
               LD_LIBRARY_PATH=str(prefix / 'lib'), QT_QPA_PLATFORM='offscreen', QSG_RHI_BACKEND='software')
    for name in ORDER:
        source = ROOT / name
        build = ROOT / 'build/integration' / name
        if name == 'holonight-wallpapers':
            stage_wallpapers(source, prefix / 'share/backgrounds/holonight')
            continue
        if name == 'holonight-icons':
            run('python3', source / 'scripts/build.py', env=env)
            if args.tests:
                run('python3', '-m', 'unittest', 'discover', '-s', 'tests', '-v', cwd=source, env=env)
            continue
        options = ['-DBUILD_DEMO=OFF', '-DBUILD_CONTROLS_GALLERY=OFF', '-DBUILD_QT5_PROBES=OFF']
        options.extend(f'-D{option}' for option in CATALOG[name].options)
        if name == 'holonight-shell':
            # Native test isolation hides user-managed interpreters under /home.
            options.append('-DPython3_EXECUTABLE=/usr/bin/python3')
        test = 'ON' if args.tests else 'OFF'
        run('cmake', '-S', source, '-B', build, '-G', 'Ninja', '-DCMAKE_BUILD_TYPE=Release',
            f'-DCMAKE_INSTALL_PREFIX={prefix}', '-DCMAKE_INSTALL_LIBDIR=lib',
            f'-DCMAKE_PREFIX_PATH={prefix}', f'-DQML_IMPORT_PATH={prefix}/lib/qt6/qml',
            f'-DBUILD_TESTS={test}', f'-DBUILD_TESTING={test}', *options, env=env)
        run('cmake', '--build', build, '--parallel', (os.environ.get('JOBS') or subprocess.check_output(['nproc'], text=True).strip()), env=env)
        if name == 'holonight-images':
            runtime = Path(tempfile.mkdtemp(prefix='runtime-', dir=build)) / 'bundle'
            run('python3', source / 'scripts/prepare-isolated-runtime.py', '--helper',
                build / 'holonight-images-helper', '--plugins', '/usr/lib/qt6/plugins', '--output', runtime)
            run('cmake', '-S', source, '-B', build, f'-DHOLONIGHT_IMAGES_RUNTIME_BUNDLE={runtime}', env=env)
        if args.tests:
            # Prefer this component's freshly built libraries over its previous
            # installation when reusing a development prefix.
            test_env = dict(env, LD_LIBRARY_PATH=f'{build}:{prefix / "lib"}')
            run_tests(source, build, test_env)
        install_env = dict(env, DESTDIR=str(build / 'stage')) if name == 'holonight-hyprlock' else env
        run('cmake', '--install', build, env=install_env)


if __name__ == '__main__':
    main()
