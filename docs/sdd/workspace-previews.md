# M3 live workspace previews

Extend [M2](workspace-membership.md) in dependency order. The private compositor
adds a v2 capture_identifier event before observation done. Only expose the
paired ext handle ID to clients allowed to see its list. Empty means unavailable.
Version 1 keeps the original wire sequence. System Services commits both fields
together into existing snapshot fields. Activation always uses the wlr handle.

Shell resolves unique IDs in the live catalog against the capture connection's
ext list. While open, prioritize selected then visible cards within eight streams,
5 FPS each, 320 px previews and 64 MiB per source. Preserve aspect ratio and
the last valid same-window frame while waiting. Drop stale frames on reassignment,
failure, dismissal or lock. Keep M2 icon tiles without capture and the global grid
without membership. Other windows, lists and taskbar remain independent.

Compare both labwc executables with the installed provider and development Shell.
Check identical windows with different pixels, live repaint, resize, moves,
minimize, pin, activation, closure, restart, denied access and overflow. Exercise
two connected outputs, both schemes, fractional scale and nested input. Keep
hot-unplug separate. Stage all three components together. Physical acceptance
requires a separately authorized deployment and a return to stock labwc.

## Local acceptance

Run `scripts/wm.sh smoke` with wtype on PATH or its directory in WTYPE_DIR.
The [pixel probe](../../holonight-shell/tests/labwc_workspace_smoke.cpp) reads the
[Shell image provider](../../holonight-shell/apps/shell/app/OverviewThumbnails.cpp)
by activation ID. It checks blue and red windows with identical metadata, a green
repaint, a portrait resize, pinning, access revocation, eight of nine streams,
priority changes, dismissal and closure.

The headless comparison used stock labwc and a two-output private compositor
with the light scheme and 1.25 scale on the first output. Nested under Hyprland,
the development Shell showed both colors in dark mode before and after restart.
Denying the external list and image copy interface preserved both grouped icons
and the count. Inactive content was available in the headless run. Clients that
suspend rendering while hidden or minimized cannot provide fresh pixels.
