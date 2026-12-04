# Icon root-index setup before the first bar buffer commit

GTK cache parsing and name-map construction were the largest costs in both workloads. They accounted for **9.00 ms of 13.10 ms** of root-index build time in replay and **19.00 ms of 28.03 ms** in the shell. Every shell launch built the same 16 full keys in two resolver instances, one in the platform theme and one in the Core QML plugin.

| Phase, ranked by median cost | Replay, ms | Shell before bar commit, ms |
| --- | ---: | ---: |
| GTK parsing and map construction | 9.00 | 19.00 |
| Path walking and watch registration | 2.83 | 5.90 |
| GTK cache reads | 0.72 | 1.63 |
| GTK cache freshness checks | 0.39 | 0.89 |
| Other root-index build work | 0.14 | 0.46 |
| Fallback enumeration | 0.00 | 0.00 |
| **Total root-index build time** | **13.10** | **28.03** |

Each entry is the median of per-process sums. The replay column uses 20 instrumented processes. The shell column uses three untraced launches. Phase medians are calculated independently. Other build work includes cache lookup, dependency allocation and bookkeeping, and cache insertion. Cache hits are timed separately in the raw records and summaries.

## Replay and profiling overhead

Twenty alternating baseline/profile pairs used fresh processes, an empty working directory, the exact saved theme chain, roots, fallback paths, sizes and DPRs, and the original two embedded resource objects. Selected paths matched for all 16 requests in all 40 processes, including six resource resolutions and the three repeated unresolved Bluetooth requests. Each instrumented replay made 131 root-index lookups, with 16 builds and 115 hits.

Median replay wall time inside the request loop was 21.59 ms for the baseline and 21.30 ms with profiling. The median paired difference was −0.38 ms, with a middle 50% range of −0.84 to +2.26 ms. The median difference was +1.01 ms when baseline ran first and −0.88 ms when the profile ran first. The order dependence and spread prevent isolating a small instrumentation cost from run-to-run variation. Record serialization and writes occurred after the replay timer stopped.

## Shell keys and syscall corroboration

Each launch used native Release shell `8e4fd61` with the matching diagnostic Qt plugins in nested Hyprland on one 1280×720 headless output at 60 Hz and scale 1. The cutoff was the first Wayland commit with a buffer attached to the bar surface. Resolver timers used the monotonic clock. The capture translated the Wayland log's realtime timestamp using a sampled clock offset. Plugins buffered records in memory and flushed on a delayed callback. The cutoff excluded 50 later lookups per launch.

| Resolver instance, identified by plugin | Lookups | Builds | Hits | Watch attempts during builds | Median build time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Platform theme | 50 | 16 | 34 | 887 | 13.87 ms |
| Core QML | 81 | 16 | 65 | 887 | 13.94 ms |

Within each launch, both instances built identical keys for the four themes `HoloNight-Dark`, `breeze-dark`, `breeze`, and `hicolor`, crossed with the four distinct roots: the isolated XDG data icon root, `/usr/local/share/icons`, `/usr/share/icons`, and `:/icons`. The full key preserves both `:/icons` entries in the ordered search-root list. Each instance built each key once. The four `/usr/share/icons` keys used fresh GTK caches in both instances. The other twelve keys per instance cached empty indexes after the root could not be resolved to a watched directory. No builds fell back to enumeration or returned an uncached result. The two Breeze themes account for most of the parsing cost.

The separate traced launch matched **all 1,774 root-build watch attempts** to `inotify_add_watch` calls inside their individual build intervals, out of 1,973 main-thread attempts before the bar commit. Those build intervals also contained 4,120 path status calls, including 1,798 following status calls on theme paths, eight GTK cache opens, 16 cache read calls, and zero `getdents64` calls. Traced durations were excluded from the timing summary.

## Recommended optimization

Share the immutable parsed GTK name map across resolver instances within the process. Reuse it only for the same installed cache file identity and revision after each resolver has validated freshness. Keep each resolver's directory watches and selection invalidation local. This targets the dominant phase in replay and the duplicate Breeze cache parsing seen before the shell bar commit. Its startup impact has yet to be measured.

## Evidence

The diagnostic run saved build identities, raw records, paired replay results,
plugin mappings, and syscall traces under
`build/icon-diagnostics/root-index-profile/`. The per-root breakdown is
`shell-by-root-and-instance.csv`, and the exact duplicated keys are in
`repeated-keys.json`. The production resolver and the **+16.7 ms** gate were
preserved.

[Installed icon lookup and popup timing](icon-diagnostics.md)
