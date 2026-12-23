# M8 monitor arrangement

HoloNight Desktop appends new displays on the right and restores confirmed
arrangements for each connected set. In Settings, open **Displays**, drag
a monitor or select it with Tab and use arrow keys. Join edges without
overlapping. Escape cancels edits. Reset arrangement prepares a horizontal
row. Apply starts a 15-second preview. Keep saves it, and Revert or timeout
restores the original. Other Settings edits remain independent.

## Integration

1. [WM](../../holonight-wm/docs/output-arrangement.md) owns placement,
   validation, rollback, and per-user state.
2. [System Services](../../holonight-system-services/docs/sdd/output-arrangement.md)
   exposes logical snapshots and asynchronous transactions over an identical
   holonight_output_layout_v1 XML contract.
3. [Settings](../../holonight-settings/docs/sdd/display-arrangement.md)
   consumes the installed Compositor package. Stock labwc, Hyprland and
   Sway lack the private capability.
4. [Shell](../../holonight-shell/docs/sdd/workspace-overview.md) uses the
   version 2 pointer output query for Launcher and both overview shortcuts.
   Workspace membership stays at v5.

Build the native System Services and Shell test targets under build/dev.
Set HOLONIGHT_DISPLAY_SETTINGS_PROBE to the absolute path of the Settings
settings_controls_acceptance binary and run `scripts/wm.sh smoke`. This
compares stock and private sessions, checks protocol parity and workspace
geometry, interrupts previews, and restarts against disposable state.
Stage System Services, Shell, Settings and WM together into a disposable
installer root. Coordinate pins in provider order after acceptance.

## Physical acceptance

Two-monitor testing passed, including stacked displays of unequal sizes,
preview rollback, reconnect, login and return to stock labwc. Launcher,
Window overview and Workspace overview opened on the display under the
pointer. Clicking an application on the other display dismissed Workspace
overview and delivered the same click to the application.
