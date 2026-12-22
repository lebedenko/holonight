# M2 workspace membership

[Desktop roadmap](holonight-desktop.md) · [server contract](../../holonight-wm/protocols/holonight-workspace-membership-v1.xml) · [provider](../../holonight-system-services/src/compositor/LabwcBackend.cpp) · [presentation](../../holonight-shell/libs/holonight-compositor/src/WorkspacePresentation.cpp)

The private labwc 0.20.3 fork assigns never-reused IDs during a display lifetime.
The read-only v1 manager observes a client's exact foreign handle. Each observation
sends a complete assignment followed by done, initially and on native changes.
Closed is terminal. Destroying either client object requires no acknowledgement.
Sandbox access follows the compositor allow list.

System Services joins committed assignments to ext-workspace IDs. Pinned windows
contribute no occupancy. Unmatched IDs or pending observations invalidate counts
and empty indicators until resolved. Without the manager, retain the global
inventory. Output occupancy stays independent. Shell uses the existing optional
fields and exact activation IDs, leaving taskbar inventory and widgets alone.

Build the fork, install the provider to a development prefix, then build Shell
against that package. Compare both executables with scripts/wm.sh smoke, including
XML parity, late discovery, window lifecycle and keyboard activation. Stage the
three host builds before coordinated installation. Require the roadmap's three
physical logins for sign-off.

## Local verification

Use wtype (or point WTYPE_DIR at its directory), grim and wlr-randr for the
keyboard, screenshot and scale checks. The comparison uses system labwc with
one output and the private build with two connected outputs. The separate Shell
hot-unplug smoke exercises screen teardown. During M2 testing the installed
WaylandLayerSurfaceBackend threw std::bad_function_call when an output was
destroyed with the window switcher open. Track that shared Qt issue separately.

The physical sequence must also verify native Alt+Tab, taskbar inventory across
workspaces, unchanged widget visibility, appearance inheritance, Settings live
reload and absence of stale membership after returning to standard labwc.
