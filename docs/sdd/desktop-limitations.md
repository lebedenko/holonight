# Desktop integration limitations

Use this register with the [Phase II roadmap](desktop-functionality.md).
Record a concrete gap when a session cannot provide the full behavior.
Link the relevant milestone, affected sessions, observed constraint, useful
fallback, responsible component and next check. Update the entry when
capabilities change or the gap is resolved.

## Keyboard layout management · M12

The [keyboard editor](keyboard-layout.md) uses a private Desktop protocol.
Hyprland, Sway and stock labwc retain their existing layout controls. Even
on Desktop, selecting a layout from the top bar requires protocol version 2.
Version 1 supports editing the configuration.

System Services exposes the capability to Settings and Shell. During M13,
check how each backend handles conflicts with layout switching shortcuts.
Do not assume that editing shortcuts also grants control of the keymap.

## Application global shortcuts · M23

Stock labwc and Desktop use [managed labwc portal routing](../../holonight-shell/data/xdg/xdg-desktop-portal/labwc-portals.conf),
which disables the application-facing GlobalShortcuts portal. Personal
compositor bindings remain available. This is a session policy, not evidence
that the compositor cannot support application shortcuts.

Shell owns session routing. During M23, check the portal backend and compositor
support for registration, consent and revocation in each session before
changing routing. Compare with the existing [Hyprland smoke test](../../holonight-shell/scripts/hyprland-global-shortcuts-smoke.py).
