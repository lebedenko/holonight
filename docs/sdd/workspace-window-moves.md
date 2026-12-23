# M4 workspace window moves

[HoloNight Desktop](holonight-desktop.md) extends [membership](workspace-membership.md)
and [live previews](workspace-previews.md). The overview can move an observed
window to another existing desktop without switching desktops. Monitor placement,
workspace editing, taskbar filtering and spatial layout remain outside M4.

## Contract and build order

1. Build holonight-wm with `scripts/wm.sh build`. Membership v3 adds
   `move_to_workspace(source, destination, serial)` on the existing observation.
   Both workspace IDs are opaque. The compositor checks the current source,
   destination lifetime, lock, pin and management permissions when executing.
   It uses the native non-following move and focus policy. A refused request
   returns `move_rejected(serial)`. Closure terminates the observation.
   Only assignment followed by done confirms a move.
2. Build and install holonight-system-services into a development prefix.
   The optional Qt interface `WorkspaceWindowMover` returns zero for a local
   refusal or a nonzero pending cookie. The provider resolves the exact live
   observation and strips the provider prefix from known workspace IDs.
   Capture privileges are independent. Stock labwc retains global inventory,
   v1 retains groups and v2 adds previews. Snapshot layout and integration
   ABI 5.0 stay unchanged.
3. Build Shell, its plugins and probes against that installed package.
   [The overview](../../holonight-shell/docs/sdd/workspace-overview.md)
   keeps the original selection during targeting and follows confirmed membership.
   It discards pending UI on rejection, disconnection, dismissal, lock or source
   loss. A two-second timeout gives inline feedback. A late snapshot remains
   authoritative. Cancellation cannot recall a submitted compositor request.

## Local acceptance

Run the provider compositor and install-consumer tests, Shell overview Quick
tests, QML lint, metadata and architecture checks. Run `scripts/wm.sh smoke`
with wtype available through WTYPE_DIR for the full comparative probe. Verify
v1 through v3, identical titles with different pixels, moves during capture,
pinning, stale source and destination IDs, revoked permissions, preserved
window state, eight-of-nine preview priority and two connected outputs.
Exercise keyboard and drag moves in a nested session, including empty and
occupied targets, scrolling, cancellation, both schemes and fractional scale.
Stage System Services, Shell and WM together with the umbrella installer
under a disposable root. Coordinate pins together after local verification.

## Physical acceptance

M3 passed its return-to-stock check. M4 passed physical acceptance across all
three sessions.

1. HoloNight (labwc) passed the baseline checks on stock labwc.
2. On HoloNight Desktop, keyboard and drag moves kept the active desktop
   unchanged. Workspace occupancy, live previews, exact window activation,
   native shortcuts, Alt+Tab and taskbar inventory all passed.
3. After returning to stock labwc, the HoloNight Desktop session markers and
   private capabilities were absent.
