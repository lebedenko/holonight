# M13b · Screenshot capture

**Complete · 2026-12-28.** The user manually verified the decorated
window border fix and reported no further issues. The [native follow-up](#native-follow-up)
tracks additional coverage separately from milestone acceptance.

Build the [Desktop provider](../../holonight-wm/docs/window-capture.md)
and [Screenshot consumer](../../holonight-screenshot/docs/capture.md)
independently. Compare vendored protocol XML, then stage Screenshot and
build the portal against its exported target. Keep portal v3 consent,
review and PickColor unchanged. No deployment is required.

## Contract

Desktop advertises two independently privileged v1 source managers. Both
return ext image sources and use standard image-copy delivery. Per-source
options avoid sharing pointer or decoration policy between requests.
Window works from the view's isolated scene. Desktop snapshots precede
software cursor composition. Keep standard globals for other clients.
The desktop source was added after repeated captures exposed a pointer
in output buffers requested without cursors.

The launcher remembers server decorations separately, initially off.
Window and CLI-only Active Window accept `--include-decorations`.
At timer expiry pair one activated wlr handle with its committed membership
capture identifier and one live ext handle. Reject ambiguous or closed
targets. Keep the existing target names, Hyprland and Sway lookups and
frozen Region workflow. Stock labwc has no verified focus mapping.

## Isolated results · 2026-12-28

Compared decoded pixels on a private GTK target. The baseline used
f4fc839f and 438e34c7, grim 1.5.0 and wlroots 0.20.3. Capture without,
with and then again without the cursor. Compare with direct grim, then
move the cursor and repeat. Test Area using the same desktop rectangle.
The table describes Screenshot with the candidate providers.

| Session | Screen and Region | Window | Active Window | Optional SSD |
| --- | --- | --- | --- | --- |
| Desktop | Both policies passed | Both passed under overlap | Both passed | Passed |
| Hyprland 0.57.2 | Software pointer in both | Both passed after settling | Both passed | Unavailable |
| Sway 1.12 | Pointer persisted after inclusion | Pointer absent in both | Pointer absent in both | Unavailable |
| Stock labwc 0.20.3 | Pointer persisted after inclusion | Pointer absent in both | Unavailable | Unavailable |

Direct grim reproduced the output issue on each third-party session and
the original Desktop. On wlroots the ext image-copy trace requested zero
cursor flags on exclusion. The first two exclusions were clean before
inclusion. Direct grim -T ignored cursor inclusion on all three wlroots
sessions. The standard Desktop sources retain those limitations. On nested
Hyprland, moving the software pointer between (420,350) and (540,350)
changed the same pointer rectangle in both output policies. One immediate
picker capture was rejected during tiling. A 400 ms delay passed both.
No system compositor was modified.

[Desktop pixel fixture](../../holonight-wm/t/capture.py) passed on Pixman
and GLES2 at 100, 125, 150, 175 and 200 percent. A known 13 × 17 cursor
with hotspot (4,5) verified clipping, movement, hiding, titlebar offsets
and concurrent opposite policies. A covering yellow GTK window was absent
from the selected blue target. A rotated negative-origin output at 150%
beside a 125% output produced a 1638 × 1008 canvas. The region crop retained
the acquisition-time pointer after moving it for selection. GTK CSD stayed
pixel-identical. Maximized and fullscreen output followed live SSD geometry.

Separate Desktop checks covered Dark to Light reload, a denied locked
snapshot and recovery after unlock. Decorated and plain dimensions were
462 × 347 and 460 × 311 for Qt, 802 × 636 and 800 × 600 for Ghostty, and
303 × 177 and 301 × 141 for XWayland GTK. Google Chrome with GPU disabled
and a temporary profile returned 1050 × 700 for both options. An earlier
browser launch had no verified focus at two seconds. The repeat waited
five seconds. Chromium itself was unavailable.

The staged static library linked into the actual portal backend. Its
private-bus Screenshot suite passed, including permission, cancellation
and PickColor cases. A disposable broker sent an authorized v3 Desktop
request. Exported pixels equaled the excluded Screen reference on Desktop.
Stock labwc and Sway exports matched direct grim's clean reference after
the picker runs. That comparison does not guarantee future exclusion on
those sessions. No live portal routing or consent settings changed.

## Decorated window border correction · 2026-12-28

The reported PNG had opaque `#4576BA` sides at rows 8–34 and `#5EA2FF`
below. The new test failed on the original compositor at 125% on Pixman.
Pixel (0, 8) was RGBA (93, 158, 248, 113), compared with (94, 162, 255,
255) on the content edge. Output-dependent sampling affected alpha too.

Isolated captures now render the two theme corners at logical resolution
and compute border sampling in capture coordinates. The live scene keeps
its output alignment. Concurrent tests also exposed a teardown crash on
both renderers. Finalizing a released source now waits for wlroots to
detach the last session from its destroy signal. Both renderers passed
20 rounds of six concurrent captures each with isolated process groups.

The three Meson tests passed. Pixman and GLES2 covered Dark and Light at
100%, 125%, 150%, 175% and 200%, with two active positions and a covered
inactive target. The straight edges stayed one pixel wide and the arcs
matched the 100% RGBA references. A separate 903 × 1114 GTK capture with
the installed HoloNight theme at 125% had opaque `#5EA2FF` on both sides
from row 8 through row 1113 on both renderers. Inspection at 12× showed
antialiased arcs, transparent exterior pixels and no seam at row 35.

## Capture cost

Nine 1280 × 720 Screen-to-PNG launches on the same headless Pixman setup,
median GNU time wall / user / system seconds and maximum RSS in KiB per
launch. Timings have 10 ms resolution and include helper processes.

| Build | Wall | User | System | RSS |
| --- | ---: | ---: | ---: | ---: |
| Baseline | 0.07 | 0.05 | 0.01 | 56884 |
| Staged | 0.05 | 0.04 | 0.00 | 57024 |

A first implementation reached about 60600 KiB. Moving the owned image
into the frozen frame and attaching mapping after validation removed a
redundant raster copy. Compositor RSS stayed at 78004 KiB after 1, 10,
30 and 60 successive decorated cursor captures in a separate run.

## Native follow-up

Start on the laptop panel with Desktop,
then Hyprland, Sway and stock labwc. Compare hardware and forced software
cursors, both portal Desktop and Area permission and cancellation flows,
export and PickColor manually. Repeat across physical mixed-DPI monitors
when available. Check postprocessing and app-specific rendering on native
outputs. The headless suite cannot qualify hardware cursor planes.
