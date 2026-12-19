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
| V1 | holonight-qt | P0.1–3 and contrast | D2 | Pending | Planned | — | Resolver matrix |
| V2 | holonight-qt | P0.4–6 | V1 | Pending | Planned | — | Rendered states and P2 custom rows |
| V3 | P1 owners and Qt | P1 and P0.7 | V2 | Pending | Planned | — | Consumer scenarios and Widget review |
| V4 | P2 owners | Remaining surfaces and audits | V3 | Pending | Planned | — | Integration matrix |
| I-001 | Umbrella | Verify published revisions | V1–V4 | — | Planned | — | Record date, commands and results before integration |

D1 and D2 are published on main. Documentation review
covered all 16 components, local source targets and standalone URL paths
against the umbrella main branch layout. Whitespace
checks passed across the umbrella and components. Split visual milestones by repository as designs land.
All visual findings below await verification against the [coverage matrix](README.md).

## P0 — Qt foundations

P0.1–3 depend on D2. Verify accent changes leave scheme focus intact, refresh
all derived pairs and respect explicit palette groups and alpha. P0.4–6 depend
on V1. Render each combined state, cancel dropdown navigation and check a
single unclipped ring on composites. Gate P0.7 on V2 and Dolphin and third-party
review, including existing quiet-selection expectations.

| Priority | Finding and evidence | Remediation |
|---|---|---|
| P0.1 | [themeresolver.cpp:475–532](../../../holonight-qt/src/theme/themeresolver.cpp#L475) overwrites `borderFocus` and `focusRing` with the selected accent, including a translucent focus ring. | Preserve scheme-defined focus roles across accent changes. Update resolver tests that currently require this coupling. |
| P0.2 | [palette.cpp:12–18](../../../holonight-qt/palette/palette.cpp#L12) derives selection surfaces and indicators before accent resolution. The resolver subsequently refreshes only some dependent roles. | Recompute accent-dependent semantic roles consistently, including readable foregrounds. |
| P0.3 | [controlpalette.cpp:127–140](../../../holonight-qt/qml/controlpalette.cpp#L127) maps focus to overridden `QPalette::Highlight`. | Separate focus resolution from selection overrides while preserving legitimate palette customization. |
| P0.4 | [HnSelectableDelegate.qml:21–92](../../../holonight-qt/qml/controls/HnSelectableDelegate.qml#L21) combines current-item selection, quiet overlays and focus outlines. Pressing hides the selection overlay. | Separate committed selection, cursor and feedback layers. Update list/navigation foregrounds and preserve card/grid behavior. |
| P0.5 | [ComboBox.qml:169–219](../../../holonight-qt/qml/ComboBox.qml#L169) and [HnIconComboBox.qml:176–286](../../../holonight-qt/qml/controls/HnIconComboBox.qml#L176) paint transient highlights as selection. | Bind committed rendering to `currentIndex`, navigation to `highlightedIndex`, and preserve selection during hover, movement and cancellation. |
| P0.6 | [TextField.qml:73–78](../../../holonight-qt/qml/TextField.qml#L73), related inputs and [HnChoiceCard.qml:74–78](../../../holonight-qt/qml/controls/HnChoiceCard.qml#L74) use competing focus and validation/selection borders. [HnBreadcrumbBar.qml:138–139](../../../holonight-qt/qml/controls/HnBreadcrumbBar.qml#L138) uses palette highlight for focus. | Normalize independent focus rendering across buttons, inputs, choices, breadcrumbs and composites. |
| P0.7 | [holonightstyle.cpp:363–368](../../../holonight-qt/src/style/holonightstyle.cpp#L363) and [item rendering](../../../holonight-qt/src/style/holonightstyle.cpp#L976) deliberately implement quiet Widget selection. | Include Widgets in the target contract. Conduct a separate compatibility review covering Dolphin and third-party applications before altering rendering. |

**Contrast finding.** A static calculation using the checked-in foreground and accent values identified 15 of 80 scheme/accent combinations below 4.5:1, including HoloNight Light with cyan at approximately 2.77:1 and Latte with yellow at 2.62:1. Confirm these through resolver-level tests before implementation.

Reuse `borderFocus`, `focusRing`, `HnMetrics.focusBorderWidth`, `HnSurfaceFrame`, `HnButtonSurface`, `HnInputInteraction`, `HnNavigation`, `NavigationCursor`, `keyboardCursor` and `currentItemSelects`.

`HnInputInteraction` currently provides hover suppression and pointer movement observation. It is insufficient by itself to establish every keyboard-focus condition. Evaluate additions against actual uncovered cases during the Qt design work. Introduce no new public abstraction in the documentation iteration.

The [Qt proposal](../../../holonight-qt/docs/sdd/selection-color-consistency/TASKS.md)
also reports static Dark/Light selection ratios of 7.37/4.15 and negative and
visited pairs near 1.01. In V1 test normal, selected, inactive and disabled
groups, including positive, neutral, negative and visited content. Require
4.5:1 for normal selected text, non-color status cues and documented exceptions.
Retire the Light deviation only after verification. In V4 compare generated KDE
files and effective Plasma palettes after user accent overrides and tinting.
Check independent Accent, Highlight, focus and hover.

## P1 — Consumer checks after V2

| Area | Concrete findings |
|---|---|
| Authentication | [AuthenticationDialog.qml:43–44](../../../holonight-shell/qml/Authentication/AuthenticationDialog.qml#L43) and [407–410](../../../holonight-shell/qml/Authentication/AuthenticationDialog.qml#L407) override highlights and primary actions with cyan. [AuthenticationPrompt.qml:52–98](../../../holonight-shell/qml/Authentication/AuthenticationPrompt.qml#L52) and [IdentitySelector.qml:58–111](../../../holonight-shell/qml/Authentication/IdentitySelector.qml#L58) implement custom focus and dropdown behavior. Cover Askpass and Polkit together. |
| Bluetooth | [BluetoothDeviceRow.qml:54–56](../../../holonight-shell/apps/shell/qml/Popups/Bluetooth/BluetoothDeviceRow.qml#L54) uses fixed blue for hover, expansion and keyboard cursor. Preserve existing navigation and nested-control routing. |
| Sidebar | [SidebarCalendarGrid.qml:181–185](../../../holonight-shell/apps/shell/qml/RightSidebar/Tabs/Calendar/SidebarCalendarGrid.qml#L181), [SidebarTabButton.qml:31](../../../holonight-shell/apps/shell/qml/RightSidebar/SidebarTabButton.qml#L31) and [SidebarFooter.qml:36](../../../holonight-shell/apps/shell/qml/RightSidebar/SidebarFooter.qml#L36) conflate focus with selection. Preserve independent today, event and active-tab indicators. |
| File Browser | [DirectoryListing.qml:50](../../../holonight-file-browser/qml/DirectoryListing.qml#L50) treats the current item as selected. [DetailedListRow.qml:89](../../../holonight-file-browser/qml/DetailedListRow.qml#L89) supplies custom foregrounds. [MarkdownDocument.qml:66](../../../holonight-file-browser/qml/MarkdownDocument.qml#L66) uses fixed blue links. |
| Files and chooser | [ListPresentation.qml:254–257](../../../holonight-files/apps/files/qml/listing/ListPresentation.qml#L254) and [Chooser.qml:353–355](../../../xdg-desktop-portal-holonight/qml/Chooser.qml#L353) already separate selection and cursor. Preserve that behavior and adapt custom content, search matches, icons and drag feedback. |
| Settings | [BluetoothDeviceList.qml:114–119](../../../holonight-settings/apps/settings/qml/BluetoothDeviceList.qml#L114) uses focus color for selection. [NavPanel.qml:135–168](../../../holonight-settings/apps/settings/qml/NavPanel.qml#L135) suppresses keyboard cursor on checked rows. Verify scheme previews and wallpaper grids separately. |
| Greeter | Promote from the general application backlog. [LoginPanel.qml:140](../../../holonight-greeter/qml/LoginPanel.qml#L140) uses transient dropdown highlighting and [line 493](../../../holonight-greeter/qml/LoginPanel.qml#L493) contains fixed status colors. Preserve password handling and greeter-specific appearance boundaries. |

Verify authentication actions follow accent and both dropdowns retain choices.
Check Bluetooth expansion separately from hover and cursor. Move sidebar focus
without losing date or tab identity. Confirm File Browser links track accent
and selected details stay readable in Files and the chooser. Check a ring on
checked Settings rows and independent Greeter status and session selection.

## P2 — Remaining checks after V3

- **Shell** should classify the 226 named-hue references found in production QML, including 112 cyan, 67 blue, 46 violet and one yellow. Start with [launcher](../../../holonight-shell/apps/shell/qml/Launcher/Launcher.qml#L200), network, workspace, taskbar, tray and notification surfaces.
- **Package Manager and AI** should review custom list content and explicit selection styles, particularly [PackageTableRow.qml](../../../holonight-pkg-manager/qml/packages/PackageTableRow.qml#L36) and [ProviderListDelegate.qml](../../../holonight-ai/qml/workspace/ProviderListDelegate.qml#L23). Include their selected foreground compatibility in the P0 regression review.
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
