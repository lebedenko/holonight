# M5 spatial workspace previews

[HoloNight Desktop](holonight-desktop.md) adds desktop layout to the
[workspace overview](../../holonight-shell/docs/sdd/workspace-overview.md).
[Membership](workspace-membership.md), [live previews](workspace-previews.md)
and [window moves](workspace-window-moves.md) keep their existing contracts.
Dragging still selects a destination workspace. It does not position windows.

## Contract and build order

1. Build the private WM with `scripts/wm.sh build`. Membership v4 adds
   `subscribe_layout`. Each subscription receives complete replacement batches
   ending in `done`. Output boxes and committed view content boxes share global
   logical coordinates. The WM walks each workspace's bottom, normal and top
   scene trees in paint order and references only the client's own observations.
   Pinned, minimized and unmapped views have no placement. Changes coalesce
   at idle. Destroying the subscription ends delivery. Lock or loss of either
   management permission clears placement with an empty batch.
2. Build and install System Services in a development prefix. The optional
   `WorkspaceLayoutProvider` resolves observations to catalog IDs and checks
   committed workspace assignments. It publishes a separate signal after
   `done` and clears state on teardown or disconnect. Foreign toplevel
   management still negotiates up to v3. The snapshot and integration ABI
   remain at 5.0. Capture authorization is independent.
3. Build Shell, its plugins and probes against the installed prefix. Only the
   open, unlocked workspace overview requests placement. Each card fits the
   bounding rectangle of enabled outputs and clips the same full window image
   once per intersecting monitor. Gaps remain clear. Layout updates leave
   inventory, taskbar, selection and the eight-stream capture policy alone.
   Stock labwc retains its global grid. Membership v1 groups windows, v2 adds
   capture and v3 adds moves. Hyprland and Sway retain per-output placement.

## Acceptance

Run compositor and install-consumer CTests, Shell presentation and overview
Quick tests, QML lint, metadata and architecture checks. Run `scripts/wm.sh smoke`
with wtype and wlr-randr available. Compare stock and private behavior, including
protocol negotiation, teardown, permission changes, modal stacking, resize,
reconnect, output rotation and fractional scale. Check negative origins, gaps,
spanning and partially visible windows. Confirm that the top exposed tile takes
input and the list can activate covered windows. Exercise moves and cancellation
in both schemes in a nested session. Stage all three components together with
the umbrella installer under a disposable root.

Check stock labwc first, then HoloNight Desktop, then return to stock labwc.

## Physical acceptance

Physical testing passed on 23 December 2026 with no reported issues.
The 3840 × 2160 screenshot shows overlapping windows on workspaces 2 and 3
and the empty indicator on active workspace 4.
