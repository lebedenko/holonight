# M6 and M7 interactive workspace overview

The [overview](../../holonight-shell/docs/sdd/workspace-overview.md) adds
inspection, normal application actions and spatial placement on HoloNight
Desktop. The existing private mover gates the interactive UI. Stock labwc,
Sway and Hyprland keep their existing overview paths.

## Integration order

1. Build the [compositor](../../holonight-wm/docs/workspace-placement.md).
   Membership v5 extends v4 layout batches and v3 observations. The XML
   copies in the compositor and System Services must match.
2. Install [System Services](../../holonight-system-services/README.md#optional-workspace-placement)
   into a development prefix. Placement is an optional interface separate
   from ordinary inventory. Integration ABI remains 5.0.
3. Build Shell and plugins against the prefix. Invert the M5 normalized
   desktop transform using the full logical bounds, including negative
   origins. Resolve the monitor before clamping. Only release submits
   coordinates. Wait for completion and confirmed membership.

## Acceptance

Run provider and installed-consumer tests, Shell presentation and Quick tests,
lint, metadata and architecture checks. Run `scripts/wm.sh smoke` with wtype
and wlr-randr to compare stock and private sessions. Stage System Services,
Shell and WM together under a disposable installer root. Inspect both schemes
and verify capture reuse across output changes.

Check unequal monitors and hot unplug
during drag, overlapping terminals, unsaved application prompts, fixed
position rules and input accessibility. Check stock labwc before and after
HoloNight Desktop.

## Local verification

The provider and installed-consumer checks passed, along with the Shell
presentation tests, 28 overview Quick cases at fractional scale and the
compiled Quick harness. The stock and private comparison covered versions
1–5, four placement combinations, managed window transfers, stale requests,
capture limits and output changes. Nested dark and light sessions confirmed
a thumbnail drag through the v5 completion event.

The disposable installation retained two sessions across an output resize
and 40 inspection changes. A modified test document received minimize,
restore and normal close, presented its save prompt and stayed open.
Headless Sway passed. Hyprland coverage included provider tests, the QML
integration check and live monitor discovery.

## Physical acceptance

All M6 and M7 checks passed with two monitors. The
[monitor configuration follow-up](holonight-desktop.md#follow-up-for-monitor-configuration)
tracks automatic display placement separately.
