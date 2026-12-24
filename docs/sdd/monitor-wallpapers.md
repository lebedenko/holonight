# M11 persistent per-monitor wallpapers

**Complete.** Physical acceptance passed in Hyprland, Sway, stock labwc and HoloNight Desktop.
See the [tracked issue](../initiatives/wallpapers/monitor-assignments.md),
[Shell design](../../holonight-shell/docs/sdd/monitor-wallpapers.md) and
[Settings design](../../holonight-settings/docs/sdd/monitor-wallpapers.md).

## Contract

Hyprland, Sway, stock labwc and HoloNight Desktop may enumerate the same outputs differently.
Use exact Qt connector names across sessions. A different port with a different name
is a new identity. No compositor changes or hardware identification are needed.

Without assignments, `background.images` keeps its positional meaning. On the first
individual edit, Settings captures visible effective paths. Only Apply persists the
mapping in `background.monitor_images`, leaving the legacy array intact. The original
screen identities cannot be recovered from an array. Named paths take precedence,
including an explicit empty path for solid color. New connectors get the final legacy
path or solid color. Shared Apply clears all overrides, even for disconnected screens.

## Integration

Settings uses Config's opt-in array comment retention and Shell's installed Qt Core
configuration package. Local checks passed for the standalone consumer, synthetic
output changes, malformed edits, conflicts, activation, both window opening orders
and the Appearance thumbnail. The installer verified Config, Shell and Settings in
a disposable root.

Publish Config and Shell before pinning their revisions in Settings. Publish
Settings before advancing all three umbrella pins.

## Physical acceptance

1. In Hyprland assign distinct images to eDP-1 and DP-3. Verify the same assignments
   in Sway, HoloNight Desktop and stock labwc.
2. Rearrange outputs and change the primary. In HoloNight Desktop disable and
   re-enable each output with the M10 controls.
3. Unplug DP-3, change the laptop wallpaper and reconnect. Verify both assignments.
   Repeat with unsaved edits in the open picker, checking explicit target reselection.
4. Verify logout and login, suspend and resume. Apply one image to all displays,
   then verify it after reconnecting and starting another session.
