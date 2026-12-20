# Theme usage — coordination ledger

| ID | Repository | Deliverable | Depends on | Local SDD | State | Commit | Verification |
|---|---|---|---|---|---|---|---|
| D1 | Umbrella | Design, visual reference and backlog | — | [Contract](../../design/theme-usage.md) | Done | `f85717d64ff0` | Guide reviewed, SVG rendered and whitespace checked |
| D2.1 | holonight-qt | Qt reference consolidation and required reading for Qt tokens, styles and shared controls | D1 | — | Done | `b6df23beffcd` | Both entry points and paths checked |
| D2.2 | holonight-file-browser | Required reading for shared file views and selection | D1 | — | Done | `32134bc3dc13` | Both entry points and paths checked |
| D2.3 | holonight-shell | Required reading for shell surfaces and authentication | D1 | — | Done | `706089741f76` | Both entry points and paths checked |
| D2.4 | holonight-settings | Required reading for settings controls and appearance previews | D1 | — | Done | `b6777c2d8146` | Both entry points and paths checked |
| D2.5 | holonight-files | Required reading for file listings and navigation | D1 | — | Done | `35c8202a81ad` | Both entry points and paths checked |
| D2.6 | holonight-viewer | Required reading for viewer controls and thumbnails | D1 | — | Done | `4328bd25e145` | Both entry points and paths checked |
| D2.7 | holonight-ai | Required reading for workspace controls and provider rows | D1 | — | Done | `3a2e3e1cad7d` | Both entry points and paths checked |
| D2.8 | holonight-pkg-manager | Required reading for package lists and actions | D1 | — | Done | `b608fde83df0` | Both entry points and paths checked |
| D2.9 | holonight-greeter | Required reading for pre-session controls within greeter appearance limits | D1 | — | Done | `c39efc0aa17d` | Both entry points and paths checked |
| D2.10 | holonight-screenshot | Required reading for capture and editor chrome, preserving annotation and image colors | D1 | — | Done | `235f86d1bdd7` | Both entry points and paths checked |
| D2.11 | xdg-desktop-portal-holonight | Required reading for portal dialogs and chooser rows | D1 | — | Done | `7a4875b3f1e2` | Both entry points and paths checked |
| D2.12 | holonight-config | Required reading for appearance contracts, retaining local schema ownership | D1 | — | Done | `95ea61fef572` | Both entry points and paths checked |
| D2.13 | holonight-appearance-adapters | Required reading for supported desktop theme projections | D1 | — | Done | `68b9c1b02580` | Both entry points and paths checked |
| D2.14 | holonight-icons | Required reading for semantic icon use, preserving artwork and recoloring contracts | D1 | — | Done | `70c4853ee1f8` | Both entry points and paths checked |
| D2.15 | holonight-hyprlock | Required reading for fixed lock-screen styling within existing offline and deployment constraints | D1 | — | Done | `a5b849a18cf4` | Both entry points and paths checked |
| D2.16 | holonight-grub | Required reading for fixed boot styling within existing offline and deployment constraints | D1 | — | Done | `904006406aa9` | Both entry points and paths checked |
| V1 | holonight-qt | P0.1–3, P0.8 and contrast | D2 | [Foundations](../../../holonight-qt/docs/sdd/theme-usage-foundations/DESIGN.md) | Verified locally | 17f5234 | 80 accents, 240 pairs, 48 surface steps |
| V2 | holonight-qt | P0.4–6 | V1 | [Interactions](../../../holonight-qt/docs/sdd/theme-usage-interactions/DESIGN.md) | Verified locally, see V3.1 | 3dc091e | 16 schemes, 64 geometry cases and five consumer fixtures |
| V3.1 | Seven consumers | Five selection blockers | V2 | [Local designs](#v31-consumer-selection) | Fixtures resolved, native review pending | [Pins](#v34-findings-and-manual-acceptance) | Dual styles, staged consumers and render matrix |
| V3.2 | Shell and Settings | Authentication, Bluetooth and sidebar | V2 | [Local results](#v32-consumer-results) | Fixtures resolved, native review pending | [Pins](#v34-findings-and-manual-acceptance) | Both styles, private Sway, contrast and geometry matrix |
| V3.3a | Greeter | Selection and status | V2 | [Results](#v33-consumer-results) | Fixtures resolved, native review pending | 280734e | Fake services and live accent matrix |
| V3.3b | File Browser, Files and Portal | Links and selection feedback | V2, V3.1 | [Results](#v33-consumer-results) | Fixtures resolved, native review pending | [Pins](#v34-findings-and-manual-acceptance) | Installed consumers and both styles |
| V3.3c | Qt | P0.7 | V2 | [Compatibility review](../../../holonight-qt/docs/sdd/theme-usage-consumers/DESIGN.md) | Reviewed, implementation pending decision | d587318 | Widget fixture, Dolphin and PCManFM-Qt |
| V3.4a | Qt | Button feedback changes hue | V2 | [Tokens](../../../holonight-qt/docs/theme-tokens.md) | Open for manual review | `cc5b22b` | 80 accent combinations and button pixels |
| V3.4b | Qt, Package Manager, AI | Stripes, outlines and inconsistent dropdown corners | V3.1 | [Contract](../../design/theme-usage.md) | Open for manual review | Qt `cc5b22b`, Package Manager `0e384ae`, AI `8f9ea77` | Both styles and 32 geometry cases |
| V3.4c | Shell | Current device fill obscures device information | V3.1 | [Current devices](../../../holonight-shell/docs/sdd/current-device-rows/DESIGN.md) | Open for manual review | `261f1dd` | Network and audio fixtures |
| V3.5 | Qt | Style-owned Widget lists and trees | V3.3c | [Review](../../../holonight-qt/docs/sdd/theme-usage-consumers/DESIGN.md) | Separate follow-up | — | Dolphin, PCManFM-Qt and Widget fixtures |
| V4 | P2 owners | Remaining surfaces and audits | V3 | Pending | Planned | — | Integration matrix |
| I-001 | Umbrella | Verify published revisions | V1–V4 | — | Planned | — | Record date, commands and results before integration |

D1 and D2 are published on main. Documentation review
covered all 16 components, local source targets and standalone URL paths
against the umbrella main branch layout. Whitespace
checks passed across the umbrella and components. Split visual milestones by repository as designs land.
Remaining visual findings await verification against the [coverage matrix](README.md).

## P0 — Qt foundations

P0.1–3 and P0.8 depend on D2. Verify accent changes leave scheme focus intact, refresh
all derived pairs and respect explicit palette groups and alpha. P0.4–6 depend
on V1. Render each combined state, cancel dropdown navigation and check a
single unclipped ring on composites. Gate P0.7 on V2 and Dolphin and third-party
review, including existing quiet-selection expectations.

| Priority | Finding and evidence | Remediation |
|---|---|---|
| P0.1 | Accent overrides replaced keyboard focus. | Scheme focus colors and alpha survive accent changes. |
| P0.2 | Selection derivatives could retain the native accent. | Native and overridden palettes share finalization. |
| P0.3 | Highlight overrides changed focus. | ControlPalette reads the scheme focus token separately. |
| P0.4 | Pressing used to hide the selected overlay. | [RowBackground](../../../holonight-qt/qml/RowBackground.qml) separates solid selection, feedback and cursor. Shared rows expose matching foregrounds. |
| P0.5 | Dropdowns painted navigation as selection. | [ComboBox](../../../holonight-qt/qml/ComboBox.qml) and [HnIconComboBox](../../../holonight-qt/qml/controls/HnIconComboBox.qml) retain the committed fill during navigation and cancellation. |
| P0.6 | Keyboard focus competed with semantic borders. | [FocusRing](../../../holonight-qt/qml/FocusRing.qml) preserves validation and choice strokes. Breadcrumbs use scheme focus. |
| P0.7 | [holonightstyle.cpp:363–368](../../../holonight-qt/src/style/holonightstyle.cpp#L363) and [item rendering](../../../holonight-qt/src/style/holonightstyle.cpp#L976) deliberately implement quiet Widget selection. | Reviewed in [V3.3c](#v33-consumer-results). Implementation awaits a separate decision. |
| P0.8 | Uneven elevation made raised surfaces dominate some schemes. | Preserve direction and balance the three OKLab steps per scheme. |

**V1 measurements.** Resolver failures at 4.5:1 fell from 15 at rest, 27 on hover
and 15 on press to zero in each state. All 48 structural steps meet the contract.

Reuse `borderFocus`, `focusRing`, `HnMetrics.focusBorderWidth`, `HnSurfaceFrame`, `HnButtonSurface`, `HnInputInteraction`, `HnNavigation`, `NavigationCursor`, `keyboardCursor` and `currentItemSelects`.

`HnInputInteraction.keyboardInput` tracks window input separately from stationary-pointer suppression. Use native visual focus where available.

### V3.1 consumer selection

Use the staged native V2 installation. Install File Browser into that prefix
before configuring Files and the chooser. Keep QMarkdown in the same prefix
and put its QML root first so system controls cannot shadow V2.

| Stage | Local designs | V2 finding and outcome |
|---|---|---|
| V3.1a | [Package Manager](../../../holonight-pkg-manager/docs/sdd/theme-usage-consumers/DESIGN.md) | Resolved. Custom columns and badge use matching foregrounds while the checkbox remains independent. |
| V3.1a | [AI](../../../holonight-ai/docs/sdd/theme-usage-consumers/DESIGN.md) | Resolved. The provider ID owns selection and the semantic chevron recolors on the outlined fill. |
| V3.1b | [File Browser](../../../holonight-file-browser/docs/sdd/theme-usage-consumers/DESIGN.md), [Files](../../../holonight-files/docs/sdd/theme-usage-consumers/DESIGN.md), [Portal chooser](../../../xdg-desktop-portal-holonight/docs/sdd/theme-usage-consumers/DESIGN.md) | Resolved. Membership, cursor and editor are independent. Selected details, gutter and fallback glyphs remain readable. Files grids retain quiet selection. |
| V3.1c | [Settings](../../../holonight-settings/docs/sdd/theme-usage-consumers/DESIGN.md) | Resolved. Checked icons follow the row and keyboard indication can coincide with the active page in shared navigation. |
| V3.1c | [Shell](../../../holonight-shell/docs/sdd/theme-usage-consumers/DESIGN.md) | Resolved. Browse, search and clipboard candidates retain activation feedback without committing a row. Categories remain committed. |

Local evidence in ignored `build/v31` includes Dark and Light comparisons,
16 scheme renders and 64 scale and corner combinations. A live fixture
checked selection, candidate, search text, caret and scroll across scheme
and accent changes. All 240 resting, hover and press pairs reached 4.5:1.
The five findings were consumer issues. No provider regression was identified.
Settings’ default lint search also found older system metadata. Isolated
`qmllint --bare` with the staged imports first passed for NavPanel.

Manual native acceptance remains open for Files drag, rectangle selection
and inline editing, chooser modifier selection, activation and cancellation,
and nested checkbox focus during package row interaction. No deployment or
pin changes.

The [Qt proposal](../../../holonight-qt/docs/sdd/selection-color-consistency/TASKS.md)
also reports static Dark/Light selection ratios of 7.37/4.15 and negative and
visited pairs near 1.01. In V1 test normal, selected, inactive and disabled
groups, including positive, neutral, negative and visited content. Require
4.5:1 for normal selected text, non-color status cues and documented exceptions.
Retire the Light deviation only after verification. In V4 compare generated KDE
files and effective Plasma palettes after user accent overrides and tinting.
Check independent Accent, Highlight, focus and hover.

### V3.2 consumer results

| Stage | Consumer | Classification and local evidence |
|---|---|---|
| V3.2a | [Shell authentication](../../../holonight-shell/docs/sdd/theme-usage-consumers/DESIGN.md) | Resolved. Action and identity foregrounds follow the accent. Escape retains the identity. Eight authentication suites and four private Sway runs passed at scales 1 and 1.25 across Holonight and Fusion. |
| V3.2b | [Shell Bluetooth](../../../holonight-shell/docs/sdd/theme-usage-consumers/DESIGN.md) | Resolved. Expansion, cursor and nested focus are separate. The initial adapter index now resolves by ID. Both styles passed 20 cases each. |
| V3.2b | [Settings Bluetooth](../../../holonight-settings/docs/sdd/theme-usage-consumers/DESIGN.md) | Resolved. Selected labels, icons and battery share the on-fill color. Both styles passed eight presentation cases each, including adapter cancellation and Pair. |
| V3.2c | [Shell sidebar](../../../holonight-shell/docs/sdd/theme-usage-consumers/DESIGN.md) | Resolved. Focus leaves date and tab selection visible. The calendar test caught a caption weight override. Today, events, fallback artwork and footer activation passed in both styles. |

The native builds used the V3.1 prefix with matching V2 delegate sources.
Import policies and lint targets passed. Settings required a separate staged-first
lint pass to avoid older system metadata. Shell source suites passed with
offscreen hover enabled. Compiled and runtime checks passed with host icons
available and buses disabled. Both Settings style profiles passed.

Ignored build/v32 fixtures compared 80 before/after pairs across 16 schemes
and 64 geometry cases (Dark, Light, Mocha, Latte at 1, 1.25, 1.5 and 2 with
rounded, chamfered, hybrid and square corners). Live reload exercised five
accents per scheme with a selected device, expanded row, date and focused
open combo retaining its candidate and scroll offset. The primary action,
hint and row foregrounds matched. The lowest of 240 rest, hover and press
contrast ratios was 4.5001:1. No provider regression was identified.

Native desktop review remains open for compositor focus and clipping in
Askpass and Polkit, Bluetooth pointer and nested focus routing, and sidebar
navigation during appearance changes. Use synthetic authentication data.

### V3.3 consumer results

| Stage | Consumer | Classification and evidence |
|---|---|---|
| V3.3a | [Greeter](../../../holonight-greeter/docs/sdd/theme-usage-consumers/DESIGN.md) | Resolved. Account commitment, keyboard candidate, Escape, status kinds and primary action passed fake-service and demo checks in both styles. |
| V3.3b | [File Browser](../../../holonight-file-browser/docs/sdd/theme-usage-consumers/DESIGN.md) | Resolved. Installed Markdown uses primary. Quick and QML plugin checks preceded downstream verification. |
| V3.3b | [Files](../../../holonight-files/docs/sdd/theme-usage-consumers/DESIGN.md) | Resolved. Accent reload retained Markdown source and scroll. Both styles passed 21 focused tests. Drop and rectangle roles follow selection. Cyan search, violet numbering and mode badges remain intentional distinctions. |
| V3.3b | [Chooser](../../../xdg-desktop-portal-holonight/docs/sdd/theme-usage-consumers/DESIGN.md) | Verified unchanged against the installed browser. Both private-bus runs and icon scale checks passed. |
| V3.3c | [Qt Widgets](../../../holonight-qt/docs/sdd/theme-usage-consumers/DESIGN.md) | Widget compatibility decision. Scope a future change to style-owned rows first. Keep quiet rendering and tests pending approval. |

The V3.1 prefix matched staged V2 Quick modules. Ignored build/v33 contains
before and after Greeter and Files fixtures and the Widget matrix. Each covers
16 schemes and the four scales and four corner profiles on Dark, Light, Mocha
and Latte. Live account and primary foregrounds matched across 80 combinations.
The minimum of 240 contrast ratios was 4.5001:1. No provider regression was found.

Native desktop checks remain open for Greeter focus and clipping, file drags,
rectangle cancellation, editing and chooser interaction. Retain the V3.1 and
V3.2 manual items above. The transformed caret remains a separate issue.
No publication, live deployment or pin changes.

### V3.4 findings and manual acceptance

V3.4 updates the umbrella pins and all eleven Qt consumer manifests.
Settings follows Shell `7e7534c`. Files, Viewer and the portal follow File
Browser `0fec216`. The table preserves the baseline from umbrella `b07dc93`
for the earlier verification results.

| Component pin | Included changes |
|---|---|
| Qt `3dc091e` | V1 `17f5234`, V2 `3dc091e`, V3.3c `d587318` |
| Package Manager `ff28744`, AI `15ff2e1` | V3.1a `ea59531`, `6cf2a8b` |
| File Browser `d00f821`, Files `cc09a7b`, Portal `4298a3e` | V3.1b `43b2cc9`, `d6263c7`, `67311cd` and V3.3b `27236dc`, `881bc59`, `60f57d4` respectively |
| Settings `3c41023` | V3.1c `0a5de36`, V3.2b `9a0bebc` |
| Shell `0dd5c29` | V3.1c `7f262a8`, V3.2a–c `9489675`, `f09dfb1`, `5e0fc80` |
| Greeter `ad46c73` | V3.3a `280734e` |

Local checks used the installed Qt provider in `build/v34/usr`. Before and
after fixtures in `build/v34/comparison-{dark,light}.png` show representative
rows. Pixel checks covered Dark and Light at 1, 1.25, 1.5 and 2 with rounded,
hybrid, chamfered and zero-radius corners. All 240 selected-text pairs met
4.5:1. The 16 regenerated KDE exports match the provider. V4 still owns the
desktop projection review.

| Surface | Local outcome | Manual review still open |
|---|---|---|
| Applications | Quick and Widget button states, explicit palettes, both dropdown types, AI provider and Settings navigation fixtures passed. | Inspect neutral and primary feedback, fill shape and focus in native windows. |
| Package Manager | Both runtime styles, policy fixtures and 45 view tests passed. | Navigate package rows and move focus into and out of the checkbox. |
| Files and chooser | Places, membership and editing passed in both styles. Both private-bus chooser suites, icon scale checks and isolated preview cancellation passed. | Drag, cancel rectangle selection, edit, extend selection with modifiers, activate and cancel in the chooser. |
| Shell | Both styles passed Wi-Fi signal tiers, output and input controls, Bluetooth, sidebar and launcher tests. | Inspect signal readability and default device markers, adjust volume and navigate Bluetooth and the sidebar. |
| Authentication | Synthetic Askpass and Polkit fixtures passed under both styles at 1 and 1.25. | Inspect focus and clipping with synthetic prompts. |
| Greeter | Four isolated runtime checks passed across both styles at 1 and 1.25. | Inspect keyboard selection, focus and clipping. |
| Appearance | Live device text initially stayed dark-theme colored under Fusion. Explicit window text binding fixed it. Both styles retained device state, keyboard target and Settings search position across scheme and accent reloads. | Switch scheme and accent with native windows and popups open and verify cursor and scroll. |

**V3.4 Shell recheck.** All six focused QML suites passed under Holonight
and Fusion. A visual review of compiled delegates in private Sway at 1.25×
confirmed neutral Bluetooth press feedback, cyan output, blue application
and violet input rows, solid launcher categories and a Return hint only on
the keyboard target. Live Dark and Light changes covered inherit, rounded,
hybrid and chamfered profiles. Reopening and immediate Return activation
passed in the launcher fixture. Full desktop review with real devices remains
open. The Light preview also showed faint Recent text and a faint Bluetooth
chevron after switching schemes under Fusion.

**Open Qt palette defect.** The Dark and Light `pressedOverlay` literals
in [palette.cpp](../../../holonight-qt/palette/palette.cpp) put alpha last.
Qt reads the first byte as alpha, giving a green press in Dark and a
transparent press in Light. Review authentication and sidebar consumers
before changing the shared tokens. Bluetooth now uses `surfaceElevated`.

Keep V3 open until each manual review has a recorded outcome. For V3.5
preserve quiet Widget tests until reviewed. Check overrides, multiple selection,
focus and fractional scaling first on standard lists and trees. Keep custom
painting, scenes, editors, grids and table cells outside that change.

## P1 — Consumer checks after V2

| Area | Concrete findings |
|---|---|
| Authentication | Resolved in [V3.2a](#v32-consumer-results) for Askpass and Polkit. |
| Bluetooth | Resolved in [V3.2b](#v32-consumer-results) for Shell and Settings. |
| Sidebar | Calendar, tab and footer findings resolved in [V3.2c](#v32-consumer-results). |
| File Browser | [DirectoryListing.qml:50](../../../holonight-file-browser/qml/DirectoryListing.qml#L50) separates the cursor from membership as of V3.1. [DetailedListRow.qml:89](../../../holonight-file-browser/qml/DetailedListRow.qml#L89) supplies custom foregrounds. [MarkdownDocument.qml:66](../../../holonight-file-browser/qml/MarkdownDocument.qml#L66) uses primary as of V3.3b. |
| Files and chooser | [ListPresentation.qml:254–257](../../../holonight-files/apps/files/qml/listing/ListPresentation.qml#L254) and [Chooser.qml:353–355](../../../xdg-desktop-portal-holonight/qml/Chooser.qml#L353) already separate selection and cursor. See [V3.3b](#v33-consumer-results) for drag feedback and retained distinctions. |
| Settings | Bluetooth selection resolved in [V3.2b](#v32-consumer-results). [NavPanel.qml:135–168](../../../holonight-settings/apps/settings/qml/NavPanel.qml#L135) supports the cursor on checked rows as of V3.1. Verify scheme previews and wallpaper grids separately. |
| Greeter | Selector and authentication findings resolved in [V3.3a](#v33-consumer-results). |

Verify authentication actions follow accent and both dropdowns retain choices.
Check Bluetooth expansion separately from hover and cursor. Move sidebar focus
without losing date or tab identity. Confirm File Browser links track accent
and selected details stay readable in Files and the chooser. Check a ring on
checked Settings rows and independent Greeter status and session selection.

## P2 — Remaining checks after V3

- **Shell** should classify the 226 named-hue references found in production QML, including 112 cyan, 67 blue, 46 violet and one yellow. Start with [launcher](../../../holonight-shell/apps/shell/qml/Launcher/Launcher.qml#L200), network, workspace, taskbar, tray and notification surfaces.
- **Package Manager and AI** should review custom list content and explicit selection styles, particularly [PackageTableRow.qml](../../../holonight-pkg-manager/qml/packages/PackageTableRow.qml#L36) and [ProviderListDelegate.qml](../../../holonight-ai/qml/workspace/ProviderListDelegate.qml#L23). V3.1 covers the selected foregrounds on these two rows.
- **Screenshot** should investigate [RegionPreview.qml:48–323](../../../holonight-screenshot/src/capture/RegionPreview.qml#L48), [Launcher.qml:68](../../../holonight-screenshot/apps/screenshot/Launcher.qml#L68) and [WindowPicker.qml:155–158](../../../holonight-screenshot/apps/screenshot/WindowPicker.qml#L155). Distinguish functional chrome from annotation colors and captured content. Follow its [AI-DLC workflow](../../../holonight-screenshot/docs/aidlc/README.md).
- **Viewer** should verify [thumbnail selection](../../../holonight-viewer/apps/viewer/qml/grid/ThumbnailCell.qml) and [ImageInformationPopup.qml:172](../../../holonight-viewer/apps/viewer/qml/information/ImageInformationPopup.qml#L172) against the shared focus contract.
- **Appearance integrations** should verify semantic exports, generated KDE schemes, icon recoloring, [GTK projections](../../../holonight-appearance-adapters/src/gtk_palette_common.cpp) and [labwc behavior](../../../holonight-appearance-adapters/src/labwc_theme.cpp) within their existing supported capabilities.

Classify every candidate as functional misuse, intentional identity, content/data color, provider definition or unresolved design question. Keep justified exceptions. Avoid mechanical replacements.

Qt, Config, Icons and Appearance Adapters share the projection review. Compare
exports with resolved roles and supported recoloring. Verify Shell interactions
against the matrix, both custom rows on solid fills during V2, unchanged capture
and annotation colors, and visible Viewer focus independent of thumbnail choice.
Review fixed Hyprlock and GRUB assets only within their offline capabilities.

## Future enforcement

Introduce separately reviewed checks in increasing order of confidence.

1. Validate required documentation references and link targets.
2. Add resolver invariants for accent-independent focus, synchronized derived roles and selected-text contrast.
3. Add rendered state regressions for shared controls and representative custom delegates.
4. Introduce a reporting-only audit for new hardcoded functional colors, direct named hues and suspicious focus/selection bindings.
5. Promote reliable checks to CI failures after classifying existing findings and documenting narrow exceptions.

Avoid blanket bans on named colors or simplistic checks that equate every `activeFocus`, `highlighted` or color literal with a defect.
