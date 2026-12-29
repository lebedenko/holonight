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

## Keyboard shortcuts · M13

[Shortcut acceptance](keyboard-shortcuts.md) covers isolated and physical
sessions. Desktop and stock labwc lack a mapped directional focus action.
Hyprland lacks minimize and show desktop. Sway also lacks maximize and
window cycling in this catalog. Unavailable assignments remain saved.

System Services can inspect registered Hyprland bindings and simple native
declarations. The managed Hyprland wrapper checks bindings registered while
loading Lua, including imported modules. Later registrations by timers,
plugins or runtime commands can still conflict. Sway includes, modes and
device-specific rules can prevent complete detection. Review the native file when Settings warns
about incomplete inspection. Only recognized defaults can be suppressed by
action ID. Position matching falls back to key symbols for unmapped keys.
On Desktop the compositor intercepted Super+Shift+2, Super+Left and mute.
Manual entry worked. The tested stock labwc session did not advertise
shortcut inhibition. Super+R, Super+Shift+2, Super+Left, Super+F9 and
Super+XF86AudioMute were intercepted during recording. Manual entry worked
for all five combinations. Global shortcuts resumed immediately after
recording ended.

In the tested Sway session, Super+Space switches
focus mode and no layout toggle is configured. Physical J and K shortcuts
worked under US and UA. Sway reported US again after a shortcut save
under UA. Check the active layout after saving and reselect it with
Sway IPC if needed. Session switching and live reload passed across all
four sessions. The tester completed three lock/unlock cycles per session
without reporting exposed content or queued actions.

Settings shows changed shortcut fields by action. Resolution still covers
the entire profile because assignments and replacement approvals can span
actions. Keeping the draft can overwrite unrelated external edits on the
next save. Review all groups before choosing.

Desktop PA-15 remains open. The [staged dispatch retest](ecosystem-performance.md#desktop-findings)
passed two standalone runs below 100 ms p95 but exceeded the target with
interleaved controls. Live Shell CPU was 3.50% of one core managed, 1.79% unmanaged
and 3.67% after restoration. Both increases exceeded 0.5 percentage points
with the same Settings window. Attribution remains unresolved. Repeat the
comparison after relevant changes. Settings startup, filtering, recording,
memory and background activity passed. See the [PA-15 results](keyboard-shortcuts.md#performance-evidence)
before extrapolating to other sessions.

## Fractional decoration rendering · M13a

The [Desktop implementation](../../holonight-wm/docs/fractional-decorations.md)
stabilized title, button and icon sharpness and matched corner joins to
straight borders in nested and native panel tests. All four sides now use one physical
stroke width per scale. On mixed-scale outputs a shared decoration can
still be filtered on the lower-scale display, and each straight edge snaps
to its primary output. Physical acceptance requires a second monitor.
Verify straddling and repeated crossings in both directions at 100 ↔ 125,
125 ↔ 150 and 150 ↔ 200% before closing M13a.
Hyprland, Sway and stock labwc retain their own rendering. M9 remains complete.

## Screenshot capture · M13b

[M13b isolated results](screenshot-capture.md) distinguish the Desktop
snapshot providers from standard capture sources.

- Hyprland 0.57.2 with software cursors included the pointer in both
  output policies. Window and Active Window honored both policies on
  stable targets. An immediate picker capture during tiling was rejected.
- Sway 1.12 and stock labwc 0.20.3 could retain the software pointer after
  inclusion. Window capture omitted it even when requested. This also
  affected Sway Active Window. Stock labwc has no verified focus mapping.
- Direct grim still uses the standard wlroots sources on Desktop and can
  reproduce these issues. Screenshot and the staged Desktop portal use
  the independent snapshot path. Output postprocessing needs native review.
- Only Desktop offers optional server frames. Embedded client decorations
  remain in both modes. Server shadows remain deferred to Phase IV.

M13b closed after manual acceptance of the border fix. Broader native
panel checks, hardware cursor behavior, manual portal interactions and
physical mixed-DPI transitions remain [follow-up work](screenshot-capture.md#native-follow-up).

## Application global shortcuts · M23

Stock labwc and Desktop use [managed labwc portal routing](../../holonight-shell/data/xdg/xdg-desktop-portal/labwc-portals.conf),
which disables the application-facing GlobalShortcuts portal. Personal
compositor bindings remain available. This is a session policy, not evidence
that the compositor cannot support application shortcuts.

Shell owns session routing. During M23, check the portal backend and compositor
support for registration, consent and revocation in each session before
changing routing. Compare with the existing [Hyprland smoke test](../../holonight-shell/scripts/hyprland-global-shortcuts-smoke.py).
