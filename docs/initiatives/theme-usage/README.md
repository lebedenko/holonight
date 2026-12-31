# Theme usage

Status: Accepted

## Goal

Keep the chosen item and the next keyboard target recognizable across schemes,
controls and applications. The [design contract](../../design/theme-usage.md)
owns behavior. The [ledger](TASKS.md) owns migration evidence and status.

## Non-goals

D1 and D2 cover documentation only. Runtime changes require separate design
and review. No new configuration, RGB accents, key bindings, deployments,
publication, pin changes or build dependencies on umbrella documents.

## Participating repositories

| Repository | Ownership | Local SDD |
|---|---|---|
| Umbrella | Design rules, coordination and acceptance | [Contract](../../design/theme-usage.md) |
| `holonight-qt` | Qt tokens, styles and shared controls | [Quick selection glow](../../../holonight-qt/docs/sdd/quick-selection-glow/DESIGN.md) |
| `holonight-file-browser` | Shared file views and selection | Pending |
| `holonight-shell` | Shell surfaces and authentication | [Current devices](../../../holonight-shell/docs/sdd/current-device-rows/DESIGN.md) |
| `holonight-settings` | Settings controls and appearance previews | Pending |
| `holonight-files` | File listings and navigation | Pending |
| `holonight-viewer` | Viewer controls and thumbnails | Pending |
| `holonight-ai` | Workspace controls and provider rows | Pending |
| `holonight-pkg-manager` | Package lists and actions | Pending |
| `holonight-greeter` | Pre-session controls within greeter appearance limits | Pending |
| `holonight-screenshot` | Capture and editor chrome, preserving annotation and image colors | Pending |
| `xdg-desktop-portal-holonight` | Portal dialogs and chooser rows | Pending |
| `holonight-config` | Appearance contracts, retaining local schema ownership | Pending |
| `holonight-appearance-adapters` | Supported desktop theme projections | Pending |
| `holonight-icons` | Semantic icon use, preserving artwork and recoloring contracts | Pending |
| `holonight-hyprlock` | Fixed lock-screen styling within existing offline and deployment constraints | Pending |
| `holonight-grub` | Fixed boot styling within existing offline and deployment constraints | Pending |

## Cross-repository contracts

Qt owns role resolution, metrics, control behavior and mappings. Consumers own
committed values, cursor routing, activation and custom content. Preserve
[appearance propagation](../live-appearance/DESIGN.md), explicit palette and
runtime style overrides. Fixed assets use the design within platform limits.
Keep component sessions local and link future implementation designs here.

## Quick selection decision

The [Quick selection design](../../../holonight-qt/docs/sdd/quick-selection-glow/DESIGN.md)
supersedes the solid Quick row treatment in V3.4b. Stage Qt first, then verify
Files list and grid, Shell navigation, Viewer thumbnails and the portal picker
with the installed provider. The picker inherits the shared row from File Browser.
Check both styles and compare the gallery and picker before pinning this milestone.

## Dependency order

1. D1 establishes policy. D2 consolidates Qt references and links all entry points.
2. V1 resolves focus, derived roles and contrast before V2 changes shared controls.
   V2 includes representative consumer checks before broad adoption.
3. V3.4 corrects button feedback and regular rows in Qt first. Stage the
   provider before checking Package Manager, AI, Files, Settings and Shell.
   Verify shell current devices separately from regular rows before resuming
   [manual acceptance](TASKS.md#v34-findings-and-manual-acceptance).
   V3.5 separately reviews Widget list and tree migration. V4 covers remaining
   specialized surfaces, application content, projections and reporting-only
   audits before promoting reliable checks.
4. Coordinate development through the umbrella. Publish providers before dependent
   consumer revisions and pin coherent milestones in separately authorized work.

## Integration acceptance criteria

For D1/D2 review links, scope, current versus target descriptions and whitespace.
For visual work extend existing palette, resolver, contrast, dropdown, input,
navigation and rendering tests first. Use isolated fixtures, focused consumer
regressions and an isolated native prefix with installed packages. Keep native
desktop interaction manual where required.

| Dimension | Required coverage |
|---|---|
| Palette | All 16 built-in schemes × default, blue, cyan, violet and yellow. Include explicit application/control palette overrides separately. |
| Interaction | Pointer hover, click, press, Tab, Backtab, arrows, supported Vim navigation, activation and cancellation |
| Combined states | Selected and focused together, selection with another cursor, selected hover/press, focused error, disabled selection |
| Live changes | Scheme and accent switching with existing windows, open dropdowns, preserved selection, cursor and scroll position |
| Geometry | Scale factors 1, 1.25, 1.5 and 2, supported corner styles, clipping and nested controls |
| Compatibility | Standard Qt Quick Controls, shared composites, Widgets, Fusion overrides and installed-package consumers |

- [ ] Each package passes local verification and has a published commit.
- [ ] Clean pinned revisions satisfy the contracts together.
- [ ] Integration builds and tests pass in dependency order.
- [ ] Manual ecosystem checks pass and evidence is recorded in the ledger.
