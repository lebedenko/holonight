# M1.1 managed labwc appearance

**Status** — Complete.

Install [Appearance Adapters](../../holonight-appearance-adapters/docs/labwc-theme.md)
before [Shell](../../holonight-shell/docs/sdd/managed-wayland-sessions.md).
Both Desktop and labwc retain their existing executable and login selection.
Only the selected XML contributes compositor behavior. Native merge mode would
also combine bindings and startup files, so Shell passes the original directory
and a separate private XML file. Native environment, menu, autostart, shutdown
and override paths remain unchanged. Cursor selection stays at login.

The adapter advertises `labwc-managed-appearance` in JSON v1. Shell passes
`HOLONIGHT_LABWC_CONFIG_DIR` and `HOLONIGHT_LABWC_EFFECTIVE_CONFIG` through
UWSM. The adapter supplies missing decoration and icon names independently.
A global font precedes personal declarations so labwc applies its own field
precedence, including OnScreenDisplay. Version 0.20.3 passes size to Pango
in points. Standalone synchronization keeps its existing policy.

Shell watches the selected entrypoint and canonical file, including parent
directory events, and reconciles at startup. Only effective changes or native
menu and override edits request validated UWSM reload. Invalid input leaves
the last valid projection intact. Titlebar edits still target the personal
source. No ownership migration, compositor patch or global path change is needed.

## Local acceptance

Use a disposable root and host packages. Run the adapter CLI and Shell managed
session tests first. With both compositor executables installed, run the staged
pair on a private bus using the following commands from the umbrella.

```sh
stage=$(mktemp -d "$PWD/build/m11-XXXXXX")
CMAKE_PREFIX_PATH=/usr ./scripts/install.sh --root "$stage" --yes holonight-appearance-adapters holonight-shell
python3 tests/check_staged_labwc.py "$stage/usr"
python3 holonight-shell/scripts/run-isolated-test.py python3 tests/managed_labwc_smoke.py "$stage/usr" "$stage/screens"
```

The smoke test uses a private systemctl substitute for PID validation and HUP.
For live deployment use the same installer selection without the disposable
root. Follow the [physical session sequence](holonight-desktop.md) at the next
planned logout. Check four desktops, custom shortcuts, native menu icons,
Alt+Tab typography, Settings Apply and Reapply, and personal file contents.

## Local results

Both 0.20.3 executables passed with packaged and personal sources. The
headless run used Adwaita, four workspaces, custom Super shortcuts, a native
menu and cursor overrides. It measured 12 and 18 point title changes at 1×
and 1.25×, switched from dark to light, and exercised invalid saves, atomic
replacement, unchanged saves, native override reload and Shell restart.
A separate isolated virtual keyboard capture showed the switcher on both
executables. The GTK test client has no matching desktop icon and used the
native fallback.

After reboot, the user verified the desktop appearance and live reload from
Settings and reported no remaining issues. The full physical session-switching
sequence remains part of M2 acceptance.
