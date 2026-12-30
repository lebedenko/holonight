# SPDX-License-Identifier: GPL-3.0-or-later
"""Fedora package prerequisites and native paths for source installation."""
from dataclasses import dataclass
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from install_catalog import CATALOG

BASE = {
    'gcc-c++', 'cmake', 'ninja-build', 'git', 'pkgconf-pkg-config', 'python3',
    'qt6-qtbase-devel', 'qt6-qtbase-private-devel', 'qt6-qtdeclarative-devel',
    'qt6-qtsvg-devel', 'qt6-qtwayland-devel', 'wayland-devel',
    'wayland-protocols-devel', 'json-devel',
}
PACKAGES = {
    'libxkbcommon': ('libxkbcommon-devel',),
    'tomlplusplus': ('tomlplusplus-devel',),
    'alsa-lib': ('alsa-lib-devel',),
    'libpipewire': ('pipewire-devel',),
    'libpulse': ('pulseaudio-libs-devel',),
    'layer-shell-qt': ('layer-shell-qt-devel',),
    'kconfig': ('kf6-kconfig-devel',),
    'systemd': ('systemd-devel',),
    'greetd': ('greetd', 'greetd-selinux', 'dbus-daemon'),
    'json-glib': ('json-glib-devel', 'glib2-devel'),
    'giflib': ('giflib-devel',),
    'libexif': ('libexif-devel',),
    'libwebp': ('libwebp-devel',),
    'qt6-imageformats': ('qt6-qtimageformats',),
    'kimageformats': ('kf6-kimageformats',),
    'sqlite': ('sqlite-devel',),
    'md4c': ('md4c-devel',),
    'libsecret': ('libsecret-devel',),
    'polkit': ('polkit-devel',),
    'polkit-qt6': ('polkit-qt6-1-devel',),
    'syntax-highlighting': ('kf6-syntax-highlighting-devel',),
    'qmarkdown': (),
}
COMPOSITORS = ('sway', 'Hyprland', 'labwc')
UWSM_BUILD_PACKAGES = {'rpm-build', 'meson', 'scdoc', 'python3-devel', 'python3-dbus', 'python3-pyxdg'}


def rpm_output(run, *args, executable='rpm'):
    result = run(executable, *args, capture_output=True, text=True,
                 errors='surrogateescape', env={**os.environ, 'LC_ALL': 'C'})
    if result.stderr.strip():
        raise ValueError(result.stderr.strip())
    return result.stdout


def compositor():
    return next((name for name in COMPOSITORS if shutil.which(name)), None)


def installed(run):
    return set(rpm_output(run, '-qa', '--qf', '%{NAME}\\n').splitlines())


def qmarkdown_pin(repo):
    recipe = (repo / 'packaging/qmarkdown/PKGBUILD').read_text()
    version = re.search(r'^pkgver=([0-9.]+)$', recipe, re.M)[1]
    commit = re.search(r'^_commit=([0-9a-f]{40})$', recipe, re.M)[1]
    return version, commit


def prerequisites(run, repo, work, selection, check, yes):
    present = installed(run)
    required = set(BASE)
    for name in selection:
        component = CATALOG[name]
        for package in component.packages:
            required.update(PACKAGES.get(package, (package,)))
        if 'desktop' in component.hooks:
            required.add('desktop-file-utils')
    if 'holonight-shell' in selection:
        required.update(('xdg-desktop-portal', 'xdg-desktop-portal-gtk', 'qt6-qtwayland',
                         'pipewire-pulseaudio', 'wireplumber', 'hicolor-icon-theme',
                         'libxkbcommon-devel'))
        session = compositor()
        if not session:
            required.add('sway')
        if not session or shutil.which('sway') or shutil.which('labwc'):
            required.add('xdg-desktop-portal-wlr')
    if 'holonight-hyprlock' in selection and shutil.which('hyprlock'):
        required.discard('hyprlock')
    if 'holonightd' in selection:
        required.add('systemd-devel')
    local = {}
    needs_markdown = any('qmarkdown' in CATALOG[name].packages for name in selection)
    if needs_markdown:
        version, commit = qmarkdown_pin(repo)
        expected = f'holonight-qmarkdown-{version}-1.{commit[:12]}'
        versions = rpm_output(run, '-qa', '--qf', '%{NAME}-%{VERSION}-%{RELEASE}\\n').splitlines()
        if expected not in versions:
            local['qmarkdown'] = (version, commit)
            required.update(('kf6-syntax-highlighting-devel', 'rpm-build'))
    needs_uwsm = 'uwsm' in required - present
    if needs_uwsm:
        # Probe repository availability only after approval. --check never refreshes metadata.
        required.remove('uwsm')
    missing = sorted(required - present)
    pending = missing + [f'{name} {pin[0]} (local RPM)' for name, pin in local.items()]
    if needs_uwsm:
        fallback_packages = ', '.join(sorted(UWSM_BUILD_PACKAGES - present - required))
        description = f', also requires {fallback_packages}' if fallback_packages else ''
        pending.append(f'uwsm (repository or pinned local RPM{description})')
    if not pending:
        return
    print('==> Missing Fedora prerequisites: ' + ', '.join(pending), flush=True)
    if check:
        raise ValueError('Fedora prerequisites are missing')
    if not yes and input('Install Fedora prerequisites? [y/N] ').strip().lower() not in ('y', 'yes'):
        raise ValueError('Fedora prerequisite installation cancelled')
    dnf = ('dnf',) if os.geteuid() == 0 else ('sudo', 'dnf')
    if needs_uwsm:
        available = run('dnf', 'repoquery', '--available', '--queryformat=%{name}', 'uwsm',
                        stdout=subprocess.PIPE, text=True).stdout.splitlines()
        if 'uwsm' in available:
            missing.append('uwsm')
        else:
            local['uwsm'] = ('0.26.1', '9c3f28beabda78f15330fa4d5c75a9ab190aaf2b')
            missing = sorted(set(missing) | (UWSM_BUILD_PACKAGES - present))
    if missing:
        run(*dnf, 'install', '-y', *missing)
    for name, (version, commit) in local.items():
        package = build_rpm(run, repo, work, name, version, commit)
        run(*dnf, 'install', '-y', package)


def build_rpm(run, repo, work, name, version, commit):
    top = Path(tempfile.mkdtemp(prefix=f'{name}-rpm-', dir=work))
    sources = top / 'SOURCES'
    sources.mkdir()
    url = {'qmarkdown': 'https://github.com/lebedenko/qmarkdown.git',
           'uwsm': 'https://github.com/Vladimir-csp/uwsm.git'}[name]
    checkout = top / 'source'
    run('git', 'init', checkout)
    run('git', '-C', checkout, 'fetch', '--depth=1', url, commit)
    fetched = run('git', '-C', checkout, 'rev-parse', 'FETCH_HEAD',
                  stdout=subprocess.PIPE, text=True).stdout.strip()
    if fetched != commit:
        raise ValueError(f'{name} source differs from pin {commit}')
    archive = sources / f'{name}.tar.gz'
    run('git', '-C', checkout, 'archive', '--format=tar.gz', f'--prefix={name}/',
        '-o', archive, 'FETCH_HEAD')
    qt_macros = []
    if name == 'qmarkdown':
        qt = native_qt(lambda *args: run(*args, stdout=subprocess.PIPE, text=True).stdout.strip())
        qt_macros = ['--define', f'qt_cmake {qt.cmake}', '--define', f'qt_qml {qt.qml}']
    run('rpmbuild', '-bb', '--define', f'_topdir {top}', '--define', f'upstream_version {version}',
        '--define', f'upstream_commit {commit[:12]}',
        *qt_macros, repo / 'packaging/fedora' / f'{name}.spec')
    packages = [path for path in (top / 'RPMS').glob('*/*.rpm')
                if not any(suffix in path.name for suffix in ('-debuginfo-', '-debugsource-'))]
    if len(packages) != 1:
        raise ValueError(f'expected one binary RPM from {name}, found {len(packages)}')
    return packages[0]


@dataclass(frozen=True)
class Qt:
    cmake: Path
    qml: Path
    plugins: Path
    version: str


def native_qt(output):
    libdir = Path(output('rpm', '--eval', '%{_libdir}'))
    qmake = libdir / 'qt6/bin/qmake'
    if not qmake.is_file():
        qmake = Path('/usr/bin/qmake6')
    query = dict(line.split(':', 1) for line in output(qmake, '-query').splitlines() if ':' in line)
    try:
        qt = Qt(Path(query['QT_INSTALL_LIBS']) / 'cmake/Qt6', Path(query['QT_INSTALL_QML']),
                Path(query['QT_INSTALL_PLUGINS']), query['QT_VERSION'])
    except KeyError as error:
        raise ValueError(f'Qt metadata is missing {error.args[0]}') from error
    if not (qt.cmake / 'Qt6Config.cmake').is_file() or not all(
            path.is_absolute() and path.is_dir() for path in (qt.qml, qt.plugins)):
        raise ValueError(f'incomplete Fedora Qt installation from {qmake}')
    if tuple(map(int, qt.version.split('.')[:2])) < (6, 11):
        raise ValueError(f'HoloNight requires Qt 6.11 or newer, found {qt.version}')
    return qt


def qml_root(payload):
    roots = []
    for descriptor in payload.glob('usr/lib*/qt6/qml/Holonight/Core/qmldir'):
        lines = descriptor.read_text().splitlines()
        plugins = [line.split()[-1] for line in lines
                   if line.startswith(('plugin ', 'optional plugin '))]
        if ('module Holonight.Core' in lines and plugins and
                all((descriptor.parent / f'lib{plugin}.so').is_file() for plugin in plugins)):
            roots.append(descriptor.parents[2].relative_to(payload))
    if len(roots) != 1:
        raise ValueError(f'expected one staged Holonight.Core module and plugin under {payload}')
    return roots[0]


def normalize_payload(payload, qt, qml, libdir):
    # Keep upstream component installs portable. Move only the integration
    # directories; shared libraries and QML plugins keep their native libdir.
    for source, destination in (
        ('usr/share/systemd', 'usr/lib/systemd'),
        (f'usr/{libdir}/systemd', 'usr/lib/systemd'),
        (f'usr/{libdir}/tmpfiles.d', 'usr/lib/tmpfiles.d'),
    ):
        tree = payload / source
        if source == destination or not tree.exists():
            continue
        for entry in sorted(tree.rglob('*')):
            if entry.is_dir() and not entry.is_symlink():
                continue
            target = payload / destination / entry.relative_to(tree)
            if target.exists() or target.is_symlink():
                raise ValueError(f'duplicate Fedora integration file: {target}')
            target.parent.mkdir(parents=True, exist_ok=True)
            entry.rename(target)
        shutil.rmtree(tree)
    imports = ':'.join(dict.fromkeys((f'/{qml}', str(qt.qml))))
    plugins = ':'.join(dict.fromkeys((f'/usr/{libdir}/qt6/plugins', str(qt.plugins))))
    for unit in ('holonight-shell.service', 'holonight-polkit-agent@.service'):
        path = payload / 'usr/lib/systemd/user' / unit
        if path.is_file():
            content, count = re.subn(
                r'^Environment="QML_IMPORT_PATH=[^"]*" "QT_PLUGIN_PATH=[^"]*"$',
                f'Environment="QML_IMPORT_PATH={imports}" "QT_PLUGIN_PATH={plugins}"',
                path.read_text(), flags=re.M)
            if count != 1:
                raise ValueError(f'cannot locate the Qt environment in {path}')
            path.write_text(content)


def configure_greeter(payload):
    # Fedora's greetd RPM creates the greetd account. Cage can display the
    # greeter independently of the compositor selected for the login session.
    config = payload / 'etc/holonight/greeter.toml'
    session = (compositor() or 'sway').lower()
    config.write_text(config.read_text().replace('backend = "hyprland"', 'backend = "cage"')
                      .replace('holonight-hyprland.desktop', f'holonight-{session}.desktop'))
    example = payload / 'usr/share/doc/holonight-greeter/greetd-config.toml'
    example.write_text(example.read_text().replace('user = "greeter"', 'user = "greetd"'))
    tmpfiles = payload / 'usr/lib/tmpfiles.d/holonight-greeter.conf'
    tmpfiles.write_text(tmpfiles.read_text().replace('0700 greeter greeter', '0700 greetd greetd'))


def report_shadows(record):
    home = Path.home()
    config = Path(os.environ.get('XDG_CONFIG_HOME') or home / '.config')
    data = Path(os.environ.get('XDG_DATA_HOME') or home / '.local/share')
    matches = set()
    for component in record['components'].values():
        for name, row in component['inventory'].items():
            if row[2] == 'd':
                continue
            path = Path(name)
            if path.parent in (Path('/usr/bin'), Path('/usr/libexec')):
                candidates = [home / '.local/bin' / path.name]
            elif path.is_relative_to('/usr/lib/systemd/user'):
                relative = path.relative_to('/usr/lib/systemd/user')
                candidates = []
                for directory in (config / 'systemd/user', data / 'systemd/user'):
                    candidates.append(directory / relative)
                    if len(relative.parts) != 1:
                        continue
                    candidates.extend((directory / (path.name + '.d')).glob('*.conf'))
                    if '@.' in path.name:
                        pattern = path.name.replace('@.', '@*.')
                        candidates.extend(directory.glob(pattern))
                        candidates.extend(directory.glob(pattern + '.d/*.conf'))
            elif path.is_relative_to('/usr/share/applications') or path.is_relative_to('/usr/share/wayland-sessions'):
                candidates = [data / path.relative_to('/usr/share')]
            else:
                continue
            matches.update(candidate for candidate in candidates if candidate.exists() or candidate.is_symlink())
    for path in sorted(matches):
        print(f'==> User-local launcher or unit override may shadow this install: {path}')
