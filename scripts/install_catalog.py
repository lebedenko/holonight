# SPDX-License-Identifier: GPL-3.0-or-later
"""Source installer components, in provider order; CMake enforces package versions."""
from dataclasses import dataclass
import shutil


@dataclass(frozen=True)
class Component:
    dependencies: tuple = ()
    options: tuple = ()
    packages: tuple = ()
    hooks: tuple = ()


WM = 'holonight-wm'
GRUB = 'holonight-grub'
ASSET_ONLY_SUBMODULES = ('holonight-wallpapers', GRUB)

CATALOG = {
    'holonight-config': Component(packages=('tomlplusplus', 'libxkbcommon')),
    'holonight-system-services': Component(packages=('libxkbcommon', 'libpulse', 'udisks2', 'systemd')),
    'holonight-search': Component(packages=('sqlite',)),
    'holonight-qt': Component(('holonight-config', 'holonight-system-services', 'holonight-search'),
                             ('BUILD_DEMO=OFF', 'BUILD_CONTROLS_GALLERY=OFF', 'BUILD_QT5_PROBES=OFF'),
                             ('layer-shell-qt', 'kconfig'), ('libraries',)),
    'holonight-appearance-adapters': Component(('holonight-qt', 'holonight-config', 'holonight-system-services'), ('BUILD_GTK_PROBES=OFF',),
                                              ('json-glib',)),
    'holonight-wallpapers': Component(),
    GRUB: Component(),
    'holonight-icons': Component(hooks=('icons',)),
    'holonight-images': Component(options=('HOLONIGHT_IMAGES_ISOLATED=ON',),
                                  packages=('bubblewrap', 'giflib', 'libexif', 'libwebp', 'qt6-imageformats', 'kimageformats')),
    'holonight-thumbnails': Component(('holonight-images',), ('HOLONIGHT_THUMBNAILS_ISOLATED=ON',)),
    'holonight-file-browser': Component(('holonight-search', 'holonight-system-services', 'holonight-images',
                                        'holonight-thumbnails'), packages=('qmarkdown', 'md4c')),
    'holonight-shell': Component(('holonight-qt', 'holonight-system-services', 'holonight-config', 'holonight-search'), packages=('libsecret', 'polkit', 'polkit-qt6', 'uwsm', 'tomlplusplus'), hooks=('services',)),
    WM: Component(('holonight-shell',), packages=('labwc', 'wlroots0.20', 'meson', 'libcap',
                                                   'libsfdo', 'xorg-xwayland')),
    'holonightd': Component(packages=('sqlite', 'ripgrep'), hooks=('services',)),
    'holonight-settings': Component(('holonight-config', 'holonight-shell', 'holonight-system-services',
                                    'holonight-qt', 'holonight-search', 'holonight-file-browser'),
                                    packages=('libxkbcommon', 'libpulse', 'alsa-lib', 'libpipewire'), hooks=('desktop',)),
    'holonight-viewer': Component(('holonight-qt', 'holonight-images', 'holonight-thumbnails',
                                  'holonight-file-browser'), hooks=('desktop', 'viewer')),
    'holonight-files': Component(('holonight-file-browser', 'holonight-qt', 'holonight-images',
                                 'holonight-thumbnails', 'holonight-search', 'holonight-system-services'),
                                hooks=('desktop',)),
    'holonight-screenshot': Component(packages=('grim', 'layer-shell-qt', 'tomlplusplus', 'wl-clipboard', 'wlr-randr'),
                                     hooks=('desktop',)),
    'xdg-desktop-portal-holonight': Component(('holonight-qt', 'holonight-search', 'holonight-file-browser',
                                             'holonight-screenshot'),
                                            ('HOLONIGHT_PORTAL_SCREENSHOT=ON', 'HOLONIGHT_PORTAL_ACCESS=ON'),
                                            hooks=('services',)),
    'holonight-ai': Component(('holonight-qt',), packages=('libsecret', 'syntax-highlighting', 'qmarkdown'), hooks=('desktop',)),
    'holonight-pkg-manager': Component(('holonight-qt',), packages=('appstream-qt', 'archlinux-appstream-data', 'polkit-qt6', 'pacman'),
                                      hooks=('desktop', 'services')),
    'holonight-greeter': Component(('holonight-qt',), packages=('greetd', 'cage'), hooks=('greeter',)),
    'holonight-hyprlock': Component(packages=('hyprlock',)),
}
DESKTOP_COMPONENTS = tuple(name for name in CATALOG if name not in (GRUB, WM))
BASE_PACKAGES = ('base-devel', 'cmake', 'ninja', 'git', 'pkgconf', 'python', 'qt6-base',
                 'qt6-declarative', 'qt6-svg', 'wayland', 'wayland-protocols', 'nlohmann-json')


def stage_wallpapers(source, destination):
    collection = source / 'wallpapers'
    for image in sorted(collection.rglob('*.png')):
        if image.is_symlink() or not image.is_file():
            continue
        target = destination / image.relative_to(collection)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(image, target)
        target.chmod(0o644)


def select(names, installed, removing=False):
    unknown = set(names) - CATALOG.keys()
    if unknown:
        raise ValueError(f'unknown components: {", ".join(sorted(unknown))}')
    chosen = set(names) if names else (set(installed) & CATALOG.keys() if removing else set(DESKTOP_COMPONENTS))
    while True:
        dependents = {name for name in installed if name in CATALOG
                      and set(CATALOG[name].dependencies) & chosen} - chosen
        if not removing and WM not in names:
            # Runtime-only consumer. Shell upgrades do not rebuild the opt-in fork.
            dependents.discard(WM)
        if not dependents:
            break
        if removing:
            raise ValueError(f'installed dependents must also be removed: {", ".join(sorted(dependents))}')
        chosen |= dependents
    return [name for name in CATALOG if name in chosen]


if __name__ == '__main__':
    print(' '.join(DESKTOP_COMPONENTS))
