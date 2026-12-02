# HoloNight Shell profiling

Run the sampler from the umbrella checkout as the desktop user. It defaults to
30 minutes at 10-second intervals and prints the path of the private JSONL file.
To specify a path, pass `--output` with a new filename. For a manually launched
shell, pass `--shell-pid PID`. For an optional compositor comparison, pass
`--compositor-pid PID`.

```sh
scripts/profile-shell.py --compositor-pid "$(pgrep -n -x Hyprland)"
```

The capture includes raw process and thread CPU ticks, context switches, process
PSS and disk I/O, cgroup v2 memory, and DRM engine time and residency. Process
context switches come from the main thread's Linux status counters. Each record
also includes interval deltas for cumulative counters, matched by process start
time and thread identity. CPU percent of one logical core is
`100 × (user_ticks + system_ticks) / clock_ticks_per_second / elapsed_interval`.
For one DRM engine, divide its delta in nanoseconds by the elapsed interval in
nanoseconds and multiply by 100. For an engine group, also divide by its
reported capacity. Combine only observations for the same engine and device, and account for any shared clients across processes. JSON `null`
marks unavailable counters and deltas. The capture ends if the shell disappears
or is replaced. [Linux DRM client statistics](https://www.kernel.org/doc/html/latest/gpu/drm-usage-stats.html)

## Frame submissions

The shell reads `HOLONIGHT_SHELL_PROFILE_SECONDS` once at startup. Set a positive
integer in a user service drop-in and restart the shell to begin a capture. Use
`HOLONIGHT_LOG_LEVEL=info` to include the reports in the journal.

```ini
[Service]
Environment=HOLONIGHT_SHELL_PROFILE_SECONDS=1900
Environment=HOLONIGHT_LOG_LEVEL=info
```

```sh
systemctl --user daemon-reload
systemctl --user restart holonight-shell.service
journalctl --user -u holonight-shell.service -b -g 'Shell frame profile'
```

The journal logs cumulative Qt frame submissions for each bar, background, and
desktop widget every 10 seconds and at the deadline. Use the surface ID to
match records across intervals and the output name to identify the monitor.
A recreated surface gets a new ID. Take differences of cumulative totals for
frame rates. Remove the profiling drop-in when finished to avoid enabling
another capture on the next restart. [Qt Quick window documentation](https://doc.qt.io/qt-6/qquickwindow.html#frameSwapped)

Capture normal use and idle with the same resolution, scale, refresh rate, and
shell configuration. Exclude startup from the steady-state comparison. Compare
per-surface submission rates alongside shell and compositor CPU and DRM engine
deltas. Capture before and after opening and closing a surface to compare
retained PSS and GPU residency.

## Symbols and userspace stacks

```sh
./scripts/install.sh holonight-shell --profile-shell
```

This stages an optimized Release build with DWARF for the shell and its main
internal targets. If interrupted, resume with `./scripts/install.sh --resume`
and the original root. The saved build options and payload carry the symbol
setting. A fresh install without the flag restores the regular Release build.
Frame collection is controlled independently by the service environment.

With the live shell PID, a short userspace-only capture uses a 64-page perf
buffer. Keep the recording private.

```sh
(
  umask 077
  shell_pid=$(systemctl --user show holonight-shell.service -p MainPID --value)
  perf record -e cycles:u --call-graph dwarf --user-callchains -m 64 \
    -p "$shell_pid" -o shell-perf.data -- sleep 15
)
perf report -i shell-perf.data
```

[Linux perf record documentation](https://github.com/torvalds/linux/blob/master/tools/perf/Documentation/perf-record.txt)
