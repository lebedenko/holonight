# M10 display enablement and external-only mode

In HoloNight Desktop, open Settings → Displays, select the laptop panel and
turn off Enabled. Apply starts a 15-second preview on the remaining display.
Choose Keep to remember external-only mode for this monitor combination.
Choose Revert or press Escape to undo it. Use Enable beneath the canvas to
bring a disabled monitor back. At least one monitor must stay enabled.

Unplugging the only active external monitor reactivates the panel when
available. Reconnecting the same monitor restores the confirmed pair. The
laptop-only configuration has its own file. Unknown pairs start extended.

## Integration order

1. [WM](../../holonight-wm/docs/display-enablement.md) owns v4 transactions,
   rollback and atomic per-set profiles in `$XDG_STATE_HOME/holonight/outputs-v3`.
   M8 and M9 profiles migrate only on Keep.
2. [System Services](../../holonight-system-services/docs/sdd/display-enablement.md)
   mirrors the XML and installs the Compositor package. Build both Wayland variants.
3. [Settings](../../holonight-settings/docs/sdd/display-enablement.md) consumes
   the installed package. Shell keeps the pointer query and workspace membership v5.
4. Rebuild consumers and run [the local M9 checks](display-modes.md) including
   `scripts/wm.sh smoke` with wtype, swaylock and the rendered Settings probe.
   Install and uninstall WM, System Services, Shell and Settings in a disposable root.

The disposable harness compares stock and private sessions, exercises loss of
the active monitor during and after a preview, and checks restart, reconnect,
power saving, client loss, timeout, failed saves and locking. Backend failures
use the WM test double.

## Physical acceptance

Physical acceptance passed on 2026-12-24 with eDP-1 and DP-3. The existing
window placement and restoration behavior was accepted without changes.

### Regression checklist

Repeat the [M9 hardware matrix](display-modes.md) in laptop-only, external-only
and extended configurations. Include vertical stacks, fractional scales, mixed
refresh rates, normal, maximized and fullscreen windows, and both overviews.
Disable the screen hosting Settings. Unplug during preview and after Keep.
Verify recovery, reconnect, logout and login, suspend and resume, then return
to stock labwc and check isolation. No session default changes are required.
