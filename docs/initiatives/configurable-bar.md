# Configurable bar integration

Build and stage [Shell's configuration package](../../holonight-shell/docs/sdd/configurable-bar.md)
first. Configure [Settings](../../holonight-settings/docs/sdd/configurable-bar.md)
against that installed HoloNightShellConfig package. Both consumers must use the
same ProductConfig definition. No migration is needed.

Settings saves bar.order as one ordered string array, bar.fill_width as a
section ID and `bar.<id>.enabled` as booleans. Spacer has no switch. Weather
retains weather.show_in_bar. The shell watches the shared file and updates
all outputs. Provider changes preserve weather opt-outs.

Check the installed package consumer, Settings document and control tests,
and the shell composition tests. In two-output Hyprland and labwc sessions,
move Clock first, hide Active window and select Spacer. Confirm the layout
reloads on both outputs, open a moved popup and check launcher and sidebar.

Statuses stays one section. The installed schema also supplies
`bar.statuses.order` and `bar.statuses.<id>.enabled`. Stage Shell before
building Settings and check that resetting either group leaves the other
intact. On two outputs, reorder Network and Notifications, hide every
widget, then restore the defaults. Check popup anchors after moving a widget.
