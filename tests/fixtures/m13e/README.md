# M13e guest launch probes

Use a fresh, offline KVM guest for each run. The full probe interrupts
and masks the **guest** app daemon, restarts a guest Shell and shuts down
the graphical session. Never run it in a persistent session. The physical
[comparison](../../../docs/sdd/ecosystem-performance.md#m13e-managed-launcher-evaluation)
runs separately and has no shutdown operation.

The reference VM used 4 vCPUs, 2 GiB RAM, a temporary root, read-only
host `/usr` over virtio-9p, no host home or runtime mounts, and a dedicated
systemd user manager and bus for UID 1000. Use matching installed packages.
Boot with `m13e.guest=cold` for timing or `m13e.guest=full` for contracts.
Add `daemonfirst` to the kernel command line on odd cold runs.

1. Copy `cold.py`, `check.py`, `probe` and `term` into guest `/opt` with
   the six helpers from `build/m13e/shell` named `holonight-shortcut`,
   `daemon`, `native` and their `-action` variants. Add an executable
   `/opt/bad` containing only `#!/missing` to exercise failed exec.
2. In a fresh guest login as test with home `/home/test`, start a UWSM
   labwc session with WLR_BACKENDS=headless, WLR_RENDERER=pixman and
   `uwsm finalize` in labwc autostart. Wait for graphical-session.target.
   Use the manager's WAYLAND_DISPLAY and set XDG_CURRENT_DESKTOP=labwc
   in the calling process to distinguish it from labwc:wlroots in the
   manager. Use the guest bus at `unix:path=/run/user/1000/bus`.
3. From the guest home run `python3 -u /opt/cold.py`. Capture the JSON
   following each `COLD ` prefix. For a full run, follow with
   `python3 -u /opt/check.py`. Capture the JSON following each `CHECK `
   prefix in order, one record per line. Keep full runs out of cold stats.
4. Run `python3 tests/fixtures/m13e/verify.py build/m13e/guest.jsonl`
   offline on the CHECK records. Use normal Python with assertions enabled.
   Missing observations or lifecycle failures abort verification.
   Contract differences print by backend and case and return nonzero.
   The original and repeat runs each reported 22 differences.
