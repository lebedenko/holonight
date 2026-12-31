# Backlog

## Window capture saves a black 1 × 1 image for the Open With dialog

**Open · Unscheduled · 2026-12-31**

Owner [holonight-wm](../holonight-wm/docs/window-capture.md)

### Reported workflow

1. In Files, open a Markdown file that brings up **Open With**.
2. Leave the dialog open. In HoloNight Screenshot, choose **Window** and select
   **Open With** in the picker.
3. Inspect the capture in the annotation editor.

Expected the dialog at its full size. The editor showed a black square and
reported **1 × 1 px** while the dialog was still visible. Region capture
can capture the visible dialog as a workaround.

### Reproduction and diagnosis

In a private headless Wayland session with Pixman, a GTK test window titled
Files displayed a 360 × 240 window titled Open With. The picker selected the
correct handle in every run. Setting the dialog's transient parent to Files
was the only change between the two cases. The full Files and portal workflow
was reported by the user and remains to be verified directly.

| Screenshot 0.2.0 and compositor | Without parent | With parent |
| --- | --- | --- |
| Installed labwc 0.20.3, standard Wayland source | 360 × 240 PNG | `buffer_size(1, 1)`, opaque black PNG, exit 0 |
| HoloNight WM at `26b98ece`, custom window source | 360 × 240 PNG | `stopped()`, compositor stopped window capture, exit 1 |

The [portal can set a Wayland parent](../xdg-desktop-portal-holonight/src/wayland_parent.cpp#L123).
In [labwc's parent handler](../holonight-wm/src/xdg.c#L572), the dialog's
capture nodes move to the root parent's scene. The dialog keeps its own
selectable handle. The [standard source](../holonight-wm/src/server.c#L509)
reads the now-empty dialog scene. The [custom source](../holonight-wm/src/window-capture.c#L510)
rejects its empty bounds. [Screenshot chooses the source](../holonight-screenshot/src/capture/capture_session.cpp#L821)
according to the compositor's advertised protocols.

### Acceptance criteria

- Selecting a parented dialog captures its own pixels at the expected size
  through both capture protocols, including when another window covers it.
- Capturing the parent excludes the dialog's pixels. Verify both targets
  before and after changing or clearing the transient parent.
- Extend the [headless capture fixture](../holonight-wm/t/capture.py) with
  distinct parent and dialog content. Verify the original Files workflow
  on HoloNight Desktop with server decorations both off and on.
