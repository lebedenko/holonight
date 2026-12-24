# Phase II — Desktop functionality

**Active roadmap.** Continue [Phase I — Desktop foundation](holonight-desktop.md)
with M13. The goal is to make everyday desktop behavior configurable through
Settings and accessible through Shell with both keyboard and pointer.

## Support across compositors

For every feature, evaluate HoloNight Desktop, Hyprland, Sway and stock labwc
during design. Implement supported behavior in parallel within the same
milestone. Where full support is impossible, deliver the useful subset and
explain what is missing in the [limitations register](desktop-limitations.md).
Keep stock labwc distinct from Desktop even when both use the same adapter.

Use this table in each milestone design. Record results per operation when
support differs within a feature.

| Session | Capability and implementation path | Delivered behavior and limits | Local verification and result |
| --- | --- | --- | --- |
| HoloNight Desktop | Pending | Pending | Pending |
| Hyprland | Pending | Pending | Pending |
| Sway | Pending | Pending | Pending |
| Stock labwc | Pending | Pending | Pending |

- Check available protocols, IPC and native configuration before extending
  the fork. Use runtime capabilities to expose actions. Preserve personal
  configuration and existing session defaults.
- Distinguish full, partial, unavailable and inapplicable behavior. For example,
  a backend may support changing a setting for this session only. Make that
  lifetime clear and omit unsupported persistence controls.
- Verify each session locally, including fallback when a capability is absent.
  Exercise supported operations and check that unavailable actions cannot
  report success. Record untested cases explicitly. A missing test environment
  does not establish a compositor limitation.

## Milestones

### Input and interaction

| Milestone | Outcome |
| --- | --- |
| M13 Keyboard shortcuts | Record bindings for named actions and custom commands, detect conflicts, restore defaults and apply changes live where supported. |
| M14 Mouse and touchpad | Configure individual devices, acceleration, scrolling, tapping and supported gestures. Preserve choices across reconnection. |
| M15 Window behavior | Configure focus, raising and placement. Support directional focus, movement and resizing, including modifier-assisted pointer actions. |

### Workspaces and windows

| Milestone | Outcome |
| --- | --- |
| M16 Workspaces | Create, rename, reorder and remove workspaces. Configure persistence and navigation through Settings and workspace menus. |
| M17 Window properties | Control stacking order, always-on-top and visibility across workspaces independently through actions and window menus. Restore prior state. |
| M18 Window rules | Create rules from a window or Settings. Match applications and set workspace, output, geometry and initial properties. |
| M19 Snapping | Place stacking windows at edges, corners and configured regions by keyboard or pointer across monitors. |
| M20 Pinned overlays | Pin a window, choose placement and monitor, remember geometry, hide temporarily and restore prior properties on unpinning. Define fullscreen behavior. Offer click-through only with a reliable recovery shortcut. |

### Advanced workflows

| Milestone | Outcome |
| --- | --- |
| M21 Individual scratchpads | Summon named applications on demand or temporarily set aside an existing window. Restore geometry and focus, with configurable monitor placement. |
| M22 Scratchpad integration | Configure placement and behavior in Settings. Find scratchpads in the launcher, reuse existing windows and switch between scratchpad and pinned overlay. |
| M23 GlobalShortcuts portal | Support application requests, consent, conflict handling and revocation separately from personal compositor bindings. Reuse existing session portals where available. |
| M24 Independent workspaces per monitor | Evaluate and design output-specific switching, assignment, hotplug and recovery before committing to implementation scope. |
| M25 Overlay workspaces | Evaluate and design summonable groups of stacking windows with independent focus and visibility before committing to implementation scope. |

A named scratchpad shortcut launches, reveals, focuses or hides the window
depending on its current state. Restore previous focus on hide. Default to
following the focused monitor and hiding on workspace change. Make hiding on
focus loss opt-in. Temporary scratchpads expire when their window closes.

### Stabilization

| Milestone | Outcome |
| --- | --- |
| M26 Reliability and compatibility | Exercise session recovery, hotplug, suspend and resume, XWayland, fullscreen, locking and representative applications across sessions. |
| M27 Performance | Compare idle and active CPU, memory, startup, frame latency, input response and multi-monitor behavior against recorded baselines. Optimize and retest regressions. |

## Design and acceptance

Use the same action identities in shortcuts, menus, launcher and Settings.
Keep the meaning of focus, move and resize independent of layout policy.
Keep workspace identity independent of names and order so renaming a
workspace preserves rule targets. Share placement, geometry and focus
handling across ordinary windows, overlays and scratchpads.

Write the milestone design when work begins. Link component designs, define
shared contracts and dependency order, and record the four session results.
Follow [proportional verification](../../CONTRIBUTING.md) throughout. Start with
focused regressions, test affected installed-package boundaries and use
disposable roots for installer checks. Record relevant physical acceptance,
fixes and retests before closing a milestone. Measure performance as features
land so M27 has comparable baselines.

## Later phases

Begin these phases only after required functionality is implemented, tested
and optimized. Decide their relative order after Phase II.

- **Phase III — Tiling.** Support stacking and automatic tiling per workspace,
  a global default, reversible mode changes, layout restoration, floating
  exceptions, reflow, keyboard and pointer manipulation, multiple layouts,
  grouped containers, adaptive decorations and tiled overlay workspaces.
- **Phase IV — Visual experience.** Add graphical effects, shadows, blur,
  window animations, workspace and overview transitions, scratchpad and
  overlay motion, animated placement feedback and reduced-motion preferences.
