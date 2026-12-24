# HoloNight Desktop on Arch

**Phase I — Desktop foundation is complete.** The active roadmap continues
with [Phase II — Desktop functionality](desktop-functionality.md) at M13.

HoloNight Desktop is an experimental login choice. It extends the labwc integration
with [authoritative workspace membership](workspace-membership.md) and
[keyboard layout management](keyboard-layout.md).
The default build, installation, greeter preference and other sessions stay unchanged.

## Install and remove

Run `./scripts/install.sh holonight-system-services holonight-shell holonight-wm` to install Shell and the
session together. With a compatible Shell already installed, use
`./scripts/install.sh holonight-wm`. Add `--check` for preflight. If user-local
CMake packages shadow host providers, run with `CMAKE_PREFIX_PATH=/usr`.
The installer may rebuild installed Shell consumers such as Settings.

The umbrella stages just `/usr/lib/holonight-wm/labwc` (0755) and
`/usr/share/wayland-sessions/holonight-desktop.desktop` (0644) for WM.
The usual manifest, collision checks, transaction recovery and conservative
removal apply. From another session use `./scripts/uninstall.sh holonight-wm`.
Leave the Arch labwc package installed for its helpers, translations, shared
assets and independent system compositor. Fedora installation is unsupported.

## Build and maintenance

[Upstream 0.20.3](https://github.com/labwc/labwc/releases/tag/0.20.3) peels to
`e0a3970b0c70e321814e8004ff7c6dbc7aeaf884`. The fork retains all upstream
sources and licensing. Shell owns selection and startup. The umbrella owns the
session file, Meson wrapper and pin. Keep native CMake quality checks separate.

Use host wlroots-0.20 >= 0.20.1 and < 0.21.0. The [Arch recipe](https://gitlab.archlinux.org/archlinux/packaging/packages/labwc/-/blob/main/PKGBUILD)
for 0.20.3-2 has no patches. Both builds use /usr, PIE and enabled auto features.
Our release build disables man pages and downloads, compiles only labwc and
omits Arch's CAP_SYS_NICE grant. Scheduling priority under load may differ.
Run `scripts/wm.sh build` for incremental development or `scripts/wm.sh fresh`
for a new independent directory.

After submodule initialization restore the local tracking remote once:

```sh
git -C holonight-wm remote add upstream git@github.com:labwc/labwc.git
git -C holonight-wm fetch upstream --tags
scripts/wm.sh status
scripts/wm.sh diff
```

Review tag provenance, release changes, wlroots requirements and Arch patches.
Compare the candidate commit against the verified tag and inspect the working
tree. Test the new baseline before fast-forwarding fork main. Publish approved
provider commits before updating and publishing umbrella pins. Never overwrite
divergent history.

## Session and acceptance

The greeter checks an absolute TryExec. Shell maps `desktop` to the private
executable before using the labwc configuration, keyboard, appearance, portal,
finalization and logout paths. UWSM receives the absolute path and
`HoloNight-Labwc:HoloNight:labwc`. Direct mode also requires that executable.
The original selector resolves labwc on PATH.

Build Shell, its labwc_workspace_smoke and System Services' labwc_protocol_smoke
in their respective build/dev trees. Run `scripts/wm.sh smoke` to compare both
compositors on isolated buses, then `scripts/wm.sh nested` from Wayland for
interactive checks with temporary configuration and no host audio or system bus.
Stage into a disposable root and verify ownership, collisions and removal.

At the greeter keep the original default. Log into HoloNight (labwc), then
HoloNight Desktop, then labwc again. In each session record
`readlink -f "/proc/$LABWC_PID/exe"` and check the user manager for stale
markers. Expect /usr/bin/labwc, the private path, then /usr/bin/labwc.
Compare appearance, keyboard shortcuts, Settings, workspace activation, portal
dialogs, screenshots and normal logout. Physical acceptance gates milestone two.

## Phase I milestones

- M1 is complete. The opt-in compositor and both session selectors remain available.
- [M1.1 managed appearance](managed-labwc-appearance.md) is complete. Post-reboot
  appearance and live Settings reload passed.
- [M2](workspace-membership.md) is complete. Physical checks passed on both
  standard labwc and HoloNight Desktop.
- [M3 live workspace previews](workspace-previews.md) is complete. Physical checks passed on HoloNight Desktop and after returning to stock labwc.
- [M4 workspace window moves](workspace-window-moves.md) is complete. Physical
  checks passed on stock labwc, on HoloNight Desktop and after returning to stock labwc.
- [M5 spatial workspace previews](workspace-spatial-layout.md) is complete.
  Physical testing passed with no reported issues.
- [M6 and M7 interactive workspace overview](interactive-workspace-overview.md)
  are complete. All physical checks passed with two monitors.
- [M8 monitor arrangement](monitor-arrangement.md) is complete. Two-monitor
  testing passed on HoloNight Desktop and after returning to stock labwc.
- [M9 display modes and fractional scaling](display-modes.md) is complete.
  The laptop and external monitor passed physical acceptance.
- [M10 display enablement and external-only mode](display-enablement.md) is complete.
  The laptop panel and external monitor passed physical acceptance.
- [M11 persistent per-monitor wallpapers](monitor-wallpapers.md) is complete.
  Physical acceptance passed in Hyprland, Sway, stock labwc and HoloNight Desktop.
- [M12 keyboard layouts](keyboard-layout.md) is complete. Physical acceptance
  passed on HoloNight Desktop, including the top-bar popup retest.
