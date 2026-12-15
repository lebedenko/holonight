# Journal remediation

[Agentd and healthd](../../holonightd/README.md) and the [Shell session](../../holonight-shell/README.md)
can be built independently. Agentd sends an absolute icon path in the existing notification
field, after checking the per-user override. Shell accepts the path through its existing
exact renderer and defers any fallback until the current image status update completes.

The umbrella source installer stages the private agent asset and both Labwc portal
preference files under `/usr`. Check the staged SVG against the source and run the
Shell portal routing tests with `HOLONIGHT_PORTAL_STAGE` pointing at the staged
`usr` directory. In fresh compositor sessions, check Settings and FileChooser
through the broker, verify that Labwc omits GlobalShortcuts, and create a
GlobalShortcuts session on Hyprland.

Healthd keeps its existing thresholds and adds the triggering measurements to
diagnostic log lines. Exercise pacman lock detection with a disposable libalpm
database and verify that a held empty lock produces no stale-lock finding.
