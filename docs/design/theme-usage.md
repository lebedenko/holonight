# HoloNight theme usage

This is the design contract for HoloNight surfaces, including Quick and Widgets.
**MUST** is required for acceptance, **SHOULD** allows a documented reason to
depart, and **MAY** denotes an option. The [migration ledger](../initiatives/theme-usage/TASKS.md)
tracks gaps. Some controls still use quiet selection or draw focus with the
accent. Verify rendered states when migrating consumers.

## Choosing roles

- Prefer standard styled controls and shared composites. Authors SHOULD use the
  [control guide](../../holonight-qt/docs/shared-controls-usage-guide.md) before
  painting custom content. Keep [typography](../../holonight-qt/docs/typography.md)
  and [file UI](../../holonight-qt/docs/shared-file-ui-controls.md) conventions.
- Functional colors MUST come from the most specific semantic role. Components
  MUST avoid literals, deprecated aliases and local hue, alpha or brightness
  calculations where roles exist. Providers define values at the theme boundary.
  Named hues MAY express an intentional identity, artwork, syntax, data samples
  or a documented distinction. Equal values in one scheme do not imply equal roles.
- Surfaces SHOULD progress from background to surface, elevated cards and raised
  controls or popups. Built-in Qt schemes MUST preserve the direction of
  elevation with each step spanning 1.4–4.3 OKLab lightness points on a
  0–100 scale. The largest step MUST be at most 1.5 times the smallest.
  Keep hover, selection and workspace cues independent of elevation.
  Composite translucent layers over the existing surface.
  Use normal and secondary text for essential content, muted for lower emphasis
  and disabled roles for unavailable content. Preserve inverse pairs.
- Primary actions, committed row selections, links and other accent interactions
  MUST follow the resolved system accent. Blue is the default accent in
  HoloNight Dark and Light. Other schemes own their defaults. Pair filled
  surfaces with matching foregrounds throughout, including glyphs, metadata,
  search matches and nested delegate content. Normal selected text MUST reach
  **4.5:1** against the effective fill in every built-in scheme and accent,
  including hover and press.
- Errors, warnings and successes MUST retain their meaning with a label, symbol
  or other non-color cue. Use matching on-fill roles on status fills. Preserve
  workspace activity and urgency cues and normal versus bright terminal colors.
- Follow [live appearance](../initiatives/live-appearance/DESIGN.md). Bindings
  MUST update existing windows and open popups without resetting selection,
  cursor or scroll. Preserve supported runtime style choices including Fusion.
  Explicit control palette roles take precedence over inherited application
  roles, then theme defaults. Respect color group and exact alpha, including
  transparent overrides. Keep Accent distinct from Highlight and pair Highlight
  with HighlightedText. Test overrides separately from built-in contrast.

## Regular applications

These requirements cover internal applications, standard Qt Quick Controls
and style-owned Qt 6 Widgets, including third-party applications. Use one
resolved system accent for ordinary interactions, actions, links and committed
choices. Reserve named families for documented semantics, artwork and content.

Primary and neutral buttons MUST derive feedback from their own resting fill.
Preserve hue and retain chroma within gamut. Target +2–3 OKLCH lightness points
for hover and −4–6 for press on a 0–100 scale. Reduce or reverse the change
when needed for contrast. Keep both states distinct and press more pronounced.

Follow the Files Places example. Committed list, navigation and dropdown rows
MUST use a continuous solid accent fill with the same theme control corners,
without decorative leading stripes or selection outlines. Keep the keyboard
ring independent. Cards, thumbnails, tabs and grids keep their own selection cues.
Hover and press modify the selected treatment without removing it. Disabled
styling takes precedence while the model retains its choice.

![Dark and light target rows, including a selected Documents row and a separate keyboard cursor on Downloads](theme-states.svg)

These illustrations show target layers with illustrative contrast-safe pairs.
The matrix specifies required behavior. Independent means show the ring only
when keyboard indication also applies.

| State | Surface | Foreground | Focus indication |
|---|---|---|---|
| Rest | Normal surface | Normal | None |
| Hover | Semantic hover | Normal | Independent |
| Pressed | Pressed treatment | Matching | Preserve if present |
| Selected | Solid accent | On-accent | None |
| Selected + hover | Accent with hover feedback | Matching on-accent | Independent |
| Selected + pressed | Accent with press feedback | Matching on-accent | Independent |
| Keyboard focus | Unchanged | Unchanged | Dedicated ring |
| Selected + keyboard focus | Solid accent | On-accent | Ring with contrasting edge |
| Invalid + keyboard focus | Keep error border | Readable error cue | Separate ring |
| Disabled | Disabled treatment | Disabled | None |

## Specialized desktop surfaces

Shell, topbar, popups, sidebar, launcher and greeter MUST use theme surfaces,
typography, colors and metrics, meet accessibility requirements and follow
supported live appearance updates. They MAY compose specialized controls
and multiple accent families. Document the meaning of each recurring accent
and share repeated patterns within the owning repository. Use regular application
styling wherever a specialized treatment serves no purpose.

For example, [shell current devices](../../holonight-shell/docs/sdd/current-device-rows/DESIGN.md)
use tint and a marker so signal quality and audio controls retain their own
meaning. The keyboard target can move without changing the current device.

## Keyboard interaction

Committed selection is the accepted value or set. The navigation cursor is the
candidate for the next action. Active focus routes key events. Visual focus
signals the keyboard target. Hover identifies the pointer target. Moving a
cursor MUST leave the choice intact until application policy commits it.
In a combo, distinguish `currentIndex` from `highlightedIndex`. Cancellation
keeps the original value. Pointer activation or hover alone MUST NOT force a ring.

Tab, Backtab, arrows and configured Vim movement MUST give equivalent target
feedback. Follow [shared keyboard navigation](../shared-keyboard-navigation.md),
[directional panel focus](../directional-panel-focus.md) and
[Qt navigation](../../holonight-qt/docs/navigation.md). Preserve editing keys,
modal boundaries and application activation policy.

Show one ring per active composite target. It MUST follow the component shape
and shared focus width, stay unclipped and cause no layout shift. Use theme
focus roles, cyan by default, retaining scheme-specific identities across
accent changes. Add a contrasting edge where needed, especially on selection.
Status, validation, selection and focus MUST remain distinguishable together.

## QML examples

Each pair shows incorrect then correct usage. Fragments assume Qt Quick,
Qt Quick Controls, Holonight.Core and Holonight.Controls. Use shared controls first.

```qml
// Incorrect primary action
Button { text: qsTr("Save"); background: Rectangle { color: HoloniightPalette.accentBlue } }
// Correct
Button { text: qsTr("Save"); highlighted: true }

// Incorrect selection when currentIndex is only a cursor
HnListDelegate { highlighted: ListView.isCurrentItem }
// Correct with model-owned committed and keyboard-target flags
HnListDelegate {
    currentItemSelects: false
    checked: model.committed
    keyboardCursor: model.keyboardTarget
}

// Incorrect icon on a primary button
Button { highlighted: true; icon.source: actionIcon; icon.color: HoloniightPalette.textPrimary }
// Correct, inherit the styled foreground
Button { highlighted: true; icon.source: actionIcon }
```

For custom painting these fragments show individual layers under theme defaults.
The owner supplies state and geometry. Use the effective palette pair where overridden.

```qml
// Incorrect custom delegate, fixed hue and unpaired metadata
Rectangle {
    color: HoloniightPalette.accentBlue
    Text { text: row.details; color: HoloniightPalette.textSecondary }
}
// Correct committed selection and matching content
Rectangle {
    color: row.selected ? HoloniightPalette.primary : HoloniightPalette.surface
    Text {
        text: row.details
        color: row.selected ? HoloniightPalette.onPrimary : HoloniightPalette.textPrimary
    }
}

// Incorrect keyboard focus
Rectangle { visible: field.activeFocus; border.color: field.palette.highlight }
// Correct separate overlay on a control with no built-in ring
HnSurfaceFrame {
    anchors.fill: parent
    surfaceRole: HnSurfaceRole.Control
    visible: field.visualFocus
    fillColor: "transparent"
    borderColor: HoloniightPalette.borderFocus
    borderWidth: HnMetrics.focusBorderWidth
}

// Incorrect status
Text { text: qsTr("Low battery"); color: HoloniightPalette.accentYellow }
// Correct
Text { text: qsTr("Low battery"); color: HoloniightPalette.warning }

// Incorrect live appearance
Rectangle { Component.onCompleted: color = HoloniightPalette.surface }
// Correct
Rectangle { color: HoloniightPalette.surface }
```

## Acceptance

Review each matrix row with pointer and keyboard. Move the cursor away from
selection, then return, activate and cancel. Check selected content contrast,
disabled selection and focused errors. Switch scheme and accent in place and
inspect ring edges at fractional scales. Use the [integration coverage](../initiatives/theme-usage/README.md)
for implementation reviews and [Qt tokens](../../holonight-qt/docs/theme-tokens.md)
for definitions and mappings.
