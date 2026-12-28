# HoloNight

Before changing UI or theme contracts, read the [theme usage rules](docs/design/theme-usage.md).

HoloNight is an umbrella repository for coordinating and verifying changes across the independently maintained
HoloNight projects. It contains cross-repository initiative contracts and pins published component revisions; product
implementation stays in the component repositories.

## Repository map

| Repository | Ownership | Umbrella state |
|---|---|---|
| `holonight-qt` | Shared Qt/QML design system and reusable primitives | Pinned submodule |
| `holonight-shell` | Desktop shell and system surfaces | Pinned submodule |
| [`holonight-wm`](docs/sdd/holonight-desktop.md) | HoloNight Desktop experimental labwc fork | Opt-in Arch submodule |
| `holonight-icons` | Shared icon assets | Pinned submodule |
| `holonight-wallpapers` | Desktop wallpaper collection | Pinned submodule |
| [`holonight-grub`](holonight-grub/README.md) | Standalone GRUB theme archive | Opt-in pinned submodule |
| `holonight-config` | Toolkit-neutral shared configuration contracts | Pinned submodule |
| `holonight-appearance-adapters` | Toolkit-neutral and GTK desktop appearance adapters | Pinned submodule |
| `holonight-ai` | AI desktop application | Pinned submodule |
| `holonight-greeter` | Pre-session login UI, greetd IPC, authentication flow, and session selection | Pinned submodule |
| `holonight-pkg-manager` | Package manager | Pinned submodule |
| `holonight-settings` | Settings application | Pinned submodule |
| `holonight-images` | Shared image inspection, raster decoding and metadata | Pinned submodule |
| `holonight-viewer` | Static image viewer | Pinned submodule |
| `holonight-files` | Keyboard-driven file manager | Pinned submodule |
| [`holonight-screenshot`](holonight-screenshot/README.md) | Wayland screenshot launcher, CLI, and annotation editor | Pinned submodule |
| `xdg-desktop-portal-holonight` | Standalone Wayland FileChooser portal | Pinned submodule |
| `holonight-system-services` | Shared Qt/C++ system-control integration | Pinned submodule |
| `holonightd` | HoloNight service | Pinned submodule |

## Working with the umbrella

Clone published components with:

```sh
git clone --recurse-submodules <umbrella-url>
```

For a component change, work in that repository. Cross-project changes use one umbrella
note defining shared contracts, dependency order and integration checks. Follow
[CONTRIBUTING.md](CONTRIBUTING.md); historical SDDs remain reference material.

The proposed [desktop session override convention](docs/conventions/desktop-session-overrides.md)
defines application-local configuration layering. Its
[Viewer header preferences draft](holonight-viewer/docs/sdd/session-header-preferences/README.md)
is a proposed application; neither proposal is implemented by these documents.

Use `task build` and `task test` in a component for native CMake/CTest iteration,
`task format` for the pinned formatter, and `task check` before committing.
`task check:integration` adds Release staging and runtime checks. Each repository stores
the same immutable development image reference and uses the same launcher in GitHub.
See [the shared image](packaging/ci/README.md) and component `DEVELOPMENT.md` files.

For joint development, `task build` at the umbrella builds the current siblings into
`build/integration/prefix`; `task test` also runs their tests. `task check:integration`
uses exact umbrella gitlinks in a fresh container. During an uncommitted cross-project
change, explicitly use `task check:integration -- --siblings .` to test current checkouts.
Publish providers before consumers that pin them, then update umbrella pins once per milestone.

## Installing from source

The umbrella builds selected production components in dependency order and installs the completed result under
`/usr`:

```sh
task install -- --check
task install
task install -- holonight-viewer
task install -- holonight-images
task install -- holonight-screenshot xdg-desktop-portal-holonight
task install -- --resume
task uninstall -- holonight-viewer
```

On Arch, install shared QMarkdown 1.x before running the installer. The pinned recipe is in
[packaging/qmarkdown](packaging/qmarkdown/README.md). The installer checks its library, CMake exports and QML
metadata during component configuration; QMarkdown files remain owned by the package
manager and survive umbrella uninstall. Native builds consume installed dependencies,
using `CMAKE_PREFIX_PATH` for additional prefixes. Container acceptance automatically
obtains pinned provider sources; configure and build never download packages.

On Arch, explicit component names use current local checkouts, including dirty sources.
Fedora checks umbrella pins for both default and explicit selections. Selecting a
provider also prepares its installed dependents; it does not add absent applications.
Multiple names are accepted. Scoped provider removal requires selecting its installed
dependents too. Checks and refresh hooks follow the selection.

The umbrella builds the HoloNight portal with FileChooser, Settings, Screenshot
(including PickColor), and Access. A portal-only install uses the installed
screenshot capture package. Select both components as shown above to stage the
capture package before building the portal when the other providers are installed.
Installing the interfaces makes them available to the broker. The session's portal
preferences decide which backend handles each interface. See
[Screenshot and Access routing](docs/initiatives/hyprland-screenshot-portal.md).

Run `task install` for a normal upgrade, or use the same component selection as
before for a scoped upgrade. Deployment approval covers replacing untracked regular
files or symlinks at exact staged destinations. It also covers replacing locally
modified executables in `/usr/bin/` and `/usr/libexec/` when the selected component
already owns the path and the staged payload still ships it as an executable.
The installer checks the target's package file inventory before proceeding and stops
if it cannot read the inventory or a package claims a candidate. Atomic replacement
discards the previous entry without a backup. An identical untracked entry keeps
its inode and enters the ownership manifest. Untracked `holonight.portal` and
`holonight-access.portal` files under `/usr/share/xdg-desktop-portal/portals/` block
installation and must be moved aside manually. The managed Images runtime has its
own upgrade rules.

Native CMake/Ninja caches persist between installs. Each completed preparation saves
independent payloads and inventories before approval. `--resume` deploys those saved
payloads without building, after verifying their contents and host package identity.
To add Screenshot and Access to a portal prepared under the earlier defaults,
run a fresh install without `--resume`.
If host packages changed, prepare again without `--resume`. Interrupted deployment
retains a durable transaction. Use `task install -- --resume` to continue an
interrupted deployment. The retry rechecks package ownership for executable
replacements and accepts only the recorded previous or intended file states.
Uninstall preserves modified files and keeps their original ownership evidence
for future attempts. Use `task uninstall -- --resume`
with the original selection and root to retry interrupted removal.

For shell resource captures and the optional Release build with DWARF, see
[Shell profiling](docs/shell-profiling.md).

See [source installation design](docs/source-install-design.md) for locking,
preparation, ownership and recovery contracts.

On Arch Linux and Arch-derived distributions, preflight checks the pinned submodules,
compiler, build tools, system packages and Greeter account. On Fedora 45 x86_64,
the installer uses Fedora packages and native Qt. See [installing and upgrading on
Fedora](docs/fedora-source-install.md) for the prerequisite prompt, supported
sessions, greetd activation and migration checks.

Builds run without privilege. Every component is staged before deployment
approval. Service enablement and login manager activation remain explicit administrator actions.
See [known installation issues](docs/known-issues.md) for host configuration and recovery.

The default install on Arch and Fedora includes the HoloNight wallpaper collection.
To install or remove just the collection, use `task install -- holonight-wallpapers`
or `task uninstall -- holonight-wallpapers`. The installer preserves the PNGs'
relative paths under `/usr/share/backgrounds/holonight/`. Administrators can
add images under `/usr/local/share/backgrounds/holonight/`. The **HoloNight**
entry in **Change Wallpaper** scans both trees recursively and displays their
images together. See the [Settings wallpaper picker documentation](holonight-settings/README.md#wallpaper-picker).

Icons require Python 3.10+ and the Arch package `hicolor-icon-theme` for the base fallback.
Papirus and Breeze are optional fallback themes; they can be installed globally or in user icon paths
such as `~/.local/share/icons/`. If neither is available, icon lookup still falls back to hicolor.
Installation generates and validates both variants,
preserves their relative aliases, and installs them into `/usr/share/icons/HoloNight` and
`/usr/share/icons/HoloNight-Dark`. The single immutable template/recoloring bundle goes into
`/usr/share/holonight-icons`. Available GTK cache tooling refreshes both themes in staging and
refreshes owned caches after deployment, recording their final hashes. Alternate-root installation
refreshes only that root's themes, never host caches.

**Naming migration:** `HoloNight` now means light. Select `HoloNight-Dark` explicitly for dark icons.

Installed menu entries include **HoloNight AI** (`holonight-chat`), **HoloNight Packages**
(`holonight-packages`), and **HoloNight Screenshot** (`holonight-screenshot`), with application SVGs in
the hicolor fallback theme.

The installer also stages the HoloNight Hyprlock fallback: `/etc/xdg/hypr/hyprlock.conf`,
`/usr/libexec/holonight-hyprlock/status`, and assets in `/usr/share/holonight-hyprlock`.
Runtime requires hyprlock 0.9.6 or newer, PAM, Inter, Rajdhani, and JetBrainsMono Nerd Font;
WirePlumber's `wpctl` is optional for the volume indicator. Install these requirements separately.
An existing `~/.config/hypr/hyprlock.conf` takes precedence. Installation does not change user
configuration, install system packages, or enable services. An untracked system Hyprlock
configuration at the staged destination follows the replacement policy above.

After deployment and desktop database refresh, a real installation by a non-root user
extends an existing Viewer selection to newly supported image formats. JPEG, PNG, GIF
and WebP must all explicitly select Viewer in user MIME preferences. Supported formats
come from the installed desktop entry; explicit per-format defaults and removed Viewer
associations are preserved, including desktop-specific and legacy user preferences.
Fresh installations, mixed viewer choices, check-only runs and alternate roots leave
preferences unchanged. Direct root installation reports that it skips this extension.
User preferences remain outside payload ownership and survive uninstall.

The installer otherwise preserves existing settings. A user-local theme
can shadow the system theme; the icons repository's `task install:local` manages user-local copies
separately. The installed recoloring command targets an existing user-local theme only, even when
run from the system bundle. See the [icons documentation](holonight-icons/README.md).

Upgrades remove obsolete icons-owned files and aliases only when they match the previous manifest.
Modified files and nonempty directories containing unowned content are preserved and reported;
retained managed paths keep their original ownership hashes for later uninstall. Untracked legacy
theme files outside the staged destinations are preserved.

Images upgrades reconcile `/usr/libexec/holonight-images/runtime` as a complete bundle.
Obsolete regular files are removed only when the previous manifest assigns them to
`holonight-images` and their type, mode and hash are unchanged. Recorded obsolete
directories are removed only when empty after cleanup. Unowned leftovers (including
files forgotten by older manifests), modified obsolete files, symlinks and incompatible
path types block deployment. Move each reported conflict
outside the runtime or resolve it manually before retrying; an untracked `libcrypto.so.3`
must be manually quarantined, since its filename cannot establish ownership.
The native helper verifies the deployed bundle before ownership records are replaced.
A failure retains transaction evidence for explicit `--resume`; it does not roll back
payloads already copied.

Older umbrella installations generated an untracked `icon-theme.cache`. Upgrades preserve and report
that unowned cache instead of overwriting it; theme changes invalidate its timestamp. Remove the
reported legacy cache manually before a subsequent install to enable managed cache refresh.

For unattended image/VM installation or integration testing, use `--yes` and an absolute alternate root:

```sh
task install -- --yes --root /tmp/holonight-root
task uninstall -- --yes --root /tmp/holonight-root
```

Installed paths, content hashes, and pinned source revisions are recorded in
`/var/lib/holonight/source-install/`. Uninstall removes only files that still match that record, preserves modified
files and non-empty directories, and never removes user data, administrator configuration, logs, databases,
credentials, or service state.

### GRUB theme archive

On Arch and Fedora, run `task install -- holonight-grub --check` to check
prerequisites, then `task install -- holonight-grub` to build and install
`/usr/share/holonight-grub/holonight-grub.tar.gz`. The archive contains bundled
assets and the standalone installer. It is excluded from default desktop builds
and installs. Install any missing prerequisites through your distribution's
package manager.

On the [supported standalone layouts](holonight-grub/README.md#package-and-install)
(Arch or Debian/Ubuntu with standard `/boot/grub`), extract the archive into
a fresh directory and activate the theme explicitly.

```sh
mkdir holonight-grub-theme
cd holonight-grub-theme
tar -xzf /usr/share/holonight-grub/holonight-grub.tar.gz
sudo ./install.sh
```

Run `sudo ./install.sh --uninstall` from the extracted directory to deactivate
and remove the theme. Run `task uninstall -- holonight-grub` from the umbrella
checkout to remove the packaged archive. Full umbrella uninstall also removes
the recorded archive. Both umbrella uninstall paths preserve local archive
modifications and leave any separately activated boot theme in place.
Fedora support covers building and installing the archive.

## Icon development and verification

Run from the umbrella root:

```sh
task icons:build       # both generated themes and the shared template bundle
task icons:validate    # source, aliases, migration inventory and generated themes
task icons:test        # Python validation, packaging and installation regressions
task icons:verify      # full verification, staged rendering, previews and licensing
task icons:preview    # family contact sheets in holonight-icons/build/previews
task test:installer   # disposable-root packaging, upgrades, ownership and removal
```

Rendering tasks explicitly use the sibling umbrella-pinned `holonight-qt` renderer, overriding an
external `HOLONIGHT_QT_SOURCE`. They need CMake, C++17 and Qt Core/Gui/Svg development packages;
full verification also requires REUSE. Builds and tests require no live installation or UI automation.

Managed HoloNight login entries require UWSM and the selected compositor. See the
[session coordination note](docs/initiatives/managed-wayland-sessions.md) for portal
package recommendations, migration and isolated login acceptance.

## Desktop shortcuts

Open **Settings → Shortcuts**, enable management and choose **Edit** beside
an action. Record one combination at a time. Add more alternatives or
choose keys manually if the compositor intercepts a combination. Escape
cancels recording. Use **Save** to apply your edits or **Discard** to
reload the saved profile.

Enabling management replaces personal keybindings in the private Desktop
and stock labwc configuration with native defaults and your assignments.
The original rc.xml and its unrelated preferences stay intact. Hyprland
and Sway keep their selected native files. Approving a replacement applies
to that combination across managed sessions. A newly detected conflict
can leave an assignment inactive. Layout switching stays protected.

**Applications → Open Terminal** uses **Super+Enter** on managed Desktop,
labwc and bundled Hyprland. Choose a terminal in **Default Apps** and the
next press uses it. If the selected app is unavailable, HoloNight tries
the executable named by `$TERMINAL`, then `lab-sensible-terminal`.
Sway has no default key for this action.

With personal Hyprland Lua, add `{ description = "HoloNight default: app.terminal" }`
as the third argument of the ordinary `hl.bind` for `SUPER + Return` to opt
that binding into management. Other personal shortcuts still require approval
to replace. Turning management off restores the original command.

Use **Add application** for an installed desktop entry or **Add command**
for a program with quoted arguments. For a pipeline enter an explicit
shell command such as `sh -c 'printf hello | wc -c'`. Commands run only
on activation. Missing apps keep their assignments.

**Disable shortcuts** suppresses a built-in action's recognized defaults.
**Restore defaults** clears its override. **Reset profile** also clears
added actions and replacement approvals. To return to the original native
bindings while keeping your assignments, turn off management and save.
The shared file is `$XDG_CONFIG_HOME/holonight/shortcuts.toml` (normally
`~/.config/holonight/shortcuts.toml`). If another editor changes it,
review the conflict before keeping or discarding your draft. A failed
application attempts conditional rollback. If rollback is refused, review
the latest file before retrying. Start a new managed session when Settings
reports that a restart is needed. See [session limits](docs/sdd/desktop-limitations.md#keyboard-shortcuts--m13).

## Navigation style

Choose **Settings → Keyboard → Navigation style** to use Standard (the default) or
Vim navigation in Files, the standalone file chooser, and the Bluetooth popup. The preference
applies live, independently of Shell; text editing remains conventional. Standard
keeps arrow, Home/End, Page Up/Down and Tab navigation. Vim adds h/j/k/l, gg/G,
counts, Ctrl+U/D half pages and Ctrl+H/J/K/L panel focus where supported. In file
lists h/l go to parent/open; in grids they move horizontally. `.` toggles hidden
files; Alt+D edits the location. Text fields and modal dialogs isolate navigation.

The shared preference is in `$XDG_CONFIG_HOME/holonight/config.toml`, or
`~/.config/holonight/config.toml` when XDG_CONFIG_HOME is unset:

```toml
[input]
navigation = "vim-navigation"
```

Use `navigation = "standard"` or remove the key to restore Standard. Missing files
are never created by readers. Valid replacement/deletion applies live; invalid
updates retain the last valid setting and expose reader diagnostics. Settings Save,
Discard, reset and conflict resolution apply to this preference. Edits preserve
Shell sections, comments and unknown keys; appearance stays in its own document.

For manual migration from the unreleased `input.toml` contract, copy its `profile`
value into `[input].navigation` in `config.toml`. The old `version` and `profile`
keys are no longer read. Old files are never deleted automatically. There are no
application-specific navigation overrides.
