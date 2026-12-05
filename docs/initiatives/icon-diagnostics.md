# Installed icon lookup and popup timing

The shell trace is a workload sample for desktop-wide coverage work. Configure
`HOLONIGHT_ICON_TRACE` on the installed shell user service and keep the output in
an ignored build directory for later analysis. Artwork and aliases are tracked
by the desktop-wide icon theme project.

Install the Qt provider into a development prefix before building the shell
against its exported targets. The popup consumer opts Audio and Network into
deferred icon loading. The shell's existing `HOLONIGHT_STATUS_POPUP_TRACE=1`
diagnostics include pending, ready and failed deferred images alongside frame swaps.

Compare indexed selection to the original resolver using the same installed artwork
and request list. In nested Hyprland, measure the first nonempty Wayland buffer,
the first accepted Audio slider input and the first frame with completed icon requests
independently. Use a disposable appearance configuration for theme and scale tests.

[Qt icon lookup design](../../holonight-qt/docs/sdd/icon-lookup/README.md)

## Direct GTK bucket lookup

The local candidate uses GTK's name hash to query the owned cache bytes for
one icon at a time. The baseline and candidate use HoloNight Qt revision
`2ec5628`, system Qt 6.12.1, and the same native Release options. The shell
comparison uses one native Release shell at `8e4fd61` with both staged Qt
prefixes. The harness uses private configuration and a private D-Bus session,
with the desktop icon roots mounted read-only. Replay preserves the desktop's
ordered search roots and fallback paths. Nested Hyprland prepends the isolated
data directory to that order. [GTK hash lookup](https://raw.githubusercontent.com/GNOME/gtk/gtk-3-24/gtk/gtkiconcache.c#L201-L269)

`folder-blue` resolved from the user-installed Papirus-Dark theme. The
variants selected identical paths and misses for the 29 saved shell requests,
16 saved startup requests, and 1,572 broad requests. Four broad requests
missed, and 520 selected user-installed Papirus artwork. The 19 focused tests,
the main native Qt suite, and the staged package test passed. The package test
masked the host copy of the GTK helper inside the test mount namespace so
the isolated consumers exercised the staged library.

Across 20 alternating pairs per benchmark, the direct lookup improved the
first lookup, first workload passes, and shell launch. Each Audio open
produced eight ready icons and zero pending or failed icons. The upper
confidence bounds for bar commit, first popup commit, and first icon-ready
frame all passed the existing +16.7 ms gate.

| Metric | Baseline median (ms) | Direct GTK median (ms) | Paired median change (ms) | Paired 95% CI (ms) |
| --- | ---: | ---: | ---: | ---: |
| Fresh-process first startup lookup | 107.99 | 37.87 | −69.26 | [−79.14, −55.76] |
| Fresh-process first Papirus lookup | 29.85 | 10.52 | −23.50 | [−26.22, −17.86] |
| First broad pass | 408.61 | 197.17 | −210.20 | [−219.67, −202.38] |
| Warm broad pass | 77.38 | 19.66 | −57.39 | [−59.37, −57.03] |
| First saved shell workload pass | 174.67 | 66.92 | −105.48 | [−121.91, −98.79] |
| Warm saved shell workload pass | 0.26 | 0.40 | +0.14 | [+0.09, +0.27] |
| Shell launch to first bar buffer commit | 552.68 | 435.86 | −141.68 | [−167.05, −95.50] |
| First Audio release to popup buffer commit | 278.75 | 151.33 | −129.15 | [−131.95, −124.38] |
| First Audio release to icon-ready frame | 279.19 | 151.29 | −129.07 | [−132.03, −124.41] |
| Warm Audio release to popup buffer commit | 73.05 | 70.26 | −1.22 | [−4.05, +1.72] |
| Warm Audio release to icon-ready frame | 72.93 | 70.11 | −0.85 | [−4.25, +2.00] |

The intervals bootstrap the within-pair changes. Timed runs kept the OS page
cache intact and disabled icon lookup tracing and `strace`. Replay includes
the shell and platform-theme resource objects. When replay loads the
platform-theme fallback resource directory, the resolver bypasses the selection
cache for requests that consult that directory. This accounts for the different
warm broad timing in the preliminary replay without that resource.

The first-bar diagnostics used three separate instrumented launches per
variant. The table shows median sums of call durations before the first
bar buffer commit, in milliseconds.

| Phase | Baseline | Direct GTK |
| --- | ---: | ---: |
| Path walking and watch registration, including artwork aliases | 56.09 | 52.12 |
| Cache freshness checks | 5.00 | 6.56 |
| Cache file reads | 8.38 | 9.88 |
| Cache parsing and bucket queries | 144.41 | 0.53 |
| Directory enumeration | 0.00 | 0.00 |
| Exact filename probes | 5.93 | 6.41 |
| Artwork reads and rendering | 2.06 | 5.24 |

In three follow-up candidate launches, 4,986 probes per launch repeated a
previous exact filesystem path. Those repeats accounted for a median 2.99 ms.
All filesystem miss probes accounted for 7.74 ms, including the initial
probes for distinct paths. With zero enumeration and path walking and watches
dominating the remaining work, the repeat cost fell below the 5 ms SQLite
threshold. Cache reads were also smaller than watch setup, so the experiment
kept the owned snapshot.

Adopt direct GTK bucket lookup based on the paired startup and replay results.
This experiment staged both builds locally. A rollout must account for native
consumers compiled against the previous static resolver and its GTK helper
symbol.

The build identities, effective contexts, selected paths, raw samples, and
phase logs are under `build/icon-diagnostics/direct-gtk/`.
