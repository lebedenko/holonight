# M9 display modes and fractional scaling

**M9 complete.** The user confirmed that all physical checks passed on the
laptop and external monitor.

This feature belongs to HoloNight Desktop.
Stock labwc, Hyprland and Sway do not advertise the private global.

In Settings → Displays select a monitor, choose its resolution and refresh
rate, then set a scale preset or enter a custom percentage from 100 to 300.
The page shows the normalized percentage and effective size. Drag or use
arrow keys to join edges. Reset arrangement keeps the draft modes and scales.
Cancel discards the draft. Apply starts a 15-second preview. Choose Keep to
save or press Escape to revert. Closing Settings also reverts the preview.

## Components and verification

1. [WM](../../holonight-wm/docs/display-modes.md) owns v3 validation,
   hardware testing, rollback and atomic per-set profiles under
   `$XDG_STATE_HOME/holonight/outputs-v2`. Legacy positions migrate on Keep.
2. [System Services](../../holonight-system-services/docs/sdd/display-modes.md)
   mirrors the XML and exposes replacement snapshots. Install its Compositor
   package before building consumers. Check both Wayland build variants.
3. [Settings](../../holonight-settings/docs/sdd/display-modes.md) owns drafts
   and edge alignment. Older protocol versions keep position-only controls.
   Shell continues to use the v2 pointer query and workspace protocol v5.

Run the Meson output-arrangement test and DisplayArrangement CTest cases.
Build output_layout_smoke, labwc_protocol_smoke, labwc_workspace_smoke,
Shell and settings_controls_acceptance under the component build/dev trees.
Run `scripts/wm.sh smoke` with WTYPE_DIR pointing at the directory containing
wtype and HOLONIGHT_DISPLAY_SETTINGS_PROBE set to the absolute Settings probe.
Include swaylock for the lock interruption. The harness uses disposable
sessions for rendered scale changes, client loss, unplug, contention, timeout,
failed saves, restart, reconnect and both overviews. Verify a disposable
installer root and check the expanded live selection before deployment.

## Physical checklist

- Log into HoloNight Desktop. Check 2560 × 1600 at 60 and 240 Hz on the
  laptop. Check 4K and lower external resolutions, including fractional rates.
- Test 100%, 125%, 150% and 200% on each monitor and a custom laptop value.
  At 125% the laptop should report 2048 × 1280. Check a centered vertical stack.
- Move Qt, GTK, browser, terminal and available Java windows between screens.
  Check maximized and fullscreen geometry, pointer crossings, bars, popups,
  wallpaper, screenshots, workspace previews and both overviews.
- Try Keep, Escape, Revert, timeout, closing Settings and unplug during preview.
  Confirm laptop-only and paired configurations survive reconnect and login.
- Return to stock labwc and verify session isolation. Record toolkit-specific
  and XWayland rendering issues separately from compositor geometry or
  notification failures. No toolkit overrides are installed.

## Publication

Publication requires separate authorization. Publish providers before
consumers and update umbrella pins last.
