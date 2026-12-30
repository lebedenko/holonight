#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Prepare native component payloads and explicitly deploy or resume them."""
import argparse
import configparser
from contextlib import nullcontext
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile

import install_fedora
from install_catalog import (ASSET_ONLY_SUBMODULES, BASE_PACKAGES, CATALOG, DESKTOP_COMPONENTS,
                             GRUB, WM, select, stage_wallpapers)
from install_state import (STATE, RUNTIME, ancestors, atomic, digest, inventory, lock,
                           manifest_text, parse_manifest, protected_ancestors, protected_copy, read_manifest, row_state, snapshot, sync)

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / '.source-install'
PORTAL_BUS = 'org.freedesktop.impl.portal.desktop.holonight'
PORTAL_UNIT = 'xdg-desktop-portal-holonight.service'
PORTAL_EXECUTABLE = '/usr/libexec/xdg-desktop-portal-holonight'
PORTAL_DESCRIPTORS = {
    '/usr/share/xdg-desktop-portal/portals/holonight.portal': ('FileChooser', 'AppChooser', 'Settings', 'Screenshot'),
    '/usr/share/xdg-desktop-portal/portals/holonight-access.portal': ('Access',),
}


def run(*args, destdir=None, **kwargs):
    command = list(map(str, args))
    if destdir is not None:
        kwargs['env'] = dict(os.environ, DESTDIR=str(destdir))
    try:
        return subprocess.run(command, check=True, **kwargs)
    except subprocess.CalledProcessError as error:
        line = shlex.join(command)
        if destdir is not None:
            line = 'DESTDIR=' + shlex.join([str(destdir)]) + ' ' + line
        if (source := kwargs.get('input')) is not None:
            # Keep the probe on one line while preserving its trailing newline.
            escaped = source.replace('\\', '\\\\').replace('\n', '\\n')
            line = shlex.join(['printf', '%b', escaped]) + ' | ' + line
        print(f'error: command failed (exit {error.returncode})\n{line}', file=sys.stderr)
        raise


def output(*args):
    return run(*args, stdout=subprocess.PIPE, text=True).stdout.strip()


def distribution(release=Path('/etc/os-release')):
    if not release.is_file():
        if release == Path('/etc/os-release'):
            raise ValueError('cannot read /etc/os-release')
        return None
    fields = dict(line.split('=', 1) for line in release.read_text().splitlines()
                  if line.startswith(('ID=', 'ID_LIKE=')))
    if fields.get('ID', '').strip('"\'') == 'fedora':
        return 'fedora'
    if any('arch' in value.lower() for value in fields.values()):
        return 'arch'
    return None


def host_identity(selection=()):
    if distribution() == 'fedora':
        packages = install_fedora.rpm_output(
            run, '-qa', '--qf', '%{NAME} %{EPOCHNUM}:%{VERSION}-%{RELEASE}.%{ARCH} %{INSTALLTID}\\n')
        identity = [sorted(packages.splitlines())]
        if not selection or set(selection) - set(ASSET_ONLY_SUBMODULES):
            identity.append(vars(install_fedora.native_qt(output)))
        return hashlib.sha256(json.dumps(identity, default=str, sort_keys=True).encode()).hexdigest()
    return hashlib.sha256(output('pacman', '-Q').encode()).hexdigest()


def source_identity(name):
    source = ROOT / name
    revision = output('git', '-C', source, 'rev-parse', 'HEAD')
    status = output('git', '-C', source, 'status', '--porcelain', '--untracked-files=normal')
    checksum = hashlib.sha256()
    files = run('git', '-C', source, 'ls-files', '-z', '--cached', '--others', '--exclude-standard',
                stdout=subprocess.PIPE).stdout
    for relative in sorted(set(files.split(b'\0')) - {b''}):
        path = source / os.fsdecode(relative)
        checksum.update(relative + b'\0')
        if path.is_symlink() or path.is_file():
            checksum.update(digest(path).encode())
            checksum.update(str(path.lstat().st_mode).encode())
        else:
            checksum.update(b'missing-or-submodule')
    if name == WM:
        for helper in ('scripts/wm.sh', 'packaging/wm/holonight-desktop.desktop'):
            checksum.update(digest(ROOT / helper).encode())
    return {'revision': revision, 'identity': checksum.hexdigest(), 'dirty': bool(status)}


def grub_prerequisites(platform):
    imagemagick = 'ImageMagick' if platform == 'fedora' else 'imagemagick'
    tools = {
        ('python3',): ('python', 'python3'),
        ('inkscape',): ('inkscape', 'inkscape'),
        ('grub-mkfont', 'grub2-mkfont'): ('grub', 'grub2-tools-extra'),
        ('grub-script-check', 'grub2-script-check'): ('grub', 'grub2-tools'),
    }
    missing = []
    for commands, packages in tools.items():
        if not any(shutil.which(command) for command in commands):
            missing.append(f'{" or ".join(commands)} (package {packages[platform == "fedora"]})')
    if not shutil.which('magick') or not output('magick', '-version').startswith('Version: ImageMagick 7.'):
        missing.append(f'magick from ImageMagick 7 (package {imagemagick})')
    if missing:
        raise ValueError(f'{GRUB} prerequisites on {platform}: ' + ', '.join(missing))


def stage_grub(source, work, payload):
    theme = work / 'theme'
    archive = payload / 'usr/share/holonight-grub/holonight-grub.tar.gz'
    archive.parent.mkdir(parents=True)
    run('python3', source / 'scripts/build.py', theme, '--bundled-only')
    run('python3', source / 'tests/check.py', theme)
    run('python3', source / 'scripts/package.py', theme, archive)
    archive.chmod(0o644)


def check_wm_shell(root):
    launcher = root / 'usr/bin/holonight-session'
    if (not os.access(launcher, os.X_OK) or '/usr/lib/holonight-wm/labwc' not in launcher.read_text()
            or not os.access(root / 'usr/bin/holonight-shell', os.X_OK)):
        raise ValueError('HoloNight Desktop requires a compatible Shell. Install holonight-shell holonight-wm together.')


def preflight(selection, pinned, *, root=Path('/'), check=False, yes=False):
    platform = distribution()
    if platform not in ('arch', 'fedora'):
        raise ValueError('source installation requires Arch Linux, an Arch derivative, or Fedora')
    if os.environ.get('HOLONIGHT_EXTERNAL_PREFIX'):
        raise ValueError('system deployment requires package-managed external libraries')
    if WM in selection:
        if platform != 'arch':
            raise ValueError('HoloNight WM is Arch-only and unsupported on Fedora')
        if 'holonight-shell' not in selection:
            check_wm_shell(root)
    if GRUB in selection:
        grub_prerequisites(platform)
    if selection and not set(selection) - set(ASSET_ONLY_SUBMODULES):
        for tool in ('git', 'rpm' if platform == 'fedora' else 'pacman'):
            if not shutil.which(tool):
                raise ValueError(f'missing required command: {tool}')
        for name in selection:
            validate_pin(name, pinned or platform == 'fedora')
        return
    if platform == 'fedora':
        if not shutil.which('git'):
            raise ValueError('missing required command: git')
        for name in selection:
            validate_pin(name, True)
        install_fedora.prerequisites(run, ROOT, WORK, selection, check, yes)
        install_fedora.native_qt(output)
    manager = 'rpm' if platform == 'fedora' else 'pacman'
    for tool in ('git', 'cmake', 'ninja', 'pkg-config', manager, 'c++'):
        if not shutil.which(tool):
            raise ValueError(f'missing required command: {tool}')
    if platform == 'arch':
        packages = set(BASE_PACKAGES)
        for name in selection:
            packages.update(CATALOG[name].packages)
            if 'desktop' in CATALOG[name].hooks:
                packages.add('desktop-file-utils')
        run('pacman', '-T', *sorted(packages))
        if WM in selection:
            run('pkg-config', '--exists', 'wlroots-0.20 >= 0.20.1', 'wlroots-0.20 < 0.21.0')
            run('pacman', '-Qk', 'labwc')
    if 'holonight-settings' in selection:
        run('pkg-config', '--exists', 'xkbregistry')
    run('c++', '-std=c++23', '-x', 'c++', '-fsyntax-only', '-',
        input='#include <expected>\nint main(){std::expected<int,int> v(1); return *v-1;}\n', text=True)
    if 'holonight-greeter' in selection:
        if platform == 'arch' and root == Path('/'):
            account = output('getent', 'passwd', 'greeter').split(':')
            if len(account) == 7 and account[5] == '/':
                print('warning: the greeter account has / as its home. Configure a private, '
                      'greeter-owned /var/lib/greeter before enabling HoloNight Greeter in greetd.',
                      file=sys.stderr)
        else:
            run('getent', 'passwd', 'greetd' if platform == 'fedora' else 'greeter', stdout=subprocess.DEVNULL)
    if platform == 'arch':
        for name in selection:
            validate_pin(name, pinned)


def validate_pin(name, pinned):
    if not (ROOT / name / '.git').exists():
        raise ValueError(f'component is not initialized: {name}')
    if pinned:
        entry = output('git', '-C', ROOT, 'ls-tree', 'HEAD', name).split()
        if len(entry) < 3 or entry[:2] != ['160000', 'commit']:
            raise ValueError(f'no umbrella pin for {name}')
        if output('git', '-C', ROOT / name, 'rev-parse', 'HEAD') != entry[2]:
            raise ValueError(f'{name} differs from the umbrella pin')


def merge_prefix(payload, prefix):
    """Keep identical staged entries and mtimes; ownership was checked separately."""
    for path in sorted(payload.rglob('*')):
        target = prefix / path.relative_to(payload)
        ancestors(target)
        state = snapshot(path)
        if state[0] == 'd':
            target.mkdir(parents=True, exist_ok=True)
        elif snapshot(target) != state:
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.is_symlink() or target.is_file():
                target.unlink()
            if path.is_symlink():
                target.symlink_to(os.readlink(path))
            else:
                shutil.copy2(path, target)


def prepare(selection, args):
    coordinated = not args.components
    mode = 'coordinated' if coordinated else 'selected-' + hashlib.sha256('\n'.join(selection).encode()).hexdigest()[:16]
    cache = WORK if coordinated else WORK / 'caches' / mode
    cache.mkdir(parents=True, exist_ok=True)
    # A stable prefix is part of the build configuration. Reconcile inventories,
    # rather than discarding the prefix and forcing dependent rebuilds.
    prefix = cache / ('stage' if coordinated else 'prefix')
    prefix.mkdir(exist_ok=True)
    previous = read_manifest(cache / 'prefix.tsv')
    if not (cache / 'prefix.tsv').exists() and any(prefix.iterdir()):
        # Import the previous installer's recorded inventories while retaining
        # its existing build and prefix paths. Never infer ownership by filename.
        owners = {}
        for component in CATALOG:
            recorded = cache / 'module-paths' / component
            if recorded.exists():
                for path in recorded.read_text().splitlines():
                    if path in owners and owners[path] != component:
                        raise ValueError(f'duplicate legacy staged ownership: {path}')
                    owners[path] = component
        for path, row in inventory(prefix, 'umbrella', 'legacy-cache').items():
            if row[2] != 'd' and path not in owners:
                raise ValueError(f'unrecorded legacy staged entry: {path}; preserve or explicitly discard the old stage before preparing again')
            row[0] = owners.get(path, 'umbrella')
            previous[path] = row
    current = {}
    attempt = Path(tempfile.mkdtemp(prefix='prepared-', dir=WORK))
    atomic(attempt / 'status.json', json.dumps({'status': 'preparing', 'selection': selection}))
    host = host_identity(selection)
    components = {}
    qt = (install_fedora.native_qt(output)
          if distribution() == 'fedora' and set(selection) - set(ASSET_ONLY_SUBMODULES) else None)
    libdir = Path(output('rpm', '--eval', '%{_libdir}')).relative_to('/usr') if qt else Path('lib')
    qml = Path('usr') / libdir / 'qt6/qml'
    for name in selection:
        source = ROOT / name
        identity = source_identity(name)
        print(f'==> Preparing {name}' + (' (dirty checkout)' if identity['dirty'] else ''), flush=True)
        payload = attempt / name
        payload.mkdir()
        build = cache / 'build' / name
        options = ['CMAKE_BUILD_TYPE=Release', 'CMAKE_INSTALL_PREFIX=/usr',
                   f'CMAKE_PREFIX_PATH={prefix}/usr', 'BUILD_TESTS=OFF', 'BUILD_TESTING=OFF',
                   'ENABLE_COVERAGE=OFF', *CATALOG[name].options]
        if qt:
            options += [f'CMAKE_INSTALL_LIBDIR={libdir}', f'Qt6_DIR={qt.cmake}',
                        'CMAKE_POSITION_INDEPENDENT_CODE=ON']
            qml_paths = f'{prefix / qml};{qt.qml}'
        else:
            qml_paths = str(prefix / qml)
        if name == 'holonight-shell':
            enabled = 'ON' if getattr(args, 'profile_shell', False) else 'OFF'
            options.append(f'HOLONIGHT_SHELL_PROFILE_SYMBOLS={enabled}')
        if name == 'holonight-appearance-adapters':
            options += [f'HOLONIGHT_QT_DIR={prefix}/usr', f'HOLONIGHT_CONFIG_DIR={prefix}/usr']
        if qt or name in ('holonight-file-browser', 'holonight-viewer', 'holonight-files', 'xdg-desktop-portal-holonight'):
            options += [f'QML_IMPORT_PATH={qml_paths}']
        if name == 'holonight-ai':
            options += [f'HOLONIGHT_QML_IMPORT_PATH={qml_paths}']
        if name == 'holonight-wallpapers':
            stage_wallpapers(source, payload / 'usr/share/backgrounds/holonight')
        elif name == WM:
            if 'holonight-shell' in selection:
                check_wm_shell(attempt / 'holonight-shell')
            options = ['scripts/wm.sh', 'build']
            run(ROOT / options[0], options[1], build)
            run('install', '-Dm755', build / 'labwc', payload / 'usr/lib/holonight-wm/labwc')
            entry = 'holonight-desktop.desktop'
            run('install', '-Dm644', ROOT / 'packaging/wm' / entry, payload / 'usr/share/wayland-sessions' / entry)
        elif name == GRUB:
            stage_grub(source, attempt / 'grub-build', payload)
        elif name == 'holonight-icons':
            run('python3', source / 'scripts/stage.py', '--destdir', payload)
            if shutil.which('gtk-update-icon-cache'):
                for theme in ('HoloNight', 'HoloNight-Dark'):
                    run('gtk-update-icon-cache', '-q', '-t', '-f', payload / 'usr/share/icons' / theme)
        else:
            run('cmake', '-S', source, '-B', build, '-G', 'Ninja', '-U', '*[Hh]olo*_DIR', *['-D' + option for option in options])
            run('cmake', '--build', build, '--parallel')
            if name == 'holonight-images':
                bundle = (Path((build / 'installer-runtime.path').read_text())
                          if (build / 'installer-runtime.path').exists() else build / 'installer-runtime')
                bundle_key = hashlib.sha256((digest(build / 'holonight-images-helper') + digest(source / 'scripts/prepare-isolated-runtime.py') + host).encode()).hexdigest()
                key_file = build / 'installer-runtime.key'
                valid = key_file.exists() and key_file.read_text() == bundle_key and bundle.is_dir()
                if valid:
                    try:
                        run(build / 'holonight-images-helper', '--verify-runtime', bundle)
                    except subprocess.CalledProcessError:
                        valid = False
                if not valid:
                    bundle = Path(tempfile.mkdtemp(prefix='runtime-', dir=build)) / 'bundle'
                    run('python3', source / 'scripts/prepare-isolated-runtime.py', '--helper',
                        build / 'holonight-images-helper', '--plugins', qt.plugins if qt else '/usr/lib/qt6/plugins', '--output', bundle)
                    # Keep failed/old bundles for diagnosis; the pointer is published only after verification.
                    atomic(build / 'installer-runtime.path', str(bundle))
                elif (build / 'installer-runtime.path').exists():
                    bundle = Path((build / 'installer-runtime.path').read_text())
                atomic(key_file, bundle_key)
                run('cmake', '-S', source, '-B', build, f'-DHOLONIGHT_IMAGES_RUNTIME_BUNDLE={bundle}')
            run('cmake', '--install', build, destdir=payload)
        if source_identity(name) != identity:
            raise ValueError(f'source changed while preparing {name}; prepare again')
        if qt and name not in ASSET_ONLY_SUBMODULES:
            if name == 'holonight-qt':
                qml = install_fedora.qml_root(payload)
            elif name == 'holonight-shell' and 'holonight-qt' not in selection:
                qml = install_fedora.qml_root(Path('/'))
            install_fedora.normalize_payload(payload, qt, qml, libdir)
            if name == 'holonight-greeter':
                install_fedora.configure_greeter(payload)
        rows = inventory(payload, name, identity['revision'])
        for path, row in rows.items():
            if path in current and (row[2] != 'd' or current[path][2:4] != row[2:4]):
                raise ValueError(f'multiple components install {path}: {current[path][0]} and {name}')
            if path in previous and previous[path][0] == name:
                previous.pop(path)
            current[path] = row
        # Remove obsolete staged provider entries before configuring a consumer.
        for path, row in list(previous.items()):
            if row[0] == name:
                target = prefix / path.lstrip('/')
                if snapshot(target) == row_state(row):
                    if row[2] == 'd':
                        try:
                            target.rmdir()
                        except OSError:
                            pass
                    else:
                        target.unlink()
                previous.pop(path)
        merge_prefix(payload, prefix)
        atomic(cache / 'prefix.tsv', manifest_text({**previous, **current}), 0o644)
        components[name] = {**identity, 'options': options, 'inventory': rows, 'host': host}
        if name == 'holonight-images':
            components[name]['bundle_inputs'] = bundle_key
    if 'xdg-desktop-portal-holonight' in selection:
        validate_portal(attempt / 'xdg-desktop-portal-holonight')
    if host_identity(selection) != host:
        raise ValueError('host packages changed during preparation; prepare again')
    record = {'selection': selection, 'host': host, 'components': components, 'root': str(args.root),
              'protected_images': args.protected_images_runtime or args.root == Path('/'),
              'maintenance': args.maintenance_migrate_images_runtime}
    atomic(attempt / 'prepared.json', json.dumps(record, sort_keys=True))
    atomic(WORK / 'prepared.path', str(attempt))
    return attempt, record


def validate_portal(payload):
    def read_entry(relative, *sections):
        path = payload / relative.lstrip('/')
        if not path.is_file() or path.is_symlink():
            raise ValueError(f'missing regular portal entry: {relative}')
        parser = configparser.ConfigParser(interpolation=None, delimiters=('=',), comment_prefixes=('#',))
        parser.optionxform = str
        try:
            parser.read_string(path.read_text(encoding='utf-8'), source=relative)
        except configparser.Error as error:
            raise ValueError(f'invalid portal entry: {relative}: {error}') from error
        if parser.sections() != list(sections) or parser.defaults():
            raise ValueError(f'invalid portal entry section: {relative}')
        return parser

    executable = payload / PORTAL_EXECUTABLE.lstrip('/')
    if not executable.is_file() or executable.is_symlink() or not executable.stat().st_mode & 0o111:
        raise ValueError(f'missing regular portal executable: {PORTAL_EXECUTABLE}')
    for relative, interfaces in PORTAL_DESCRIPTORS.items():
        entry = read_entry(relative, 'portal')['portal']
        advertised = entry.get('Interfaces', '').removesuffix(';').split(';')
        expected = [f'org.freedesktop.impl.portal.{name}' for name in interfaces]
        if entry.get('DBusName') != PORTAL_BUS or sorted(advertised) != sorted(expected):
            raise ValueError(f'incorrect portal bus name or interfaces: {relative}')
    relative = f'/usr/share/dbus-1/services/{PORTAL_BUS}.service'
    service = read_entry(relative, 'D-BUS Service')['D-BUS Service']
    if (service.get('Name') != PORTAL_BUS or service.get('SystemdService') != PORTAL_UNIT
            or service.get('Exec') not in (PORTAL_EXECUTABLE, f'"{PORTAL_EXECUTABLE}"')):
        raise ValueError(f'incorrect portal activation service: {relative}')
    relative = f'/usr/lib/systemd/user/{PORTAL_UNIT}'
    unit = read_entry(relative, 'Unit', 'Service')
    if (unit['Unit'].get('PartOf') != 'graphical-session.target'
            or unit['Unit'].get('After') != 'graphical-session.target'
            or unit['Service'].get('Type') != 'dbus'
            or unit['Service'].get('BusName') != PORTAL_BUS
            or unit['Service'].get('ExecStart') not in (PORTAL_EXECUTABLE, f'"{PORTAL_EXECUTABLE}"')):
        raise ValueError(f'incorrect portal user unit: {relative}')


def validate_prepared(attempt, record):
    if host_identity(record.get('selection', ())) != record['host']:
        raise ValueError('host dependencies changed; run install again without --resume to prepare again')
    for name, component in record['components'].items():
        actual = inventory(attempt / name, name, component['revision'])
        parse_manifest(manifest_text(actual))
        if actual != component['inventory']:
            raise ValueError(f'prepared payload changed: {name}; prepare again')


def save_transaction(state, transaction):
    atomic(state / 'transaction.json', json.dumps(transaction, sort_keys=True))


def approved(args, selection):
    print('==> Deployment selection: ' + ', '.join(selection), flush=True)
    if args.command == 'install':
        print('==> Deployment may replace untracked files or symlinks at staged destinations '
              'and modified managed executables after checking package ownership. '
              'Atomic replacement discards the old entry without a backup. '
              'Matching entries keep their inode.', flush=True)
    if not args.yes and input(f'Deploy prepared operation into {args.root}? [y/N] ').lower() not in ('y', 'yes'):
        raise ValueError('operation cancelled; prepared payloads retained for --resume')


def check_replacement_ownership(root, transaction):
    target_release = root / 'etc/os-release'
    if distribution(target_release) == 'fedora' or (not target_release.exists() and distribution() == 'fedora'):
        check_rpm_ownership(root, transaction)
        return
    prior = transaction['previous_manifest']
    candidates = [action['path'] for action in transaction['actions']
                  if action.get('executable_repair')
                  or (action['path'] not in prior and action['previous'] and action['intended']
                      and action['previous'][0] in ('f', 'l') and action['intended'][0] in ('f', 'l'))]
    if not candidates:
        return
    try:
        listing = run('pacman', '--root', root, '-Qql', capture_output=True,
                      text=True, errors='surrogateescape', env={**os.environ, 'LC_ALL': 'C'})
    except (OSError, subprocess.CalledProcessError) as error:
        detail = getattr(error, 'stderr', None) or str(error)
        raise ValueError(f'cannot read pacman file inventory for {root}: {detail.strip()}') from error
    # A local query can warn about absent sync databases. Local file read errors
    # can also be printed to stderr even when pacman exits successfully.
    diagnostics = [line for line in listing.stderr.splitlines()
                   if not (line.startswith("warning: database file for '")
                           and line.endswith("does not exist (use '-Sy' to download)"))]
    if diagnostics:
        raise ValueError(f'cannot read pacman file inventory for {root}: ' + '\n'.join(diagnostics))
    claimed = {line.rstrip('/') for line in listing.stdout.split('\n')}
    inventory_root = root.resolve()  # pacman prefixes file paths with the canonical target root.
    for name in candidates:
        if str(inventory_root / name.lstrip('/')) in claimed:
            raise ValueError(f'package-owned collision: {root / name.lstrip("/")}')


def check_rpm_ownership(root, transaction):
    candidates = {action['path'] for action in transaction['actions']
                  if any(entry and entry[0] != 'd'
                         for entry in (action['previous'], action['intended']))}
    if not candidates:
        return
    try:
        # RPM may treat a missing database as an empty inventory. Require its
        # database directory to exist before any query against the target.
        database = Path(output('rpm', '--eval', '%{_dbpath}'))
        if not database.is_absolute() or not (root / database.relative_to('/') / 'rpmdb.sqlite').is_file():
            raise ValueError(f'missing RPM database at {database}')
        install_fedora.rpm_output(run, '--root', root, '--dbpath', database, '--verifydb',
                                 executable='rpmdb')
        files = install_fedora.rpm_output(run, '--root', root, '--dbpath', database,
                                         '-qa', '--qf', '[%{FILENAMES}\\n]')
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise ValueError(f'cannot read RPM file inventory for {root}: {error}') from error
    collision = candidates.intersection(files.splitlines())
    if collision:
        raise ValueError(f'package-owned collision: {root / min(collision).lstrip("/")}')


def repairable_executable(name, prior, row, actual, selection):
    return (prior[0] == row[0] and row[0] in selection
            and name.startswith(('/usr/bin/', '/usr/libexec/')) and not runtime_path(name)
            and actual[0] == 'f'
            and all(record[2] == 'f' and int(record[3], 8) & 0o111 for record in (prior, row)))


def new_transaction(root, state, selection, incoming, removing, attempt=None, defer=False):
    old = read_manifest(state / 'manifest.tsv')
    intended = {name: row for name, row in old.items() if row[0] not in selection or row[2] == 'd'}
    actions = []
    for name in sorted(set(old) | set(incoming), key=lambda n: (len(Path(n).parts), n)):
        prior, row = old.get(name), incoming.get(name)
        if row and prior and row[2] != 'd' and prior[0] not in (*selection, 'umbrella'):
            raise ValueError(f'path belongs to unselected component: {name}')
        if not row and (not prior or prior[0] not in selection):
            continue
        path = root / name.lstrip('/')
        if root == Path('/'):
            protected_ancestors(path)
        try:
            actual = snapshot(path)
        except ValueError:
            if not removing:
                raise
            print(f'preserved path under symlinked parent: {path}', file=sys.stderr)
            if prior:
                intended[name] = prior
            continue
        if row:
            repair = False
            if row[2] == 'd':
                if actual and actual[0] != 'd':
                    raise ValueError(f'installation directory is occupied: {path}')
            elif actual and not prior:
                if row[0] == WM or runtime_path(name) or name in PORTAL_DESCRIPTORS:
                    raise ValueError(f'unmanaged collision at protected destination: {path}; resolve it manually')
                if actual[0] == 'd':
                    raise ValueError(f'installation destination is a directory: {path}')
            elif actual and actual != row_state(prior) and actual != row_state(row):
                repair = repairable_executable(name, prior, row, actual, selection)
                if not repair:
                    raise ValueError(f'preserve modified path: {path}; resolve it manually')
            intended[name] = row
            if row[2] == 'd' and actual:
                row = [*row[:3], actual[1], *row[4:]]
                intended[name] = row
            actions.append({'path': name, 'previous': actual, 'intended': row_state(row),
                            'owner': row[0]})
            if repair:
                actions[-1]['executable_repair'] = True
        elif actual and actual != row_state(prior):
            print(f'preserved modified path: {path}', file=sys.stderr)
            intended[name] = prior
        elif actual:
            actions.append({'path': name, 'previous': actual, 'intended': None, 'owner': prior[0]})
            intended.pop(name, None)
        else:
            intended.pop(name, None)
    if removing:
        scheduled = {action['path'] for action in actions}
        for name, row in old.items():
            if row[2] != 'd' or name in scheduled or any(p.startswith(name + '/') and r[2] != 'd' for p, r in intended.items()):
                continue
            path = root / name.lstrip('/')
            try:
                actual = snapshot(path)
            except ValueError:
                continue
            if actual == row_state(row):
                actions.append({'path': name, 'previous': actual, 'intended': None, 'owner': row[0]})
                intended.pop(name, None)
            elif actual is None:
                intended.pop(name, None)
    # Directories are removed last. Failure to remove nonempty shared directories is harmless.
    actions.sort(key=lambda a: (a['intended'] is None, -len(Path(a['path']).parts)
                               if a['intended'] is None else len(Path(a['path']).parts), a['path']))
    transaction = {'selection': selection, 'previous_manifest': old, 'manifest': intended, 'actions': actions,
                   'attempt': str(attempt) if attempt else None, 'removing': removing,
                   'done': [], 'status': 'pending', 'root': str(root)}
    check_replacement_ownership(root, transaction)
    if not defer:
        save_transaction(state, transaction)
    return transaction


def execute(root, state, transaction):
    if transaction['attempt']:
        payload = Path(transaction['attempt'])
        validate_prepared(payload, json.loads((payload / 'prepared.json').read_text()))
    images_after_payload = transaction.get('images_after_payload', False)
    if not images_after_payload:
        images_step(root, state, transaction)
    relabel = (root == Path('/') and not transaction['removing']
               and distribution() == 'fedora' and Path('/sys/fs/selinux/enforce').exists())
    for index, action in enumerate(transaction['actions']):
        path = root / action['path'].lstrip('/')
        if root == Path('/'):
            protected_ancestors(path)
        actual = snapshot(path)
        expected = action['intended']
        if index in transaction['done']:
            if actual != expected and not (expected is None and action['previous'][0] == 'd' and actual and actual[0] == 'd'):
                raise ValueError(f'completed transaction path changed; preserved: {path}')
            continue
        if actual != action['previous'] and actual != expected:
            raise ValueError(f'transaction conflict; preserved: {path}')
        transaction['active'] = index
        save_transaction(state, transaction)  # Intent is durable before each mutation.
        if actual != expected:
            if expected is None:
                if actual and actual[0] == 'd':
                    try:
                        path.rmdir()
                    except OSError:
                        prior = transaction['previous_manifest'].get(action['path'])
                        if prior:
                            transaction['manifest'][action['path']] = prior
                elif actual:
                    path.unlink()
            elif expected[0] == 'd':
                path.mkdir(parents=True, exist_ok=True, mode=int(expected[1], 8))
                # Existing shared directories retain their host permissions.
            else:
                source = Path(transaction['attempt']) / action['owner'] / action['path'].lstrip('/')
                path.parent.mkdir(parents=True, exist_ok=True)
                if expected[0] == 'f':
                    atomic(path, source.read_bytes(), int(expected[1], 8))
                else:
                    temporary = path.parent / ('.holonight-link-' + str(os.getpid()))
                    temporary.symlink_to(os.readlink(source))
                    os.replace(temporary, path)
                    sync(path.parent)
            sync(path.parent)
        if action.get('executable_repair'):
            print(f'==> Replaced modified executable: {path}', flush=True)
        if actual is None and action['previous'] and action['previous'][0] == 'd':
            transaction['manifest'].pop(action['path'], None)
        transaction['done'].append(index)
        save_transaction(state, transaction)
    if relabel:
        paths = ''.join(action['path'] + '\0' for action in transaction['actions'] if action['intended'])
        if paths:
            run('restorecon', '-0', '-i', '-f', '-', input=paths, text=True)
    if transaction.get('attempt') and 'holonight-images' in transaction['selection'] and not transaction.get('images'):
        helper = Path(transaction['attempt']) / 'holonight-images' / RUNTIME.lstrip('/') / 'usr/libexec/holonight-images-helper'
        run(helper, '--verify-runtime', root / RUNTIME.lstrip('/'))
    if 'holonight-icons' in transaction['selection'] and not transaction['removing']:
        for theme in ('HoloNight', 'HoloNight-Dark'):
            name = f'/usr/share/icons/{theme}/icon-theme.cache'
            if name in transaction['manifest']:
                path = root / name.lstrip('/')
                if snapshot(path) != row_state(transaction['manifest'][name]):
                    raise ValueError(f'icon cache changed: {path}')
                os.utime(path, None, follow_symlinks=False)
    if images_after_payload:
        verify_deployment(root, transaction, report=False)
        images_step(root, state, transaction)
    # A repeated publication is safe only while the manifest matches either side.
    current = read_manifest(state / 'manifest.tsv')
    if current not in (transaction['previous_manifest'], transaction['manifest']):
        raise ValueError('ownership manifest changed during transaction; preserved')
    atomic(state / 'manifest.tsv', manifest_text(transaction['manifest']), 0o644)
    transaction['published'] = True
    save_transaction(state, transaction)
    refresh(root, transaction['selection'], transaction['removing'], state, transaction)
    verify_deployment(root, transaction)
    report_package_helper(root, transaction['selection'], transaction['removing'])
    image_journal = state / 'images-transaction.json'
    if image_journal.exists():
        os.replace(image_journal, state / 'images-transaction.completed.json')
        sync(state)
    transaction['status'] = 'complete'
    save_transaction(state, transaction)


def verify_deployment(root, transaction, report=True):
    """Verify selected installed files before declaring the deployment complete."""
    if transaction['removing']:
        return
    # The manifest also retains ownership of modified obsolete files.
    installed = {action['path'] for action in transaction['actions'] if action['intended'] is not None}
    revisions = {}
    for name, row in transaction['manifest'].items():
        if name not in installed or row[0] not in transaction['selection'] or row[2] == 'd' or runtime_path(name):
            continue
        if snapshot(root / name.lstrip('/')) != row_state(row):
            raise ValueError(f'deployment verification failed: {name}; retry with --resume')
        revisions[row[0]] = row[1]
    if report:
        for component, revision in sorted(revisions.items()):
            print(f'==> Verified installed {component}: {revision}', flush=True)


def report_package_helper(root, selection, removing):
    """Inspect activation and running code without starting or stopping a transaction."""
    if root != Path('/') or removing or 'holonight-pkg-manager' not in selection:
        return
    unit = 'holonight-package-helper.service'
    expected = '/usr/libexec/holonight-package-helper'
    start = output('systemctl', 'show', unit, '--property=ExecStart', '--value')
    if f'path={expected} ;' not in start:
        raise ValueError(f'{unit} does not activate {expected}: {start}')
    print(f'==> Verified activation: {unit} -> {expected}', flush=True)
    pid = output('systemctl', 'show', unit, '--property=MainPID', '--value')
    if pid != '0':
        try:
            running = Path(f'/proc/{int(pid)}/exe').stat()
        except FileNotFoundError:
            return  # The idle helper exited during inspection.
        installed = Path(expected).stat()
        if (running.st_dev, running.st_ino) != (installed.st_dev, installed.st_ino):
            print('==> Helper is still running the previous executable. Let it finish and exit '
                  '(normally after 60 seconds idle); the next activation uses the installed build. '
                  'Do not restart it during a transaction.', flush=True)
    print('==> Reopen HoloNight Packages after installation. Existing GUI/session processes '
          'keep their loaded code; restarting the desktop shell is not required for helper activation.', flush=True)


def runtime_path(path):
    return path == RUNTIME or path.startswith(RUNTIME + '/') or path == '/usr/libexec/holonight-images/.images-install.lock'


def images_command(root, state, images, check=False):
    command = ['python3', str(ROOT / 'scripts/manage-images-generations.py'), images['command'],
               '--runtime', str(root / RUNTIME.lstrip('/')), '--ownership-manifest', str(state / 'manifest.tsv'),
               '--helper', images.get('helper', str(Path(images.get('source', '/')) / 'usr/libexec/holonight-images-helper')),
               '--revision', images['revision']]
    if images['command'] == 'install':
        command += ['--source', images['source']]
    if images.get('maintenance'):
        command += ['--maintenance-migrate']
    if check:
        command += ['--check']
    else:
        command += ['--emit-manifest', '--transaction-journal', str(state / 'images-transaction.json')]
    return run(*command, stdout=subprocess.PIPE, text=True).stdout


def images_step(root, state, transaction):
    images = transaction.get('images')
    if not images:
        return
    if transaction.get('images_done'):
        if not transaction.get('images_preserved'):
            for name, row in transaction.get('images_inventory', {}).items():
                if snapshot(root / name.lstrip('/')) != row_state(row):
                    raise ValueError(f'completed Images transaction path changed: {name}')
        return
    if transaction['removing'] and not (state / 'images-transaction.json').exists():
        try:
            images_command(root, state, images, check=True)
        except subprocess.CalledProcessError:
            # Preserve failures detected before any mutation. Failures after intent
            # publication remain pending so partial removals can resume safely.
            print('preserved managed Images runtime: modified, unowned, busy, or unverifiable; ownership records retained', file=sys.stderr)
            transaction['images_preserved'] = True
            transaction['images_done'] = True
            save_transaction(state, transaction)
            return
    rows = parse_manifest(images_command(root, state, images))
    transaction['manifest'] = {p: r for p, r in transaction['manifest'].items() if not runtime_path(p)}
    transaction['manifest'].update(rows)
    transaction['images_inventory'] = rows
    transaction['images_done'] = True
    save_transaction(state, transaction)


def refresh(root, selection, removing, state=None, transaction=None):
    hooks = {hook for name in selection for hook in CATALOG[name].hooks}
    commands = []
    if root != Path('/'):
        if 'greeter' in hooks and not removing:
            commands.append(['systemd-tmpfiles', f'--root={root}', '--create', 'holonight-greeter.conf'])
    else:
        if 'libraries' in hooks or any(name in selection for name in ('holonight-images', 'holonight-system-services', 'holonight-file-browser')):
            commands.append(['ldconfig'])
        if 'services' in hooks:
            commands.append(['systemctl', 'daemon-reload'])
        if 'desktop' in hooks:
            commands.append(['update-desktop-database', '/usr/share/applications'])
            if shutil.which('kbuildsycoca6'):
                kde_cache = ['kbuildsycoca6', '--noincremental']
                if distribution() == 'arch':
                    kde_cache = ['env', 'XDG_MENU_PREFIX=arch-', *kde_cache]
                commands.append(kde_cache)
        if 'greeter' in hooks and not removing:
            commands.append(['systemd-tmpfiles', '--create', 'holonight-greeter.conf'])
    for command in commands:
        if transaction is not None and command in transaction.get('refresh_done', []):
            continue
        run(*command)
        if transaction is not None:
            transaction.setdefault('refresh_done', []).append(command)
            save_transaction(state, transaction)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('install', 'uninstall', 'deploy'))
    parser.add_argument('components', nargs='*', choices=None)
    parser.add_argument('--root', type=Path, default=Path('/'))
    parser.add_argument('--yes', action='store_true')
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--resume', action='store_true', help='deploy saved payloads without configuring or building')
    parser.add_argument('--profile-shell', action='store_true',
                        help='retain DWARF in the optimized shell and its internal libraries')
    parser.add_argument('--protected-images-runtime', action='store_true')
    parser.add_argument('--maintenance-migrate-images-runtime', action='store_true')
    parser.add_argument('--prepared', type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not args.root.is_absolute() or '..' in args.root.parts:
        raise ValueError('--root must be a clean absolute path')
    if args.profile_shell and (args.command != 'install' or args.resume):
        parser.error('--profile-shell requires a fresh install; --resume uses saved build options')
    ancestors(args.root / STATE)
    if args.command == 'deploy':
        deploy(args)
        return
    if args.command == 'uninstall':
        if not args.check and args.root == Path('/') and os.geteuid() != 0:
            os.execvp('sudo', ['sudo', 'python3', str(Path(__file__).resolve()), *sys.argv[1:]])
        state = args.root / STATE
        with (nullcontext() if args.check else lock(state, protected=args.root == Path('/'))):
            previous = read_manifest(state / 'manifest.tsv')
            transaction = pending(state)
            if args.resume and transaction and transaction['removing']:
                selection = transaction['selection']
                if args.components and set(args.components) != set(selection):
                    raise ValueError('--resume requires the saved removal selection')
            else:
                if not previous:
                    raise ValueError(f'no umbrella source-install manifest exists at {state}')
                selection = select(args.components, {row[0] for row in previous.values() if row[2] != 'd'}, removing=True)
            if args.check:
                return
            approved(args, selection)
            if transaction is None:
                transaction = new_transaction(args.root, state, selection, {}, True)
            elif not args.resume or not transaction['removing'] or transaction['selection'] != selection:
                raise ValueError('pending transaction exists; retry the original operation with --resume')
            if 'holonight-images' in selection and RUNTIME + '/ownership.json' in previous and 'images' not in transaction:
                candidates = [args.root / p.lstrip('/') for p, row in previous.items()
                              if p.startswith(RUNTIME + '/generations/') and p.endswith('/usr/libexec/holonight-images-helper')
                              and snapshot(args.root / p.lstrip('/')) == row_state(row)]
                transaction['images'] = {'command': 'remove', 'helper': str(candidates[0]) if candidates else '/bin/false', 'revision': 'managed'}
                transaction['actions'] = [a for a in transaction['actions'] if not runtime_path(a['path'])]
                transaction['manifest'].update({p: r for p, r in previous.items() if runtime_path(p)})
                save_transaction(state, transaction)
            execute(args.root, state, transaction)
        return
    with (nullcontext() if args.check else lock(WORK)):
        if args.resume:
            if args.components:
                raise ValueError('--resume uses the saved selection; omit component names')
            attempt = Path((WORK / 'prepared.path').read_text())
            record = json.loads((attempt / 'prepared.json').read_text())
            if str(args.root) != record['root']:
                raise ValueError('--resume requires the original --root')
            validate_prepared(attempt, record)
        else:
            old = read_manifest(args.root / STATE / 'manifest.tsv')
            names = args.components
            fedora = distribution() == 'fedora'
            if fedora:
                if 'holonight-pkg-manager' in names:
                    raise ValueError('HoloNight Packages is Arch-only (requires libalpm)')
                if not names:
                    print('==> HoloNight Packages is Arch-only (requires libalpm); Hyprlock is opt-in on Fedora')
                    names = [name for name in DESKTOP_COMPONENTS if name not in ('holonight-pkg-manager', 'holonight-hyprlock')]
            selection = select(names, {row[0] for row in old.values() if row[2] != 'd'})
            if fedora:
                selection = [name for name in selection if name != 'holonight-pkg-manager']
            if args.profile_shell and 'holonight-shell' not in selection:
                raise ValueError('--profile-shell requires holonight-shell in the install selection')
            print('==> Expanded selection: ' + ', '.join(selection), flush=True)
            preflight(selection, pinned=not args.components, root=args.root, check=args.check, yes=args.yes)
            for provider in {dep for name in selection for dep in CATALOG[name].dependencies} - set(selection):
                provider_rows = {p: r for p, r in old.items() if r[0] == provider and r[2] != 'd'}
                for path, row in provider_rows.items():
                    if snapshot(args.root / path.lstrip('/')) != row_state(row):
                        raise ValueError(f'installed provider {provider} is modified or incomplete: {path}')
                # Externally installed providers are resolved and version-checked by CMake
                # during preparation, before any target deployment.
            if args.check:
                return
            attempt, record = prepare(selection, args)
        for name, component in record['components'].items():
            print(f"==> Prepared {name}: {component['revision']}" + (' (dirty checkout)' if component['dirty'] else ''), flush=True)
        if args.check:
            return
        if args.root == Path('/') and distribution() == 'fedora':
            install_fedora.report_shadows(record)
        if args.resume:
            print('==> Resuming saved payloads; checkout changes are not rebuilt.', flush=True)
        approved(args, record['selection'])
        command = ['python3', str(Path(__file__).resolve()), 'deploy', '--prepared', str(attempt), '--root', str(args.root)]
        if args.root == Path('/') and os.geteuid() != 0:
            command.insert(0, 'sudo')
        run(*command)
        if args.root == Path('/') and 'holonight-viewer' in record['selection']:
            if os.geteuid() == 0:
                print('==> Skipping Viewer preference extension for direct root installation')
            else:
                run('python3', ROOT / 'scripts/extend-viewer-defaults.py',
                    '/usr/share/applications/org.holonight.Viewer.desktop')


def pending(state):
    path = state / 'transaction.json'
    if not path.exists():
        return None
    ancestors(path)
    if os.geteuid() == 0 and (path.stat().st_uid != 0 or path.stat().st_mode & 0o022):
        raise ValueError('unprotected transaction record')
    if path.is_symlink():
        raise ValueError('unsafe transaction record')
    transaction = json.loads(path.read_text())
    return transaction if transaction['status'] != 'complete' else None


def deploy(args):
    attempt = args.prepared
    record = json.loads((attempt / 'prepared.json').read_text())
    if record['root'] != str(args.root):
        raise ValueError('saved preparation belongs to a different target root')
    validate_prepared(attempt, record)
    state = args.root / STATE
    with lock(state, protected=args.root == Path('/')):
        old = read_manifest(state / 'manifest.tsv')
        installed = {r[0] for r in old.values() if r[2] != 'd'}
        if distribution() == 'fedora':
            installed.discard('holonight-pkg-manager')
        if WM in record['selection'] and 'holonight-shell' not in record['selection']:
            check_wm_shell(args.root)
        expanded = select(record['selection'], installed)
        if expanded != record['selection']:
            raise ValueError('installed dependents changed since preparation; prepare again')
        transaction = pending(state)
        if transaction and transaction.get('prepared_origin', transaction['attempt']) != str(attempt):
            raise ValueError('another deployment is pending; resume its saved payloads')
        if transaction is None:
            protected_attempt = Path(tempfile.mkdtemp(prefix='payload-', dir=state))
            for name in record['selection']:
                protected_copy(attempt / name, protected_attempt / name)
            validate_prepared(protected_attempt, record)
            atomic(protected_attempt / 'prepared.json', json.dumps(record))
            incoming = {}
            for name, component in record['components'].items():
                for path, row in component['inventory'].items():
                    if path in incoming and (row[2] != 'd' or incoming[path][2:4] != row[2:4]):
                        raise ValueError(f'duplicate payload ownership: {path}')
                    incoming[path] = (['umbrella', 'shared', *row[2:]] if row[2] == 'd' else row)
            images = None
            if not record['protected_images'] and 'holonight-images' in record['selection']:
                combined = protected_attempt / 'deployment.tsv'
                atomic(combined, manifest_text(incoming), 0o644)
                run('python3', ROOT / 'scripts/reconcile-images-runtime.py', '--root', args.root,
                    '--old-manifest', state / 'manifest.tsv', '--new-manifest', combined)
            if record['protected_images'] and 'holonight-images' in record['selection']:
                images = {'command': 'install', 'source': str(protected_attempt / 'holonight-images' / RUNTIME.lstrip('/')),
                          'revision': record['components']['holonight-images']['revision'], 'maintenance': record['maintenance']}
                images_command(args.root, state, images, check=True)
                incoming = {path: row for path, row in incoming.items() if not runtime_path(path)}
            prior = read_manifest(state / 'manifest.tsv')
            for theme in ('HoloNight', 'HoloNight-Dark'):
                name = f'/usr/share/icons/{theme}/icon-theme.cache'
                if name in incoming and name not in prior and snapshot(args.root / name.lstrip('/')) and f'/usr/share/icons/{theme}/index.theme' in prior:
                    print(f'==> Preserving unowned legacy cache: {name}')
                    incoming.pop(name)
            transaction = new_transaction(args.root, state, record['selection'], incoming, False, protected_attempt, defer=True)
            transaction['prepared_origin'] = str(attempt)
            if images:
                transaction['images'] = images
                # Older journals keep their original order. A managed upgrade
                # must verify the consumers before selecting the new runtime.
                transaction['images_after_payload'] = all(
                    RUNTIME + '/' + name in prior for name in ('ownership.json', 'current'))
                # Managed resources are exclusively changed through generation leases.
                transaction['actions'] = [a for a in transaction['actions'] if not runtime_path(a['path'])]
                transaction['manifest'].update({p: r for p, r in transaction['previous_manifest'].items() if runtime_path(p)})
            save_transaction(state, transaction)
        else:
            check_replacement_ownership(args.root, transaction)
        execute(args.root, state, transaction)


if __name__ == '__main__':
    try:
        main()
    except subprocess.CalledProcessError:
        sys.exit('error: prepared payloads and transaction evidence retained')
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        sys.exit(f'error: {error}; prepared payloads and transaction evidence retained')
