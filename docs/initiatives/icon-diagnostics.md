# Installed icon lookup and popup timing

The shell trace is a workload sample for desktop-wide coverage work. Configure
`HOLONIGHT_ICON_TRACE` on the installed shell user service and keep the output in
an ignored build directory for later analysis. Artwork and aliases are tracked
by the desktop-wide icon theme project.

Install the Qt provider into a development prefix before building the shell
against its exported targets. The popup consumer opts Audio and Network into
deferred icon loading. The shell's existing `HOLONIGHT_STATUS_POPUP_TRACE=1`
diagnostics include pending, ready and failed deferred images alongside frame swaps.

Compare indexed selection to the original resolver using the same installed artwork
and request list. In nested Hyprland, measure the first nonempty Wayland buffer,
the first accepted Audio slider input and the first frame with completed icon requests
independently. Use a disposable appearance configuration for theme and scale tests.

[Qt icon lookup design](../../holonight-qt/docs/sdd/icon-lookup/README.md)
