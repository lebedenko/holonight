# M13d · Ecosystem performance and Qt integration

**Open.** This is application evidence for [Phase II](desktop-functionality.md#m13d--ecosystem-performance).
Keep [provider benchmarks](../../holonight-qt/docs/performance-roadmap.md)
separate. M13 also needs functional and visual acceptance.

## Measurement contract

Use Bash for the examples. Use a native Release build, installed host packages and a fresh staging prefix.
The umbrella at `e6766f4` pins Qt `9e030da`, Shell `9ff9c77`, Settings
`b6d6506`, Files `6a9f835`, Viewer `2f2bdd2`, Screenshot `8cd0e29` and
Desktop `28b6e9c`. The host used Qt 6.12.1, AC power and the powersave governor.
Desktop reported 2560 × 1600, 1.25 scale and 240.001 Hz. Do not equate
installed application hashes with checkout revisions. In particular, the
installed Shell hash began `3a6f5894` and the staged baseline `d89daee7`.

Run from the umbrella root. Keep private raw samples under ignored
`build/m13d`. Record the printed file paths per experiment. The inventory
includes checkout revisions, program and resolved library SHA-256 hashes,
installed Qt style and QML modules, environment overrides, kernel, power,
governors and load. An unset rendering override does not identify a GPU.
Record the actual renderer and output separately for live runs.

```sh
b=build/m13d
mkdir -p "$b"
cmake -S holonight-shell -B "$b/shell" -G Ninja -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_INSTALL_PREFIX="$PWD/$b/stage" -DBUILD_TESTS=ON
cmake --build "$b/shell"
cmake --install "$b/shell"
python3 scripts/m13d.py inventory "$b/stage/bin/holonight-shell" "$b/stage/bin/holonight-shortcut"
python3 -m unittest discover -s tests -p test_m13d.py
```

For comparison prepare Shell `9ff9c77` first in a separate disposable
checkout, retain its prefix and install the changed build to `$b/candidate`
using a separate build directory. The default helper path is the original
`$b/stage/bin/holonight-shortcut`. Run the diagnostic rebuild with the
corresponding sources and Ninja tree in place at `$b/shell`.
Keep machine, display, appearance, windows, power and services fixed.
Use at least six matched pairs in **each** order, median paired percentage
gain and 5,000 paired bootstrap draws with a 95% interval. Require ≥5% in
both passes, intervals above zero and no repeatable related regression >5%.
Reject incomplete runs, failed assertions, skipped workloads and comparisons
during builds. Retain 100-cycle lifecycle checks for any changed popup or
delegate behavior. No popup or delegate change is included here.

For continuous motion only, put successive positive intervals in ms in a
file, one per line. Run `python3 scripts/m13d.py frames submitted 240 FILE`
using the measured refresh rate. Use separate files for `callback`,
`submitted` and `presented`. The latter requires physical presentation
feedback on the same output. Report shares above one and two refresh
periods with the Qt report's 1 ms allowance. Never infer presentation from
a callback, mapping, CLI completion, headless compositor or Qt frame swap.
The demo's 35 ms budget is specific to its 60 Hz workload.

## Dispatch

Use only in a tester-selected logged-in session. This benchmark deliberately requests
live user service activation. It creates a private
profile for `custom.perf`, starts the helper afresh and launches only
`/usr/bin/true`. Check the selected manager before each pass. Time from
before process creation to exit. Abort on nonzero status or timeout.
Use nearest-rank p95 (29th of 30). A zero status confirms launch
acknowledgement, not the exit status of a detached application.

```sh
python3 scripts/m13d-dispatch-probe.py
python3 scripts/m13d.py dispatch --diagnostic --helper "$b/shell/dispatch-probe"
python3 scripts/m13d.py dispatch --candidate "$b/candidate/bin/holonight-shortcut"
python3 scripts/m13d.py dispatch --helper "$b/candidate/bin/holonight-shortcut"
# Run independently twice per physical session.
python3 scripts/m13d.py dispatch --acceptance --helper "$b/candidate/bin/holonight-shortcut"
```

The probe reuses native Ninja compiler and linker arguments in two copied
translation units. Monotonic offsets capture entry, Qt readiness, profile
validation, worker and bus startup, manager discovery, activation and
completion. Subtract acknowledgement from total for shutdown. Exclude
probe samples from latency statistics. Direct UWSM uses the identical
`app -t service --` arguments. The separate `systemd-run` Type=exec control
measures service startup and CLI overhead. It cannot establish native
helper performance in a session where UWSM owns launching.

### Desktop findings

The historical [PA-15 failure](keyboard-shortcuts.md#performance-evidence)
was 117.54 and 117.89 ms. Both the freshly staged baseline and candidate used
the installed Qt provider. No provider speedup is inferred from these runs.

| Desktop dispatch, ms | Pass 1 median / p95 | Pass 2 median / p95 |
| --- | ---: | ---: |
| Original staged helper, initial screen | 105.94 / 121.65 | 108.32 / 123.21 |
| Direct UWSM, initial screen | 78.74 / 88.44 | 75.78 / 85.55 |
| Direct systemd CLI, initial screen | 27.22 / 32.55 | 24.73 / 29.41 |
| Original staged helper, matched | 95.18 / 114.88 | 103.03 / 115.79 |
| Relinked helper, matched | 87.56 / 107.49 | 91.12 / 105.92 |
| Relinked helper, interleaved controls | 89.72 / 100.08 | 99.97 / 104.02 |
| Direct UWSM, interleaved controls | 78.30 / 86.69 | 76.20 / 89.06 |
| Direct systemd CLI, interleaved controls | 18.22 / 29.59 | 12.25 / 28.18 |

Two independent helper-only launches of the acceptance runner then produced
**85.08 / 97.74 ms** and **85.88 / 96.86 ms** median / p95. Both batches
of 30 returned success throughout and pass the standalone dispatch target.
These used the same staged executable from Shell `b33cd28` on Desktop.
The subsequent Shell commits through `4170c15` only change tests.

Each cell uses 30 successful invocations. The initial screen grouped
commands by backend. Final controls interleaved them. Use the matched rows
for attribution. The paired gain was **7.62% [0.04, 11.32]** then
**11.55% [8.07, 16.72]**. Both passes clear the comparative gate. The
interleaved results still cross 100 ms. The standalone result has little
margin and does not establish a pass under concurrent service activity.

The helper pulled unrelated services into the process via one aggregate
meta-object file. Linker pruning alone left 99 of 100 loader entries.
Compiling the launch and MIME meta-objects with their owners and enabling
`--as-needed` only for the helper left 29 entries and reduced its size from
5,775,968 to 638,112 bytes. The [launch contract](../../holonight-shell/docs/sdd/keyboard-shortcuts.md#helper-linkage)
is unchanged. Twenty-two focused tests passed, covering launch backend
selection, errors, arguments, service lifetime, MIME and shortcuts.

Two separate diagnostic launches illustrate the phases in ms. They are
individual observations and include instrumentation overhead.

| Phase | Original | Relinked |
| --- | ---: | ---: |
| Spawn through entry | 16.58 | 3.36 |
| Qt construction | 0.20 | 0.13 |
| Read and validate | 0.14 | 0.09 |
| Session bus | 0.80 | 0.71 |
| Manager and capability query | 3.89 | 4.41 |
| UWSM child | 71.21 | 67.35 |
| Child exit through callback | 0.21 | 0.15 |
| Callback through process exit | 1.75 | 1.58 |

A build-only direct `ListUnitsByPatterns` call avoided dynamic manager
introspection. Its p95 was 92.18 and 98.17 ms against 98.48 and 106.52 ms.
The extra gain of 4.96% and 4.70% missed the predeclared threshold.
Keep existing manager error handling. Neither substituting systemd for an
active UWSM session nor starting a persistent application dispatcher is
eligible. Further work needs a measured improvement while keeping managed
launching, timeouts, failure reporting and fresh profile validation.

### Installed Desktop dispatch

On 2026-12-29 **installed Desktop dispatch failed**. Both independent
batches must finish below 100 ms at p95 (29th of 30 sorted times).
Run `python3 scripts/m13d.py dispatch --acceptance --helper /usr/bin/holonight-shortcut`
twice. Each invocation used a temporary profile targeting `/usr/bin/true`.
All 60 launches succeeded. Independent recalculation included every sample.

| Batch | Median ms | p95 ms | Max ms | Above 100 ms |
| --- | ---: | ---: | ---: | ---: |
| 1 | 89.35 | 112.63 | 112.86 | 5 |
| 2 | 88.42 | 95.84 | 101.20 | 1 |

Physical Desktop on labwc, Qt 6.12.1, eDP-1 at 2560 × 1600, 240.001 Hz,
scale 1.25, AC, powersave. Both load snapshots were 0.62 / 0.58 / 0.59.
No competing build or benchmark was observed. The active UWSM compositor
service retained its invocation ID. Helper SHA-256
`28e82a1927086f14e99ccff1ceb71053cceba07706ca6f62ffb561d91bf15b09`
and live shortcuts.toml SHA-256
`2074daf6a48965479fdb6aa5b2876576c90407e70d9e3d65dbd2631176c946ee`
matched before, between and after runs. Both local logs under `build/m13d`
(`dispatch-l4o7juam.jsonl`, `dispatch-91mw5y_s.jsonl`) retain matching
dependency hashes and session inventories.

Separate interleaved controls (`dispatch-xxk3vreh.jsonl`) used 30 successful
launches per cell, reversing order for pass 2.

| Diagnostic, ms | Pass 1 median / p95 | Pass 2 median / p95 |
| --- | ---: | ---: |
| Installed helper | 87.89 / 96.85 | 96.66 / 104.41 |
| Direct UWSM | 79.23 / 86.65 | 74.89 / 84.89 |
| Direct systemd CLI | 10.61 / 27.54 | 12.28 / 28.46 |

The uninstrumented Ninja helper's ELF `.text` matched the installed helper.
Removing timing instrumentation from both probe sources reproduced Shell
`4170c15` exactly for those files. Across five separate probes, median
phase times in ms were 3.418 to entry, 0.115 for Qt, 0.078 to read and
validate, 0.788 for bus setup, 3.719 for manager discovery, 68.474 for
the UWSM child and 0.855 from callback to exit.

UWSM dominated elapsed time. No probe exceeded 100 ms, so the cause of
the slowest launches remains unresolved. The following comparison measures
backend alternatives independently of that attribution question. Preserve
managed launching, fresh validation, timeouts and error reporting.

### M13e managed launcher evaluation

**Retain `uwsm app` for now.** On 2026-12-29 native systemd was fastest and
both candidates cleared the standalone 100 ms gate. Neither reached 50 ms
p95 twice. Both failed correctness checks. Prioritize native systemd for
further work because it avoids a resident process and won both paired
comparisons. Keep UWSM responsible for environment preparation, compositor
startup and logout. No production launcher or installed files changed.

#### Physical Desktop measurements

Shell `4170c155`, one native Ninja Release build, Qt 6.12.1, UWSM 0.28.0-1,
Linux 7.3.11-arch1-2, labwc on eDP-1 at 2560 × 1600, 240.001 Hz, scale 1.25,
AC, powersave. One-minute load ranged from 1.27 to 1.62. Compositor and
daemon invocation IDs, display, power, live configuration and binary and
dependency hashes remained stable across the warm run.

Run from the umbrella with installed dependencies. Use `first` only when
the daemon is already inactive and both pipes are absent. It starts the
installed daemon. Never stop a live daemon to manufacture that condition.

```sh
python3 scripts/m13e-build.py
python3 -m scripts.m13e first
python3 -m scripts.m13e compare
python3 -m scripts.m13e idle
```

The builder recompiles a copy of ApplicationLaunchService for each candidate.
A invokes `uwsm-app -t service --`. B uses the existing native D-Bus path
with the graphical slice, cgroup lifetime and working directory. Each fresh
helper validates the temporary profile, discovers the manager and dispatches
`/usr/bin/true` with the existing 15-second deadline and no fallback. The
clock covers spawn through acknowledgement and exit. Separate action probes
never enter the timing series. First use preceded all warm samples.

| Batch | Backend | Median ms | p95 ms | Max ms | Success | >50 ms | >100 ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Standalone 1 | Baseline | 92.87 | 107.69 | 108.92 | 30/30 | 30 | 6 |
| Standalone 1 | A | 60.40 | 68.31 | 69.78 | 30/30 | 30 | 0 |
| Standalone 1 | B | 45.90 | 51.49 | 54.27 | 30/30 | 5 | 0 |
| Standalone 2 | Baseline | 94.39 | 106.32 | 107.32 | 30/30 | 30 | 4 |
| Standalone 2 | A | 59.28 | 67.65 | 68.83 | 30/30 | 28 | 0 |
| Standalone 2 | B | 45.44 | 54.33 | 55.96 | 30/30 | 7 | 0 |
| Interleaved 1 | Baseline | 99.01 | 106.54 | 107.92 | 30/30 | 30 | 13 |
| Interleaved 1 | A | 53.10 | 61.74 | 62.38 | 30/30 | 18 | 0 |
| Interleaved 1 | B | 46.25 | 55.51 | 55.53 | 30/30 | 10 | 0 |
| Interleaved 2 | B | 40.63 | 51.85 | 56.06 | 30/30 | 2 | 0 |
| Interleaved 2 | A | 60.70 | 69.30 | 70.09 | 30/30 | 28 | 0 |
| Interleaved 2 | Baseline | 102.63 | 110.94 | 115.05 | 30/30 | 30 | 20 |
| 10 × 4 concurrent | A | 53.57 | 71.76 | 73.57 | 40/40 | 27 | 0 |
| 10 × 4 concurrent | B | 52.02 | 58.64 | 60.48 | 40/40 | 25 | 0 |
| Physical first | A | 1092.28 | 1092.28 | 1092.28 | 1/1 | 1 | 1 |
| Physical first | B | 42.49 | 42.49 | 42.49 | 1/1 | 0 | 0 |
| Fresh guest sessions | A | 1118.01 | 1168.25 | 1168.25 | 5/5 | 5 | 5 |
| Fresh guest sessions | B | 64.06 | 115.05 | 115.05 | 5/5 | 4 | 1 |

Independent replay of the raw nanoseconds reproduced the counts, medians,
nearest-rank p95, maxima and paired intervals. All four helper lifetimes
overlapped in every burst. The interleaved order reversed for pass 2.
Each comparison cleared ≥5% median gain and a positive lower bound in
both passes with 5,000 matched bootstrap draws.

| Paired median gain | Forward % [95% CI] | Reverse % [95% CI] |
| --- | ---: | ---: |
| A over baseline | 47.06 [44.99, 51.23] | 41.15 [39.30, 44.49] |
| B over baseline | 51.98 [48.84, 54.90] | 59.55 [58.16, 61.35] |
| B over A | 11.55 [3.69, 15.95] | 33.16 [27.60, 36.47] |

The installed client polls once per second for absent pipes. Five separate
KVM boots alternated first backend, starting with A. Guest times include
first use in headless labwc and are separate from physical acceptance.
Native has no daemon to initialize. On Desktop the settled daemon held
31,528 KiB RSS and 19,918 → 19,917 KiB PSS. Its sole thread accumulated
zero CPU nanoseconds and zero additional scheduling slices over 60 seconds,
so `schedstat` showed no wakeups resulting in execution. No kernel
wakeup trace was collected. In a guest, holding the client lock for one second
delayed A to 1,066 ms while B finished in 54 ms. The installed client
serializes pipe exchange with flock and releases it before execution.

#### Compatibility and adoption gates

- In all three paths the probe received spaces, Unicode, an empty argument,
  semicolon, wildcard and literal `%c` in custom commands. Standalone
  `$HOME` and `$USER` expanded and `$(true)` disappeared. This shared
  defect breaks literal argv. Require exact preservation through systemd
  and verify the child vector before adopting either candidate.
- Baseline and A expanded desktop name, file, icon, literal percent and
  omitted the empty file list. B dropped `%c`, `%k` and `%i` on ordinary,
  action and terminal entries. All selected the Inspect action, passed
  the terminal fixture `-e` and honored a Path containing spaces. B uses
  its own emulator selection. Verify desktop expansion and configured
  terminal policy before adoption.
- All received Wayland and labwc, fresh service IDs and no inherited
  listen descriptors or notify socket. Baseline and A used the manager
  override and lost caller XDG_ACTIVATION_TOKEN and DESKTOP_STARTUP_ID.
  B forwarded both and the caller override, including the caller's shorter
  desktop list. Define which manager and caller variables may pass through,
  preserve per-launch activation and exclude service controls.
- All three produced distinct Type=exec, ExitType=cgroup services in
  app-graphical.slice with CollectMode=inactive-or-failed, After and PartOf
  graphical-session.target. Actual process cgroups matched. All three
  remained active across a guest HoloNight Shell PID change and became
  inactive on UWSM session shutdown.
- Missing programs, a missing interpreter and unavailable manager in
  service context failed without execution. For each backend a mixed
  four-request burst returned success, success, failure, success with
  exactly three corresponding child records. Interrupting A during a
  request yielded one launch after daemon restart. Masking the daemon
  failed after 10.11 s with no execution. Recovery launched once. Private
  bus tests verified rejection, timeout cleanup of only the new unit and
  single completion. Preserve these guarantees and never retry an
  uncertain launch through another backend.

Local evidence under ignored `build/m13e` includes `first-rvibhuco.jsonl`,
`compare-9ofyxhuz.jsonl`, `idle-5w9kqc75.jsonl`, `cold.jsonl` and
`guest.jsonl` with a second run in `repeat.jsonl`. Comparison SHA-256
`716005373bd39a83821a66b1a502636d2f5382488d560e134ce330e9305c322a`.
The [guest fixtures](../../tests/fixtures/m13e/) exercise the shared
service. The verifier intentionally reports the outstanding contract gaps.
Repeat functional and timing gates on the corrected implementation before
a separate adoption decision. PA-15 remains open through installation and
independent physical acceptance.

### M13f application activation experiment

**Keep direct dispatch for ordinary actions. Pursue opt-in Shell activation
and prioritize native systemd development, with adoption blocked.** The
Shell reused windows and coordinated simultaneous shortcuts. Native
systemd through the Shell was the only path below 50 ms p95 in all four
warm batches. Correctness takes precedence over those timings. The native
path still loses desktop fields and mediation changes the environment
contract. Keep UWSM session preparation, compositor startup and logout.
PA-15 remains open.

On 2026-12-29 the [guest harness](../../tests/fixtures/m13f/) used the
pinned Shell 4170c155 and system services e0c1d6e7, native Release,
Qt 6.12.1, Linux 7.3.11, systemd 263, UWSM 0.28.0 and labwc 0.20.3.
Each offline KVM boot had four host vCPUs, 2 GiB, read-only /usr, a fresh
root, private user manager and bus, headless 1280 × 720 at scale 1 with
pixman, software Qt Quick and a full Shell. The M13e daemon evidence
stands. No daemon variant was rerun.

A and B dispatch from the helper. C and D use the Shell. A and C use
`uwsm app`, B and D use the M13e native graphical service. Each new launch
had its own mapped Qt fixture. Its 120 ms delay exercises pending state.
Timing starts just before helper creation and ends after acknowledged
exit. Appearance comes from the first matching catalog update. The runner
waited for fixture and compositor focus and closed the window before
continuing. Each cell below contains 30 successes and zero failures.
Times are median / nearest-rank p95 / maximum in ms.

| Series | Path | Helper | >50 / >100 | Appearance |
| --- | --- | ---: | ---: | ---: |
| new 1 | A | 176.53 / 217.36 / 222.07 | 30 / 30 | 312.91 / 361.42 / 362.97 |
| new 1 | B | 60.75 / 70.67 / 72.79 | 28 / 0 | 200.21 / 212.81 / 213.99 |
| new 1 | C | 164.67 / 200.94 / 204.93 | 30 / 30 | 303.16 / 341.09 / 353.9 |
| new 1 | D | 32.39 / 38.3 / 43.89 | 0 / 0 | 171.54 / 179.91 / 186.43 |
| new 2 | A | 176.92 / 211.05 / 212.27 | 30 / 30 | 315.23 / 350.96 / 352.28 |
| new 2 | B | 58.28 / 67.18 / 67.47 | 30 / 0 | 196.1 / 205.53 / 208.36 |
| new 2 | C | 171.48 / 209.49 / 234.73 | 30 / 30 | 312.25 / 350.67 / 372.34 |
| new 2 | D | 32.94 / 37.16 / 44.55 | 0 / 0 | 172.43 / 176.89 / 186.58 |
| paired 1 | A | 186.16 / 245.7 / 253.51 | 30 / 30 | 324.8 / 387.55 / 397.32 |
| paired 1 | B | 59.94 / 72.19 / 76.93 | 30 / 0 | 198.75 / 220.76 / 222.46 |
| paired 1 | C | 160.68 / 208.19 / 226.91 | 30 / 30 | 300.46 / 352.24 / 376.2 |
| paired 1 | D | 34.0 / 37.78 / 40.98 | 0 / 0 | 173.08 / 178.56 / 190.77 |
| paired 2 | A | 203.4 / 232.65 / 235.01 | 30 / 30 | 345.84 / 378.83 / 379.33 |
| paired 2 | B | 65.97 / 74.45 / 76.13 | 28 / 0 | 206.76 / 218.29 / 222.28 |
| paired 2 | C | 170.43 / 219.32 / 223.48 | 30 / 30 | 311.07 / 360.68 / 364.77 |
| paired 2 | D | 34.26 / 46.65 / 48.66 | 0 / 0 | 174.86 / 191.27 / 193.37 |

Interleaved groups ran ABCD then DCBA. Positive values are median
within-round percentage gains with 95% intervals from 5,000 paired
bootstrap draws, seed 13. A second calculation using sorted middle values
and explicit resampling reproduced the results. All three comparisons
exceeded 5% with positive intervals in both orders in this guest.

| Change | ABCD | DCBA |
| --- | ---: | ---: |
| A to C | 13.17 [6.87, 19.13] | 17.35 [9.14, 21.24] |
| B to D | 44.58 [40.65, 47.76] | 46.40 [41.07, 51.62] |
| C to D | 78.79 [77.78, 80.76] | 79.81 [78.20, 81.41] |

The common reuse path executed no backend. Each batch had 30 successes
and no failures. Confirmation required the target active and unminimized
in labwc and an independent fixture activation event. Workspace tests
also verified return to the original workspace. An already active window
needed no transition. Confirmation may precede helper exit. These events
approximate visible results. They cannot measure physical presentation.

| Case | Helper | >20 | Catalog focus | Client focus |
| --- | ---: | ---: | ---: | ---: |
| existing 1 | 9.15 / 22.01 / 28.25 | 2 | 7.61 / 18.67 / 24.96 | 7.64 / 18.76 / 24.94 |
| existing 2 | 12.28 / 15.27 / 16.24 | 0 | 9.03 / 11.8 / 13.02 | 9.05 / 12.14 / 13.03 |
| minimized 1 | 12.23 / 17.46 / 18.12 | 0 | 9.04 / 14.22 / 14.64 | 9.06 / 14.2 / 14.57 |
| minimized 2 | 13.62 / 15.59 / 16.11 | 0 | 10.46 / 12.34 / 12.78 | 10.26 / 12.46 / 12.71 |
| workspace 1 | 9.53 / 12.35 / 12.95 | 0 | 8.19 / 9.79 / 10.68 | 8.04 / 9.67 / 9.92 |
| workspace 2 | 11.43 / 16.04 / 17.97 | 0 | 9.21 / 13.04 / 14.8 | 9.2 / 12.7 / 14.67 |
| already 1 | 9.94 / 12.47 / 12.88 | 0 | — | — |
| already 2 | 12.69 / 15.85 / 17.33 | 0 | — | — |

One ordinary focus batch missed the 20 ms acknowledgement target. No
confirmed focus exceeded 50 ms. For each backend, ten overlapping groups
of four same-app requests produced ten starts and thirty Pending replies.
Twenty groups across both backends produced zero duplicates. Each of
twenty four-app groups produced four independent acceptances and four
matching fixture starts. All 160 responses succeeded.

| Burst | Helper | >20 / >50 / >100 |
| --- | ---: | ---: |
| Same C | 17.09 / 230.23 / 254.56 | 11 / 10 / 10 |
| Same D | 16.67 / 30.90 / 42.77 | 10 / 0 / 0 |
| Distinct C | 144.84 / 154.94 / 156.09 | 40 / 40 / 40 |
| Distinct D | 29.52 / 35.19 / 36.25 | 40 / 0 / 0 |

Five independent first requests per backend ran after the first ready
catalog in fresh sessions. C took 246.36 / 266.09 / 266.09 ms, all five
over 100 ms. D took 45.86 / 49.85 / 49.85 ms, none over 50 ms. All ten
succeeded. This excludes time waiting for the Shell to become ready.
The first enumeration fence and per-handle commits matter because labwc
can advertise listing before windows arrive. The experimental plugin
exposes readiness through the snapshot diagnostic. Production would need
an explicit capability and protection against stale launcher cache entries.

Separate instrumented probes measured helper profile validation at
0.154–0.206 ms on new launches. Direct post-validation desktop resolution
and preparation took 63.222 / 29.521 ms for A / B. For C / D the request
leg took 0.490 / 0.351 ms, Shell profile and inventory resolution
0.237 / 0.144 ms and return leg 0.101 / 0.069 ms. Submission through
backend acknowledgement took 170.385 / 21.254 / 173.136 / 16.015 ms in
A–D order. Matching and command submission across reuse probes took
0.006–0.021 ms. These individual observations include instrumentation
cost and suggest a benefit from avoiding a fresh application scan. Separate
single /usr/bin/true desktop diagnostics took 197.04 / 57.53 / 134.12 /
33.50 ms. Neither series enters the primary comparison.

#### Correctness and cost

The [activation design](keyboard-shortcuts.md#m13f-opt-in-application-activation)
keeps application execution in the existing launch worker. Two concurrent
mixed-success groups returned the failure only to the intended third
caller. The private manager rejected a job then withheld a result. The
Shell remained responsive to a duplicate, reported Pending and returned
Timeout for the original without replay. A windowless launch remained
pending until expiry. A delayed client survived Shell replacement and
appeared exactly once. A new request before that window appears can race
because a restart loses reservations. No process-level singleton guarantee
is implied.

The guest verified native and XWayland identities, explicit alias,
unmatched class, collision, missing app, disabled and removed bindings,
unavailable Shell, recent-window selection and ordinary dispatch with
the Shell stopped. Synthetic snapshots exercised incomplete enumeration,
disconnect, reconnect, stale restore handles, unsupported operations,
another output and rejection. The single headless display cannot establish
physical multi-monitor behavior.

The M13e verifier reported the following differences for both ordinary
and terminal desktop entries. All eight children preserved the working
directory and terminal policy, had clean service controls, survived
Shell replacement and stopped on managed logout.

- A and C lost both activation variables and the caller override.
- B and D omitted the name, file and icon expansions. Both preserved
  the activation variables. D additionally lost the caller override
  that B passed. This mediation difference follows from the restricted
  protocol. Define an explicit allowlist before considering adoption.
- M13e literal argument and daemon failures remain open. No backend
  correction was attempted.

Two isolated guests ran side by side for three settled 60-second samples
each with scheduler statistics enabled and the catalog observer disabled.
These are descriptive measurements from one boot per configuration.

| Shell | CPU seconds | Final RSS MiB | Thread wakeups | Session bus monitor lines |
| --- | --- | --- | --- | --- |
| Pinned | 0.09 / 0.09 / 0.10 | 102.78 each | 690 / 681 / 671 | 25 / 46 / 4 |
| Experimental | 0.09 / 0.08 / 0.09 | 104.82 each | 660 / 661 / 651 | 25 / 46 / 4 |

The observed RSS difference was +2.04 MiB. Wakeups sum scheduler counters
for surviving Shell threads. Bus counts cover the session, including
monitor overhead. Guest process totals varied from 131 to 134. The
service adds no resident process or periodic timer. It listens to catalog
changes and arms one-shot deadlines only for pending launches.

Reproduce with the [fixture instructions](../../tests/fixtures/m13f/README.md).
Ignored build/m13f holds full.jsonl, coldC0–4 and coldD0–4 JSONL,
phases.jsonl, compatibility.jsonl, control2.jsonl, activation2.jsonl,
variant manifests and report-final. The full capture SHA-256 is
`ae6d3e00320f9209e658e616e1c96d2cf09772cf162c5925d7c00a7d1da361da`.
Earlier setup failures remain in separate logs, including a headless
XWayland crash before disabling guest GLX and a wlrctl abort during
diagnostic burst cleanup. The final phase run excludes concurrent groups
because their overlapping markers cannot identify individual phases.
All primary bursts completed. No live installation or physical acceptance
was performed.

### M13g native launch qualification

The [disposable harness](../../tests/fixtures/m13g/) reuses M13f's pinned
Release sources, installed dependencies, four-vCPU KVM guest and timing
endpoints. A and B dispatch directly. C and D use the experimental Shell
activation service. A and C retain UWSM execution. B and D share the
[corrected native worker](keyboard-shortcuts.md#m13g-native-execution-contract).
The build adds no resident process, persistent cache or periodic timer.
M13f idle observations still apply as comparative evidence.

#### Correctness and reliability

The first prototype aborted in a Shell thread-pool worker during the ninth
four-app D burst. Four helpers timed out. The guest journal recorded a
malloc consistency failure in Qt D-Bus during a dynamic interface call.
The stack shows where the allocator detected damage. Its origin remains
unproven.
The revised worker uses explicit D-Bus messages with the remaining deadline
and skips the UWSM capability probe when native execution was requested.
It fails closed on inaccessible session state or unsupported execution
flags. The earlier run remains in `build/m13g/pilot/full.log` and
`full.jsonl` and contributes no primary samples.

The revised binaries passed 56 focused CTest checks, including a private
manager suite and agent window binding. Two independent managed boots
verified the original M13e literal vector, extra quotes and dollar forms,
desktop actions in a directory with spaces, icon presence and absence,
field rejection, working directories, changed terminal associations,
custom execution flags, both fallback levels and recursive configuration.
Each boot checked eight distinct unit cgroups and session dependencies.
All eight remained active across Shell replacement and stopped at logout.
Native Wayland, XWayland, delayed windows, expiry and mixed-result
concurrent requests passed. A further 60 groups of four simultaneous D
requests produced 240 matching starts. An earlier stress fixture stopped
when wlrctl aborted during cleanup. Measured launches now terminate only
verified fixture PIDs after recording the sample and await catalog removal.

| Policy | Direct and mediated native | UWSM desktop baselines |
| --- | --- | --- |
| Manager environment with two bounded overrides | No observed gaps | Both activation fields missing |
| Historical M13e caller override | Caller override absent | Caller override and both activation fields absent |

In each boot both native paths ran four concurrent contexts covering
neither activation field, each alone and both together. Manager PATH,
locale, desktop and display survived conflicting caller values. No stale
tokens, inherited service controls or crossed responses appeared.
The wrapper fixtures verify argument forwarding. Interactive behavior
in arbitrary terminal emulators remains untested.

#### Timings

Each row contains 30 successes and no failures. Times in ms are median /
nearest-rank p95 / maximum. Helper time covers creation through acknowledged
exit. Appearance is the first catalog match and includes the fixture's
120 ms delay. Focus is compositor-confirmed. Current-window transitions
also require the independent client event. Already-focused windows require
no transition. These measurements do not establish physical presentation.

| Experiment | Pass | Path | Helper | >20 / >50 / >100 | Appearance | Focus |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| new | 1 | A | 187.90 / 226.84 / 235.30 | 30 / 30 / 30 | 328.68 / 364.87 / 375.28 | 328.68 / 364.87 / 375.28 |
| new | 1 | B | 65.06 / 81.61 / 83.09 | 30 / 29 / 0 | 204.66 / 223.58 / 223.74 | 204.66 / 223.58 / 223.74 |
| new | 1 | C | 185.38 / 262.52 / 311.71 | 30 / 30 / 30 | 324.45 / 409.86 / 457.20 | 324.45 / 409.86 / 457.20 |
| new | 1 | D | 43.43 / 66.42 / 66.58 | 30 / 10 / 0 | 185.56 / 213.36 / 222.06 | 185.56 / 213.36 / 222.06 |
| new | 2 | A | 189.33 / 252.80 / 255.88 | 30 / 30 / 30 | 330.77 / 396.83 / 397.11 | 330.77 / 396.83 / 397.11 |
| new | 2 | B | 84.96 / 107.91 / 111.52 | 30 / 30 / 4 | 227.36 / 253.16 / 254.37 | 227.36 / 253.16 / 254.37 |
| new | 2 | C | 164.20 / 273.53 / 280.25 | 30 / 30 / 30 | 300.81 / 420.36 / 421.37 | 300.81 / 420.36 / 421.37 |
| new | 2 | D | 50.78 / 77.35 / 80.47 | 30 / 16 / 0 | 193.93 / 239.09 / 246.38 | 193.93 / 239.09 / 246.38 |
| paired | 1 | A | 193.83 / 232.69 / 238.04 | 30 / 30 / 30 | 332.30 / 375.94 / 382.77 | 332.30 / 375.94 / 382.77 |
| paired | 1 | B | 61.36 / 89.20 / 112.92 | 30 / 28 / 1 | 200.94 / 232.74 / 255.91 | 200.94 / 232.74 / 255.91 |
| paired | 1 | C | 187.70 / 229.70 / 257.02 | 30 / 30 / 30 | 328.18 / 372.84 / 416.98 | 328.18 / 372.84 / 416.98 |
| paired | 1 | D | 46.07 / 59.30 / 70.95 | 30 / 8 / 0 | 188.42 / 213.63 / 215.36 | 188.42 / 213.63 / 215.36 |
| paired | 2 | A | 193.05 / 233.44 / 280.15 | 30 / 30 / 30 | 332.07 / 373.39 / 428.27 | 332.07 / 373.39 / 428.27 |
| paired | 2 | B | 66.03 / 94.51 / 108.10 | 30 / 30 / 1 | 205.22 / 235.23 / 252.49 | 205.22 / 235.23 / 252.49 |
| paired | 2 | C | 187.67 / 213.14 / 250.43 | 30 / 30 / 30 | 329.34 / 358.67 / 391.75 | 329.34 / 358.67 / 391.75 |
| paired | 2 | D | 41.50 / 60.23 / 67.28 | 30 / 9 / 0 | 182.59 / 205.82 / 214.65 | 182.59 / 205.82 / 214.65 |
| custom | 1 | A | 148.50 / 262.41 / 292.26 | 30 / 30 / 30 | — | — |
| custom | 1 | B | 32.00 / 37.79 / 38.17 | 30 / 0 / 0 | — | — |
| custom | 2 | A | 157.84 / 182.54 / 197.64 | 30 / 30 / 30 | — | — |
| custom | 2 | B | 33.82 / 46.56 / 49.33 | 30 / 0 / 0 | — | — |
| terminal | 1 | B | 112.65 / 132.30 / 145.30 | 30 / 30 / 28 | 253.75 / 277.28 / 285.86 | 253.75 / 277.28 / 285.86 |
| terminal | 1 | D | 99.69 / 192.05 / 195.96 | 30 / 30 / 14 | 241.95 / 349.29 / 354.99 | 241.95 / 349.29 / 354.99 |
| terminal | 2 | B | 121.74 / 158.13 / 163.39 | 30 / 30 / 30 | 263.13 / 301.61 / 302.73 | 263.13 / 301.61 / 302.73 |
| terminal | 2 | D | 100.70 / 129.30 / 171.69 | 30 / 30 / 16 | 242.43 / 273.93 / 314.65 | 242.43 / 273.93 / 314.65 |
| existing | 1 | C | 8.38 / 23.16 / 24.11 | 2 / 0 / 0 | — | 7.11 / 19.79 / 20.59 |
| existing | 2 | C | 8.08 / 10.74 / 10.76 | 0 / 0 / 0 | — | 6.90 / 8.02 / 8.03 |
| minimized | 1 | C | 8.38 / 10.79 / 11.99 | 0 / 0 / 0 | — | 7.16 / 8.22 / 10.96 |
| minimized | 2 | C | 7.46 / 11.22 / 12.47 | 0 / 0 / 0 | — | 6.39 / 8.10 / 9.19 |
| workspace | 1 | C | 10.82 / 13.26 / 13.51 | 0 / 0 / 0 | — | 7.87 / 10.11 / 10.43 |
| workspace | 2 | C | 8.10 / 12.54 / 12.77 | 0 / 0 / 0 | — | 6.96 / 9.43 / 9.98 |
| already | 1 | C | 7.94 / 10.73 / 11.36 | 0 / 0 / 0 | — | — |
| already | 2 | C | 9.43 / 12.34 / 14.54 | 0 / 0 / 0 | — | — |

Paired gains use 30 matched rounds per order and 5,000 bootstrap draws
with seed 13. Independent order statistics and explicit resampling agreed
with the M13d implementation. Positive numbers favor the second path.
Require a median gain of at least 5% and a lower bound above zero in
both orders.

| Change | ABCD gain % [95% interval] | DCBA gain % [95% interval] |
| --- | ---: | ---: |
| A to B | 67.41 [67.07, 67.97] | 66.98 [63.84, 68.90] |
| C to D | 76.48 [72.44, 78.44] | 76.60 [73.54, 78.61] |
| B to D | 28.27 [20.17, 36.64] | 34.89 [30.60, 38.26] |

#### Adoption decision

**Keep production dispatch unchanged.** All three paired comparisons
cleared the relative benefit rule, but the absolute gates still matter.
Direct native ordinary launch missed the required standalone threshold
in pass two. Four of those 30 acknowledgements exceeded 100 ms. The
Shell path passed the required threshold in all four warm ordinary groups
and missed the preferred 50 ms threshold in each. Direct native custom
commands met the preferred target in both passes.

Existing-window acknowledgement missed 20 ms in pass one. Compositor
focus remained within 50 ms in both passes, including restoration and
workspace changes. Ten groups of four same-app requests gave ten starts
and thirty Pending replies. Ten distinct groups per native path gave
80 starts for 80 requests. No duplicates or response mismatches appeared
in the completed matrix.

| Concurrent path | Successful requests | Helper median / p95 / max | >20 / >50 / >100 |
| --- | ---: | ---: | ---: |
| B distinct | 40 | 48.94 / 59.65 / 61.22 | 40 / 14 / 0 |
| D same | 40 | 16.16 / 41.57 / 47.95 | 13 / 0 / 0 |
| D distinct | 40 | 28.17 / 36.27 / 37.08 | 40 / 0 / 0 |

Both terminal paths missed 100 ms in both batches. The guest resolves the
current association with xdg-mime and scans desktop files before executing
a wrapper. The stand-in emulator forwards the arguments immediately. Real
terminal startup can add more work. Keep the association freshness and
argument contract when investigating this cost.

Each path also ran first after Shell readiness on five independent boots.
All ten succeeded. Direct helper time was 65.22 / 67.00 / 67.00 ms and
appearance 220.47 / 223.04 / 223.04 ms. Mediated helper time was
38.19 / 44.08 / 44.08 ms and appearance 196.86 / 207.92 / 207.92 ms.
At five samples nearest-rank p95 equals the maximum.

#### Regression investigation

M13f ordinary p95 ranged from 67.18 to 74.45 ms for B and 37.16 to
46.65 ms for D. M13g increased both ranges. A separate instrumented
Release boot alternated 30 ordinary launches per native path and ran ten
terminal launches per path. Preparation starts before helper creation
and ends at submission. Backend time ends at the completion callback,
including any event-loop delay. Exit includes the mediated reply where
applicable. These are independent distributions in ms.

| Path | Preparation | Backend | Exit |
| --- | ---: | ---: | ---: |
| B ordinary | 44.06 / 67.98 / 70.03 | 16.42 / 20.43 / 22.01 | 1.62 / 4.01 / 4.04 |
| D ordinary | 16.28 / 20.60 / 21.69 | 24.22 / 34.72 / 38.76 | 4.05 / 4.70 / 4.71 |
| B terminal | 39.99 / 53.62 / 53.62 | 68.20 / 70.63 / 70.63 | 1.67 / 1.80 / 1.80 |
| D terminal | 15.88 / 25.24 / 25.24 | 86.94 / 108.67 / 108.67 | 1.59 / 1.70 / 1.70 |

Direct desktop scanning between profile validation and submission took
28.99 ms median and 50.60 ms p95. The Shell reused its model and covered
the corresponding interval in 0.84 and 1.41 ms. Terminal resolution
increased backend median by 51.78 ms directly and 62.72 ms through the
Shell. One excluded diagnostic D warmup started the fixture after 38.97 ms
but acknowledged only after 194.34 ms. Investigate callback delivery as
well as desktop lookup. The M13f single phase samples and separate boots
cannot isolate the causal cost of a specific change.

Keep the shared native worker experimental. Before proposing M13h,
isolate the earlier heap failure further, reduce direct and terminal
latency without weakening request isolation or caching stale associations,
and repeat the missed gates. Keep opt-in launch-or-focus separate.
PA-15 remains open through production integration, authorized installation
and independent physical acceptance on HoloNight Desktop, Hyprland, Sway
and stock labwc.

Ignored `build/m13g` holds contract1, contract2, regression, bursts,
matrix, coldB0–4, coldD0–4 and phases JSONL, console logs, manifests,
the report and an independent audit. The primary matrix SHA-256 is
`31eda1c7bd0d4fdb0f8204d01f97b0a06b97973e24a985e4ff9e024b22548436`.

### M13g.3 lightweight activation client

**Keep the client experimental and defer M13h.** The lightweight client
met the 20 ms acknowledgement and 50 ms confirmed focus p95 targets in
both focused orders and the full matrix. The reverse-order native
comparison missed the required confidence bound. PA-15 stays open for
production integration and physical desktop acceptance.

The disposable C++ client links the installed HoloNight Config and
libsystemd. It reads the current profile on each dispatch, requires an
enabled binding and an application, excludes custom commands and accepts
only the fixture IDs app.c0–9 and app.d0–9. Shell still selects the desktop
and window and owns launch execution. Only the action ID and two activation
strings cross the private bus. The synchronous call disables auto-start,
allows 15 seconds and never retries. A and B retain the M13g.1 helpers.
The guest invokes C and D directly. No binding or production entrypoint
changed.

| Release executable | Bytes | Resolved libraries including loader | .init_array entries | Named C++ initializers |
| --- | ---: | ---: | ---: | ---: |
| Qt helper | 685,496 | 28 | 2 | 1 |
| Lightweight | 27,728 | 9 | 1 | 0 |

Counts exclude the kernel vDSO. The candidate has no Qt or GLib dependency.
These executable counts exclude initialization inside shared libraries.

#### Correctness and reliability

The private service compared Release Qt, Release lightweight and ASan/UBSan
lightweight clients. Checks covered missing, malformed, disabled, unbound
and rewritten profiles, conflicting command fields, both activation fields
including invalid UTF-8 and supplementary characters at 511, 512 and 513
UTF-16 units, mixed concurrent replies, malformed replies, missing service,
timeout and service loss. The candidate returned the same activation
results and exit codes on the supported path, with no replay or crossed
response. Oversize input returned Failed locally, where Qt submitted once
and Shell rejected it. Both accepted a leading string with trailing reply
fields. A non-string or empty reply returned Unavailable.

There were two limits to equivalence. With a nonexistent bus socket the
original helper exceeded the 18-second harness guard twice. The Release
candidate returned Unavailable in 9 ms. For a bound nonfixture application
the standalone client rejected the ID before submission. Qt instead tried
direct desktop lookup and reported the missing application. Both exited
with status 1 and different diagnostics. Direct launches and custom commands
remain with the original helper. Qt warnings were directed to stderr for
the comparison.

The guest passed 62 focused GoogleTests and eight shortcut tests. Four
opt-in compositor smoke cases were skipped. Two managed sessions passed
the activation, ambiguity, pending, expiry, restart, freshness, terminal,
custom command, environment and logout checks. Two independent Release
stress boots each matched 240 requests to 240 starts. The unchanged
worker matched its two previous sanitizer sessions. The historical
allocator abort remains unattributed.

#### Diagnostic controls

Each cell below gives CD / DC in ms over 480 reuse requests per boot.
Startup ends just before the bus call. These instrumented distributions
describe each environment separately and do not determine qualification.

| Runtime and client | Median to main | Median to submission | Submission p95 from invocation | Acknowledgement p95 |
| --- | ---: | ---: | ---: | ---: |
| 9p Qt | 5.66 / 5.21 | 8.48 / 7.84 | 17.17 / 15.94 | 20.62 / 18.64 |
| 9p lightweight | 3.14 / 3.44 | 4.45 / 4.90 | 6.48 / 7.05 | 10.72 / 11.90 |
| Pinned 9p Qt | 3.48 / 3.34 | 5.07 / 4.82 | 12.88 / 11.58 | 14.80 / 13.78 |
| Pinned 9p lightweight | 1.24 / 1.25 | 1.75 / 1.76 | 2.07 / 2.27 | 10.32 / 10.71 |
| Local ext4 Qt | 2.14 / 2.08 | 2.83 / 2.80 | 11.30 / 10.82 | 11.98 / 11.62 |
| Local ext4 lightweight | 0.80 / 0.80 | 1.05 / 1.06 | 2.57 / 4.25 | 6.45 / 9.69 |

At the diagnostic shutdown marker on 9p, median process CPU time fell
from 2.91 / 2.89 ms to 1.22 / 1.11 ms. Median minor faults fell from
671 / 672 to 239 / 240 and voluntary context switches from 98 to 29.
Neither client recorded a major fault during these reuse requests.
Median involuntary switches fell from one to zero, though individual
client scheduling delays still reached 11.99 ms for the candidate.

The read-only virtio-blk image passed 611 runtime hash checks. Both
clients stayed under 20 ms on that image. QEMU used CPU 0 and its four
vCPUs used 2, 4, 6 and 8 on distinct physical cores in the separate
affinity control. Both controls reduced median startup. Neither isolates
a single library or explains every outlier. For example, the local Qt CD
boot still had 8.32 ms p95 client scheduling delay.

In the original diagnostic environment, Qt exceeded 20 ms 40 times in
960 requests and the candidate four times in 960. One candidate batch
missed p95 at 20.17 ms. In CD, the candidate's first two existing C
requests took 13.02 and 6.80 ms against a 5.87 ms median for the next
28. In DC they took 15.12 and 7.64 ms against 6.31 ms. The latter 28
included a 93.02 ms acknowledgement. All samples count.

Nine submission-to-reception gaps exceeded 20 ms in the 5,760 primary
diagnostic requests. The table gives individual gaps in ms, with zero-based
sequence numbers. Monitor time is relative to the client call. The final
column is the largest interval without an awake or about-to-block marker
within the gap.

| Runtime | Client and order | Path, batch, state, sequence | Gap | Monitor | Dispatcher gap |
| --- | --- | --- | ---: | ---: | ---: |
| 9p | Qt CD | C 2 workspace 17 | 72.49 | 0.08 | 71.93 |
| 9p | Qt DC | D 1 existing 0 | 176.88 | 0.14 | 176.69 |
| 9p | Qt DC | D 2 already 7 | 57.57 | 0.09 | 57.04 |
| 9p | Lightweight DC | C 1 existing 10 | 86.82 | 0.13 | 86.05 |
| Pinned | Qt CD | D 1 minimized 4 | 35.30 | 0.10 | 34.78 |
| Pinned | Qt DC | D 1 minimized 9 | 83.29 | 0.10 | 83.25 |
| Pinned | Qt DC | C 1 minimized 28 | 34.93 | 0.09 | 34.35 |
| Pinned | Lightweight CD | D 2 existing 4 | 35.30 | 0.13 | 34.77 |
| Pinned | Lightweight DC | D 1 minimized 20 | 84.11 | 0.17 | 84.07 |

The independent bus monitor saw all nine calls within 0.18 ms. Recorded
run-queue delay was below 0.5 ms for each of the broker and Shell main
thread in these snapshots. The catalog and fixture confirmed focus after
reception for transitions. The monitor can run before or after Shell,
so its timestamp cannot establish when Shell's connection became readable.
These gaps resemble the earlier 157.49 ms stall. Neither the historical
cause nor a particular blocking operation was established. No speculative
Shell remediation was tested.

#### Focused Release qualification

Four original 9p KVM boots used the same M13g.1 Shell and launch worker,
A–D warmups and M13g.2 independent inactivity precondition. The table
shows existing-window acknowledgement in execution order. Each batch
cell gives median / nearest-rank p95 / maximum / count above 20 ms for
30 requests, comparable to the historical table above.

| Client and order | Path | Batch 1 | Batch 2 |
| --- | --- | ---: | ---: |
| Qt CD | C | 8.45 / 18.01 / 35.78 / 1 | 8.98 / 13.85 / 15.57 / 0 |
| Qt CD | D | 8.43 / 15.53 / 18.29 / 0 | 7.55 / 11.20 / 68.26 / 1 |
| Lightweight CD | C | 4.34 / 9.67 / 151.79 / 1 | 4.58 / 5.50 / 6.23 / 0 |
| Lightweight CD | D | 4.26 / 5.02 / 5.23 / 0 | 5.99 / 7.86 / 8.23 / 0 |
| Lightweight DC | D | 4.80 / 9.73 / 11.92 / 0 | 4.82 / 6.43 / 7.41 / 0 |
| Lightweight DC | C | 4.88 / 10.68 / 11.18 / 0 | 4.24 / 5.60 / 6.26 / 0 |
| Qt DC | D | 12.47 / 19.34 / 28.59 / 1 | 9.86 / 13.64 / 15.41 / 0 |
| Qt DC | C | 8.07 / 29.64 / 30.06 / 7 | 8.24 / 11.80 / 12.47 / 0 |

All 32 candidate acknowledgement batches and 24 focus batches passed.
Worst p95 values for existing, minimized, different-workspace and
already-focused acknowledgement were 10.68, 9.63, 15.51 and 7.39 ms.
Confirmed focus peaked at 13.20 ms p95. Across both orders Qt had 12
acknowledgements over 20 ms and three focus confirmations over 50 ms.
The candidate had one of each, both C batch one sequence 24 in CD.
Acknowledgement took 151.79 ms, catalog confirmation 151.83 ms and
client activation 151.76 ms. There are no internal timings to assign
that Release outlier to a specific phase. In two Qt cases, the fixture
reported activation within 12 ms while catalog confirmation took over
210 ms. The catalog remains the confirmation endpoint.

#### Full Release qualification

All 1,234 measured rows including warmups followed the M13g.1 ordering.
All 480 reuse acknowledgements were within 20 ms and all 360 focus
transitions were within 50 ms. Worst confirmed p95 was 11.84 ms. The
table gives acknowledgement p95 in ms for batches one and two.

| Scenario | B | C | D |
| --- | ---: | ---: | ---: |
| Existing | — | 14.43 / 5.18 | 13.65 / 4.88 |
| Minimized | — | 5.29 / 6.11 | 4.86 / 6.22 |
| Different workspace | — | 5.59 / 10.29 | 8.56 / 6.38 |
| Already focused | — | 5.85 / 10.15 | 4.72 / 5.86 |
| New | 62.69 / 63.70 | 218.36 / 211.76 | 56.61 / 51.68 |
| Interleaved new | 64.46 / 63.75 | 264.85 / 250.52 | 51.64 / 53.90 |
| Terminal wrapper | 70.39 / 63.94 | — | 53.15 / 51.42 |
| Custom | 39.78 / 39.61 | — | — |

Both native paths passed the required 100 ms launch gate. Ordinary and
terminal launches missed the preferred 50 ms p95 in both orders. Direct
native custom commands met it. Matched median gains use 30 rounds per
order and 5,000 bootstrap draws with seed 13.

| Change | ABCD gain % [95% interval] | DCBA gain % [95% interval] |
| --- | ---: | ---: |
| A to B | 76.55 [75.29, 77.05] | 79.99 [77.26, 81.52] |
| C to D | 80.17 [78.00, 82.84] | 78.12 [77.23, 80.93] |
| B to D | 22.51 [12.51, 32.60] | 19.27 [−2.41, 24.54] |

D was slower than B in five forward and ten reverse rounds out of 30.
The reverse B to D interval crosses zero. The gain improved over
M13g.1's −0.48% reverse median but still fails the original confidence
rule. This comparison includes launch backend and routing effects.
It cannot isolate the cost of the client.

Five fresh boots per changed path gave cold acknowledgement median /
p95 / maximum of 252.74 / 256.15 / 256.15 ms for C and 28.00 / 33.98 /
33.98 ms for D. Rechecked M13g.1 B gave 29.79 / 40.19 / 40.19 ms.
With five samples p95 selects the maximum. Only C exceeded 100 ms,
in all five boots. The 100 ms requirement applies to native paths.

After C and D launched short-lived applications, paired guests settled
for 15 seconds and recorded three 60-second idle intervals. Shell used
0.29 CPU seconds in total in each guest, with 2,045 Qt and 2,041 candidate
wakeups. Both bus monitors counted 25, 46 and 4 lines with no activation
traffic. Total guest process counts stayed at 131 and 134 respectively.
Separate paired boots found identical settled userspace process names
and counts, with no additions after activation. The original three-process
difference remains unattributed. No client remained running. Review found
no new persistent cache or polling.

#### Decision and evidence

Keep production dispatch unchanged. The client reduced startup in both
orders. Investigate variance in the B to D paired launch comparison and
trace what occupies the Shell dispatcher during delayed activations
before proposing integration. The isolated long gaps warrant follow-up
even though the reuse p95 gates passed.

The disposable implementation, build commands, raw sessions and checksums
are under `build/m13g3`. The checkpoint is `progress.md`. The independent
audit reproduced 158 full and cold series covering 1,339 responses and
six confidence intervals. The matrix SHA-256 is
`1d485c3e67a0e29494eefcccbac2a163e4dab4ab33b8372b4621334c61a090c7`.
The `*.independent` and `*.stats` files cover each focused batch,
including medians, nearest-rank p95, maxima and threshold counts.
Diagnostic summaries also separate the first two requests from the
remaining 28. The `*.stalls` records identify individual exceedances
with catalog and fixture events. The session ledger is `sessions.tsv`.
The broader `exceedances.jsonl` index includes launches and warmups,
where reuse thresholds do not apply.

An early diagnostic boot stopped while enumerating processes. The first
local image lacked keyboard data and the second lacked portal services.
Those sessions are separate from the matched controls. In the original
9p diagnostics, 32 requests completed before a monitor timestamp was
captured in the per-request snapshot. All threshold exceedances had
monitor coverage. Subsequent controls recorded monitor traffic separately
and joined it by unique sender. No diagnostic samples contributed to
Release qualification.

### M13g.4 native launch variance and Shell dispatch stalls

Keep the lightweight client experimental, defer M13h and keep PA-15 open.
The native comparison is sensitive to systemd job duration. Separate
traces confirmed that notification icon lookup can block Shell reception.
Neither disposable Shell change fixed that stall. The historical allocator
abort remains independently unresolved.

#### Native launch diagnostics

Nine independent local KVM boots used the M13g.3 4-vCPU, 2 GiB,
read-only 9p environment. We checked the previous Release and diagnostic
payloads against the M13g.3 hashes and kept its traced lightweight client.
The diagnostic Shell and shortcut rebuild added timestamps around worker
scheduling, manager queries, subscription, submission and callback delivery.
Each boot started measuring at readiness, without additional warmup.

Each cell gives the median B to D gain in percent, its 95% paired bootstrap
interval and D losses in parentheses. Each order has 30 matched rounds.
Original ran ABCD then DCBA. Alternating ran BD then DB in each round.
Isolated ran 30 B then 30 D, followed by 30 D then 30 B, matching by
index within each batch. Isolated pairs are farther apart in time.
Independent resampling with seed 13 and 5,000 draws reproduced all 18
intervals and the six prior Release intervals.

| Boot | Forward | Reverse |
| --- | ---: | ---: |
| Original 1 | 24.05 [22.11, 30.95] (4) | 23.55 [20.83, 27.50] (3) |
| Original 2 | 29.00 [20.97, 32.75] (1) | 29.60 [20.10, 35.12] (1) |
| Original 3 | 31.95 [19.27, 39.90] (1) | 24.65 [15.04, 29.92] (6) |
| Alternating 1 | 23.82 [18.05, 34.59] (7) | 25.92 [21.41, 33.00] (4) |
| Alternating 2 | 24.04 [16.93, 35.33] (1) | 30.17 [22.28, 33.74] (2) |
| Alternating 3 | 31.12 [19.57, 35.66] (4) | 24.16 [19.30, 29.59] (2) |
| Isolated 1 | 25.05 [13.38, 33.19] (2) | 43.18 [38.12, 47.54] (0) |
| Isolated 2 | 19.93 [4.81, 28.48] (8) | 2.57 [−3.30, 17.62] (13) |
| Isolated 3 | 35.68 [29.81, 40.80] (3) | 38.46 [31.06, 47.57] (0) |

D lost 31 of 270 pairs in each direction. Forward and reverse losses
were 6 / 10 in the original order, 12 / 8 alternating and 13 / 13 isolated.
D's median acknowledgement ranged from 25.04 to 25.84 ms grouped by
preceding path. The isolated reverse miss shows that neither A nor C
is necessary. The three boots per comparison do not establish the absence
of order effects or explain individual historical samples.

| Diagnostic phase in ms | B median / p95 | D median / p95 |
| --- | ---: | ---: |
| Invocation to main | 7.37 / 11.22 | 2.35 / 3.49 |
| Client profile read and validation | 0.14 / 0.22 | 0.14 / 0.20 |
| Desktop resolution to launch request¹ | 0.13 / 0.19 | 0.05 / 0.08 |
| Queue to worker start | 0.09 / 0.20 | 0.02 / 0.06 |
| Subscribe to submission | 0.09 / 0.16 | 0.06 / 0.11 |
| StartTransientUnit call | 1.61 / 2.52 | 1.70 / 2.55 |
| Submission reply to observed job completion | 18.37 / 26.70 | 17.34 / 26.92 |
| Worker return to callback | 0.03 / 0.08 | 0.03 / 0.09 |
| Client shutdown marker to caller return | 3.60 / 4.38 | 1.30 / 1.60 |
| Full acknowledgement | 35.38 / 51.67 | 25.21 / 36.54 |

¹ B spans environment capture to launch. D spans Shell profile check
to resolved identity. The table shows selected intervals over all 540
requests per path.

In 59 of 62 losses D's additional job wait exceeded its entire deficit.
Two more deficits of 18.01 and 11.68 ms included 17.04 and 11.63 ms
of extra job wait plus 1.43 and 1.48 ms of extra submission time.
The remaining D response took 221.69 ms, including 197.45 ms between
worker return and callback. Its boot lacked event tracing, so its
specific cause remains unknown. Every sample counts.

An independent alternating boot matched 120 transient units by name.
The monitor's JobNew to JobRemoved interval tracked the worker's
post-submission wait with Pearson correlations of 0.9996 for B and
0.9999 for D. The p95 difference from monitored removal to worker
observation was 0.11 / 0.09 ms. Either observer can run first. This
locates the variance in the job lifetime, which includes process startup
and scheduling. The underlying reason for differing job durations
remains open.

#### Shell dispatch

Nine further boots joined Activate monitor records by sender to Qt event
delivery, main-thread scheduler switches and syscall traces. Normal runs
covered all four reuse states in CD or DC order. Sustained already-focused
runs increased overlap with timers. Each batch retained 30 requests.
Stack sampling adds overhead. These timings identify overlapping operations
and cannot establish the duration or cause of a historical stall.

In the first DC run a 148.66 ms single-shot timer spent 122.56 ms in
3,741 filesystem metadata checks. No activation overlapped that long
wait. Two subsequent runs sampled filesystem call stacks and caught both
notification transitions blocking requests. Times below are in ms from
client submission, with the full enclosing event duration shown separately.

| Run and request | Monitor | Shell reception | Enclosing timer | Main-thread CPU |
| --- | ---: | ---: | ---: | ---: |
| CD, C workspace 2/5 | 0.10 | 272.45 | 282.35 | 79.37 |
| CD, D workspace 2/27 | 0.07 | 96.37 | 96.95 | 16.02 |
| Sustained D already 8/9 | 0.46 | 245.71 | 249.21 | 79.92 |
| Sustained C already 5/9 | 0.13 | 127.99 | 127.63 | 15.98 |

The delayed idle-daemon check in `IdleService::detectDaemon` posts a
notification. Its toast synchronously searched the icon theme for
`dialog-information` and `dialog`. The later unread transition searched
for `notifications-unread`. In CD the timers spent 194.61 and 86.39 ms
in `newfstatat`. The dispatcher delivered the activation after the
timer returned. Portal and media callbacks immediately before reception
took microseconds. The guest traces recorded no kernel buffer loss.

Two disposable QML trials used the installed asynchronous icon provider.

- Enabling it on the toast and unread indicator still left 3,741 metadata
  checks during the toast event. A sustained request waited 218.87 ms.
  A separate DC request waited 47.71 ms during a timer blocked on a futex.
- Assigning the fallback after component completion also removed the
  synchronous toast search. The CD toast event fell to 27.75 ms, but the
  next provider timer waited 139.50 ms for a mutex. Reception still took
  138.06 ms for C and 52.13 ms for D during the two transitions.

A final ownership trace matched the mutex address and timestamps. Icon
workers held the selection lock inside `HnIconImageProvider::resolveAsset`
and `IconThemeContext::resolve` for 85.53 and 71.51 ms. The main-thread
`HnIconProvider` timer waited in `Holonight::artworkRevision()` for
85.06 and 70.91 ms on that same lock. Requests waited 104.36 and
57.13 ms. Moving filesystem work to a worker still lets that work
block the dispatcher.

Prioritize a nonblocking revision check during background icon selection,
preserving theme invalidation and fallback behavior. Verify both the
notification and unread transition under contention before advancing
another candidate. The synchronous process and service probes in the
idle-daemon check also merit measurement after lock contention is removed.

#### Qualification and evidence

Neither trial resolved the blocking path. No changed implementation
advanced to correctness, managed-session, concurrency, sanitizer or
Release requalification. The M13g.3 reverse B to D lower bound of
−2.41% still fails. Retain the 20 ms acknowledgement and 50 ms confirmed
focus p95 limits, native launch p95 below 100 ms with 50 ms preferred,
and at least 5% paired median gain with a positive lower bound in both
orders. No diagnostic result replaces a Release sample.

`build/m13g4/sessions.tsv` indexes 19 independent boots with 1,440
launches, 120 manager-control launches and 6,240 reuse requests.
The raw logs, JSONL, kernel and event archives, source snapshots,
patches and checksums remain there. See `results`, `intervals`,
`phases.jsonl`, `summary`, `jobs.results`, `*.events`, `*.stalls`
and `symbols` for the calculations and attribution.

## Shell idle and interaction

Use the [Shell sampler](../shell-profiling.md) through the following commands.
Build Desktop with `scripts/wm.sh build` first. The headless runner requires
a disposable home and private bus, checks the effective binding in each
state and leaves the physical session alone.

```sh
isolated=holonight-shell/scripts/run-isolated-test.py
python3 "$isolated" python3 scripts/m13d-shell.py "$b/candidate" managed --diagnostic
for state in managed unmanaged restored; do
  python3 "$isolated" python3 scripts/m13d-shell.py "$b/candidate" "$state" || exit 1
done
python3 scripts/m13d.py idle managed "$shell_pid" "$compositor_pid" --settings "$settings_pid"
```

Use a fresh private session per state to stay below the isolated runner's
1,800-second timeout. The restored state repeats the original enabled
fixture after the disabled observation. The diagnostic option also runs
`inotifywait` against the disposable shortcut file. Compare its epoch
timestamps to the sampler's first settled sample.

The last command observes an already prepared session. Repeat with
`unmanaged` and `restored` only after the tester changes state. Match visible
windows, focus, popups, services and output configuration. Settle 60 seconds
then sample every 10 seconds for 600 seconds. Investigate repeated CPU
differences above 0.5 points of one logical core or continuing RSS growth
above 5 MiB. Check PSS, DRM engine deltas and per-thread CPU. Missing
scheduler wakeup counters are null. Context switches are a separate metric.

For the physical comparison leave Settings on Shortcuts with empty search
and no pending edits. Keep the same processes through both saves. Pass the
three printed JSONL paths in observation order to
`python3 scripts/m13d.py idle-report "$managed" "$unmanaged" "$restored"`.
Each process gets ten one-minute rows and a full-run row (`minute` is null).
Positive differences mean higher CPU than unmanaged. Thread counters cover
threads present at both endpoints. GPU deltas require continuous engine
counters. The sampler checks configuration and output at each run boundary.
The report checks process identities, binaries, display, power and profile,
including byte-for-byte restoration of the recorded configuration.

A passive 60-second live diagnostic of the installed Shell measured 4.08%
of one core, compositor 5.70%, unchanged Shell RSS. Main thread, busiest
render thread and D-Bus used 98, 66 and 30 CPU ticks respectively. Scheduler
wakeups were unavailable. This sample cannot isolate management. The
[configuration watcher](../../holonight-shell/integrations/labwc/src/LabwcConfigWatcher.cpp)
uses file and directory events with single-shot debounce. It retries while
the adapter is busy. No change to icon monitoring or subscriptions was
justified.

### Physical Desktop retest

On 2026-12-29 the updated installation **did not reproduce the sustained CPU penalty**.
The tester confirmed Shortcuts readiness and controlled both saves. All
three captures contain 61 snapshots after settling. The same Shell, Settings
and labwc processes ran throughout (executable SHA-256 prefixes
`cc0c927e9f73`, `01bdb7de486e`, `82e32a4911ca`). Qt 6.12.1, HoloNight
platform theme, AC, powersave, i915 render counters, eDP-1 at 2560 × 1600,
240.001 Hz, scale 1.25, adaptive sync off. Only the profile and runtime
rc.xml checksums changed in B. The parsed profile differed only in
`enabled`. All six checksums matched A before and after C.

| Process | A / B / C core % | A / B / C RSS Δ KiB | A / B / C PSS Δ KiB | A / B / C GPU render ms |
| --- | --- | --- | --- | --- |
| Shell | 1.798 / 1.943 / 1.997 | +14280 / +3164 / +2284 | +17032 / +3164 / +2284 | 2.4 / 181.5 / 263.6 |
| Settings | 0.047 / 0.085 / 0.075 | −4068 / −168 / +64 | −1316 / −168 / +64 | 0 / 3.3 / 3.7 |
| labwc | 6.007 / 6.087 / 6.093 | 0 / 0 / 0 | 0 / 0 / 0 | 18473 / 18689 / 18777 |

Shell differed from B by −0.145 and +0.053 percentage points. Median
one-minute CPU was 1.800 / 1.800 / 1.817%. Totals retain short rendering
bursts in B (570–580 s) and C (500–520 s). Shell reached 3.25% and 3.78%
in those minutes and returned to baseline. Settings and labwc also showed
activity. The source of these bursts is unknown. Shell main-thread ticks
were 463 / 476 / 483 and D-Bus ticks 328 / 331 / 329 at 100 Hz.
Persistent Shell threads recorded 227952 / 235664 / 239194 voluntary and
1172 / 1170 / 1220 involuntary switches. No sustained difference crossed
0.5 points. No application change or candidate benchmark was warranted.

Shell RSS rose 13.9 MiB in A, mostly anonymous memory by cgroup counters,
then held at 510832 KiB for the final four minutes. It started B at
550576 KiB and C at 556280 KiB. B was flat for nine minutes and C varied
by only 4 KiB in the first eight. Both later steps coincided with rendering.
There was no continuing idle growth above 5 MiB. The higher retained
footprint across unsampled transitions remains unexplained. These runs
cannot establish long-term memory stability or attribute the steps to saves.

Separate `inotifywait` watches on the saved profile and installed shortcut
helper found no periodic access. B was quiet for 60 seconds. After C,
three profile open/read pairs occurred in one second, followed by 60
quiet seconds and an independent 120-second watch with no events. No
helper opens were observed. These watches cannot identify the reader
or detect metadata-only checks.

### Ten-minute observations

The staged Shell and compositor hashes were invariant across the three
1280 × 720 software runs. Each includes 61 snapshots spanning 600 seconds
after 60 seconds of settling. The isolated runner originally cut off the
third pass at 410 s. Discard that partial file. Only its full replacement
in a fresh disposable session is included below.

| State | Shell core % | Compositor core % | Shell RSS change KiB | Main thread ticks |
| --- | ---: | ---: | ---: | ---: |
| Managed | 0.135 | 0.002 | +260 | 78 |
| Unmanaged | 0.137 | 0.000 | +260 | 79 |
| Restored | 0.133 | 0.000 | +268 | 77 |

No management-specific regression appeared in this fixture. RSS rose
about 40 KiB/min during the later minutes in **all three** states. This
is below the 5 MiB investigation threshold but no plateau was demonstrated.
D-Bus thread CPU deltas rounded to zero. The unavailable system bus produced
133 failed `ListInhibitors` calls over the restored lifetime, consistent
with the existing five-second [suspend inhibitor timer](../../holonight-shell/libs/holonight-services/src/SuspendInhibitorService.cpp).
This is independent of shortcut management. There is no attribution of
RSS growth to that timer. A separate file watch observed one startup
open and read and no access in the 20 settled seconds.

The verified shortcut in the disposable Desktop used Super+Ctrl+F12.
Discard the first Super+A experiment because of a native maximize conflict.
In separate short diagnostics (5 s settle, 20 s sample), staged Shell used
0.15 / 0.10 / 0.10% managed, unmanaged and restored, with flat RSS.
Bar and background counters were 10 and 1 at both 10 and 20 s. The test
has no real system bus, PulseAudio, GPU composition or portal services.
It cannot explain the historical 3.50 / 1.79 / 3.67% live split.
Launcher toggle and sidebar open CLI acknowledgements ranged from 15.7 to
33.2 ms. They do not time visibility. A separate diagnostic recorded RSS
before and after ten pairs of launcher toggles, 600 ms apart. RSS went
from 180,744 KiB to 230,892 after one pair, 238,708 after five and
238,776 after ten. Most growth was during initial use. The last five
pairs added 68 KiB. This does not identify ownership of the retained memory.

### Shell interaction fixture

Run against the compiled Shell QML and test services. The extra fixture
creates 120 deterministic entries, opens and searches, sends 25 Down keys,
checks that the viewport moved and verifies Return's target over ten opens.
It measures Qt Test rendering waits and synthetic key injection. The fake
service does not index desktop files. Use the installed icon data for
functional reruns. The minimal isolated runs logged missing icon warnings.

```sh
for style in Holonight Fusion; do
  for file in tests/fixtures/m13d/tst_Launcher.qml \
    holonight-shell/tests/qml/tst_{LauncherInput,WindowManagement,ActiveWindow,AudioPopupRedesign,NetworkPopupPolish,Bluetooth,RightSidebarSharedControls}.qml; do
    python3 "$isolated" env QT_QUICK_CONTROLS_STYLE="$style" QT_SCALE_FACTOR=1.25 \
      QML_IMPORT_PATH=/usr/lib/qt6/qml "$b/shell/tests/test_holonight_compiled_controls" -input "$file"
  done
done
```

At 1.25×, median open / search / 25-key traversal including test delays was
18 / 4 / 1,144 ms for Holonight and 17 / 6.5 / 1,129.5 ms for Fusion.
Launcher input, window management, active window, audio, network and
Bluetooth functional fixtures passed in both styles. The sidebar SVG test sampled logical (110, 24) in a device-pixel
capture at 1.25×. It saw the background instead of the artwork. The test
now uses Shell's existing device-aware capture of the icon itself. Both
styles passed at 1, 1.25, 1.5 and 2×. No changes to selection, asynchronous
updates, popup ownership or buffers.

For individual interactions append `-o "$PWD/$b/$style-$filebase-$round.xml,xml"`
and the following test selectors to the invocation for each corresponding
QML file. Set `filebase` to the file name without its extension. Use both
WindowManagement selectors together. Repeat six times, alternating style
order. Read each successful TestFunction's Duration in ms. Values include
setup, test waits, assertions and cleanup. They cannot measure input to
physical presentation.

| Selector | Holonight median | Fusion median |
| --- | ---: | ---: |
| `WindowManagement::test_keyboardSelectionAndActivationDismissal` | 15.23 | 14.93 |
| `WindowManagement::test_groupChooserAndRightClickMenu` | 24.56 | 23.91 |
| `AudioPopupRedesignQmlTests::test_device_sections_expand_and_collapse_independently` | 43.88 | 46.09 |
| `NetworkPopupPolish::test_actions_use_shared_delegates_and_preserve_signals` | 26.96 | 27.01 |
| `Bluetooth::test_initialFocusAndReopen` | 35.73 | 51.55 |
| `ComponentInstantiationTests::test_sidebar_keeps_viewport_and_footer_fixed_through_navigation_and_reopen` | 675.40 | 635.16 |

The final row uses `tst_component_instantiation.qml`. Six of twelve initial
checks compared exact drawer geometry after a fuzzy comparison accepted a
slide value near zero. Waiting for exactly zero retained the geometry
assertions and passed all twelve repeats. QML lint passed with import
warnings for Authentication and Presentation, including BarFrame.

## Settings

Use a fresh archive so unrelated Settings work stays outside the baseline.
The preparation script modifies only the disposable fixture. Keep the
original two style tests as independent checks. Run once with
`--diagnostic` to count delegate creation, destruction, reuse and height
changes. Height changes are a layout proxy. Rebuild without the flag
before comparing latency. Both builds use the actual Shortcuts page.
The runner disables import tracing and the associated origin regex for
timing while retaining plugin checks and functional assertions.

```sh
revision=$(git rev-parse HEAD:holonight-settings)
src="$b/settings-src-${revision:0:7}"
mkdir "$src"
git -C holonight-settings archive "$revision" | tar -xC "$src"
cmake -S "$src" -B "$b/settings" -G Ninja -DBUILD_TESTS=ON -DCMAKE_BUILD_TYPE=Release
cmake --build "$b/settings" --target settings_controls_acceptance
ctest --test-dir "$b/settings" -R '^settings_controls_(default|environment)$'
python3 scripts/m13d-settings.py --revision "$revision" --diagnostic
cmake --build "$b/settings" --target settings_controls_acceptance
measure_settings() {
  M13D_VARIANT="$1" M13D_REPORT="$PWD/$2.csv" \
    python3 "$src/tests/check_settings_startup.py" \
    "$b/settings/apps/settings/settings_controls_acceptance" /usr/lib/qt6/qml default \
    --acceptance --evidence-dir "$2" >"$2.log" 2>&1
}
if [[ ${revision:0:7} == 629c07d ]]; then export M13D_BUFFER=640; else unset M13D_BUFFER; fi
for i in 0 1 2 3 4; do measure_settings "$i" "$b/diag$i" || tail "$b/diag$i.log"; done
python3 scripts/m13d-settings.py --revision "$revision"
cmake --build "$b/settings" --target settings_controls_acceptance
mkdir "$b/rounds"
for i in 0 1 2 3 4; do measure_settings "$i" "$b/rounds/1-$i" || tail "$b/rounds/1-$i.log"; done
for i in 4 3 2 1 0; do measure_settings "$i" "$b/rounds/2-$i" || tail "$b/rounds/2-$i.log"; done
python3 scripts/m13d.py settings-report "$b/rounds"
M13D_RETENTION=1 measure_settings 0 "$b/retention"
```

### Initial redesign at b6d6506

The umbrella advanced to Settings `629c07d` during the investigation.
Use `revision=b6d6506` with a separate build and results directory for
these original measurements. Each pass pairs six cycles by index within a fresh process per variant.
Sum synchronous elapsed time through forced layout for broad search
(`a`), wheel, six Page Downs, end positioning, Home, `launcher` and clear.
Process CPU is recorded separately. Exclude waits. Results are a screen
for candidates, with correlated cycles within each process. Do not
interpret them as six independent process launches or presentation times.

| Variant | Created / destroyed / reused | Median cycle ms, forward / reverse | Paired gain % and 95% interval, forward / reverse |
| --- | ---: | ---: | --- |
| V0 existing | 329 / 320 / 0 | 86.85 / 90.16 | reference |
| V1 reuse | 214 / 200 / 113 | 73.75 / 71.81 | 16.51 [−9.63, 21.51] / 17.93 [1.08, 31.23] |
| V2 640 logical pixels | 350 / 341 / 0 | 81.84 / 83.59 | 6.93 [2.95, 11.02] / 4.18 [−9.67, 8.38] |
| V3 viewport | 341 / 332 / 0 | 90.66 / 87.25 | −1.04 [−34.37, 3.22] / −0.47 [−18.90, 19.78] |
| V4 viewport and reuse | 217 / 200 / 127 | 73.03 / 68.16 | 16.43 [−4.37, 26.23] / 18.81 [8.30, 31.84] |

V3 created fewer objects than V2 and had lower end-position CPU in
diagnostics, so it supplied V4's buffer. Set `M13D_BUFFER=640` to test
the other combination. All ten timed fixtures passed. No candidate cleared
both gates. Keep V0. The unmodified default-style fixture and diagnostic V2
also emitted an intermittent null width diagnostic at `ShortcutKeys.qml:41`.
Fusion passed. Track it separately from timings.

V0 maxima across the two passes were 30.73 ms for broad search and
11.32 ms for launcher search. Page navigation took 224 / 221 ms, expansion
19.30 / 19.66 ms, editor invocation 2.08 / 2.02 ms, recorder open
0.86 / 0.81 ms, chooser readiness 0.81 / 0.81 ms and conflict comparison
2.53 / 2.47 ms. These are fixture endpoints. A tester still needs to
judge visible recording feedback. The harness checks alternative labels,
keyboard focus, context menus, expansion restoration, theme changes and
dialog actions.

### Revised list at 629c07d

Repeated both orders on the new pin. The 640-pixel buffer created fewer
delegates than a viewport and used less CPU in the diagnostic screen, so
V4 used 640. The counts below cover the six cycles through the final clear.
The last count is height changes. Exclude runs with a failed functional
check even when the CSV contains all six cycles.

| Variant | Created / destroyed / reused / height changes | Median cycle ms, forward / reverse | Paired gain % and 95% interval, forward / reverse |
| --- | ---: | ---: | --- |
| V0 existing | 391 / 379 / 0 / 782 | 99.82 / 98.47 | reference |
| V1 reuse | 58 / 24 / 396 / 323 | rejected | key label check failed twice |
| V2 640 logical pixels | 408 / 396 / 0 / 816 | 105.03 / 100.63 | −5.32 [−29.46, 17.49] / −1.56 [−11.75, 17.98] |
| V3 viewport | 444 / 432 / 0 / 888 | 123.06 / 124.82 | −17.85 [−34.66, −0.22] / −16.30 [−37.59, 9.55] |
| V4 640 and reuse | 61 / 24 / 347 / 279 | rejected | key label check failed twice |

Keep V0. V2 slowed broad search by 26–27% and V3 slowed Home by 39–42%.
Recycling failed the unbroken Ctrl / Return keycap assertion with and
without diagnostic counters. Investigate visibility, geometry and pooled
item lookup before revisiting reuse. V0 passed default and Fusion.
Maximum broad and launcher searches took 30.99 and 11.94 ms. Navigation
took 242.80 / 242.21 ms, expansion 11.88 / 14.79 ms, editor invocation
18.87 / 14.55 ms, recorder open 0.88 / 0.79 ms, chooser readiness
0.83 / 0.90 ms and comparison 6.88 / 7.13 ms.

In a separate V0 process, RSS at 0, 5, 10, 15 and 20 round trips from
Shortcuts to About and back measured 223,532 / 225,564 / 226,844 /
226,396 / 227,484 KiB. The last sample was 3,952 KiB above start.
This short check cannot establish a long-term plateau.

## Files, Viewer, Screenshot and Desktop

Build the native component fixtures. The Wayland runner starts headless
Sway in a private runtime, maps installed binaries by PID and polls the
private compositor tree at 5 ms intervals plus IPC overhead. It never
captures the user's screen. The first mapping per workload has a fresh
application cache. Kernel and shared caches are not flushed. Six warm
rounds reverse the order on alternate cycles. Mapping cannot establish
that directory enumeration or an image decode finished.

```sh
for app in files viewer; do
  cmake -S "holonight-$app" -B "$b/$app" -G Ninja -DBUILD_TESTING=ON -DCMAKE_BUILD_TYPE=Release
  cmake --build "$b/$app" --target "$app-smoke"
done
python3 "$isolated" python3 scripts/m13d-wayland.py
```

| 1920 × 1080, Pixman and software Qt Quick | First ms | Warm median ms |
| --- | ---: | ---: |
| Settings unmanaged | 167.71 | 180.22 |
| Settings managed | 159.90 | 180.01 |
| Files, 20 entries | 235.02 | 229.19 |
| Files, 12,000 entries | 236.86 | 233.78 |
| Viewer, 3840 × 2160 gradient | 178.60 | 163.01 |
| Screenshot launcher | 140.15 | 111.78 |
| Screenshot Screen through PNG file exit | 114.19 | 139.66 |

These are installed-binary measurements. The final row includes startup,
acquisition and export, with dimensions checked separately. The headless
Settings difference was within 10%. It cannot qualify a physical session.

### Storage and image work

The Files Wayland fixture uses the existing viewport buffer and presses
keys while real batches arrive. For 12,000 entries first rendered content
was 99.88 ms, load 711 ms, maximum frame gap 36.62 ms, maximum input
36.27 ms and watcher refresh 494 ms. It observed 14 frames, 18 keys
and 1,784 logical pixels of movement. A concurrent build invalidated
the initial 244 / 324 / 296 ms first-frame, gap and input readings.
The clean repeat passed all three component limits.

The [Files preview fixture](../../holonight-files/tests/preview_performance_test.cpp)
and [Viewer workflow](../../holonight-viewer/tests/release_performance_test.cpp)
require system MIME definitions and the installed Images sandbox. Keep
the application bus private but pass the host runtime directory for
transient systemd scopes. On this host Viewer needs the explicit managed
runtime under `/usr` because the build default was `/usr/local`.
Missing MIME data, an unreachable scope manager or a missing bundle
invalidates the run. Do not substitute in-process codecs.

```sh
image_fixture() {
  python3 "$isolated" env XDG_RUNTIME_DIR="$XDG_RUNTIME_DIR" XDG_DATA_DIRS=/usr/share "$@"
}
files_fixture() {
  image_fixture FILES_PREVIEW_PERFORMANCE=1 FILES_PERFORMANCE_FIXTURES="$PWD/$b/preview" \
    "$b/files/tests/files-smoke" "--gtest_filter=$1" "--gtest_output=json:$b/$2.json"
}
files_fixture PreviewPerformance.GenerateFixtures generated
files_fixture 'PreviewPerformance.CacheReuse:GridThumbnails.*' cache
files_fixture 'PreviewIntegration.*:PreviewPerformance.ResizeQuickLook:PreviewPerformance.SelectionPressure' pressure
image_fixture VIEWER_PERFORMANCE=1 "$b/viewer/tests/viewer-smoke" \
  --image-runtime /usr/libexec/holonight-images/runtime \
  '--gtest_filter=ReleasePerformance.LargeWorkflow:ReleasePerformance.RepeatedNavigation:ViewGeometry.AnchoredZoomAndPanConstraints' \
  "--gtest_output=json:$b/viewer.json"
```

- Files median adequate-pixel notifications across six 24 MP fixtures
  took 222.85 ms cold, 125.58 ms from disk and 0.18 ms in memory.
  Disk and memory reuse added no full decode attempts. Quick Look resize,
  grid thumbnails, replacement, navigation and pressure passed. Pressure
  RSS stabilized at 118,992 KiB. Maximum GUI timer gap was 6.02 ms.
- Viewer opened an 8000 × 4000 PNG in 386 ms, navigated in 385 ms,
  copied in 567 ms and encoded the separate PNG sample in 545 ms.
  Twenty warm selections took 580 ms. Three pressure cycles over twelve
  images took 5,319 / 5,349 / 5,393 ms and each ended at 133,508 KiB RSS.
  Maximum GUI timer gap was 11 ms. Anchored zoom and pan geometry passed.
  These costs include sandbox and storage work. GUI timer gaps are
  scheduling observations, not physical presentation.

### Screenshot and Desktop fixtures

Use the [Screenshot procedure](../../holonight-screenshot/docs/performance-v0.2.0.md)
for frame-paced physical follow-up. Keep application and diagnostic
binaries separate. The normal PNG output, region overlay and editor tests
passed. The isolated diagnostic copy adds a deterministic 4K editor
workload and times the existing area-selection fixture with mock acquisition.

```sh
mkdir "$b/screenshot-src"
git -C holonight-screenshot archive HEAD | tar -xC "$b/screenshot-src"
python3 scripts/m13d-screenshot.py
cmake -S "$b/screenshot-src" -B "$b/probe-shot" -G Ninja -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON
cmake --build "$b/probe-shot" --target editor-test region-overlay-test
python3 "$isolated" "$b/probe-shot/tests/editor-test" measureHistory
for i in {1..12}; do
  python3 "$isolated" env QT_QUICK_CONTROLS_STYLE=Basic \
    "$b/probe-shot/tests/region-overlay-test" selectionActions:return
done
python3 "$isolated" env WLR_BACKENDS=headless WLR_RENDERER=pixman BENCHMARK=1 \
  python3 holonight-wm/t/decorations.py build/wm/labwc "$b/desktop"
```

Discarding two warmups left ten samples each. Median overlay readiness
through the test's polling wait took 108.74 ms and the synthetic selection
gesture took 2.72 ms. In the editor, drawing and editing a rectangle with
40 width changes and undo/redo took 0.036 ms, rendering took 1.53 ms and
PNG encoding to memory took 133.38 ms. Each decoded PNG matched the
rendered image. These figures exclude storage and physical presentation.

The [Desktop fractional decoration fixture](../../holonight-wm/docs/fractional-decorations.md)
used two headless outputs at 1.25× and 320 pointer steps per operation.
Movement used 0.16 CPU seconds in 3.47 seconds and resizing used 0.24
in 3.54 seconds, including waits and capture overhead. Final geometry
checks passed and RSS ended 8 KiB above start. This is a compositor
baseline, separate from the shared Qt applications.

## PA-15 status and handoff

Keep physical login, shortcut management changes, service replacement and
recovery under tester control. Do not restart the current Shell. For each
real login record the session and inventory, run the native helper acceptance
command twice independently, then capture managed, unmanaged and restored
idle runs. Record the actual launcher backend, window and popup state,
monitor, refresh, style, appearance, font and power conditions for each.
Do not transfer results across compositors or treat a private Sway instance
as stock Sway session acceptance.

| Physical session | Dispatch | Idle and memory | Settings, feedback and background activity |
| --- | --- | --- | --- |
| HoloNight Desktop | [Installed helper missed p95 target](#installed-desktop-dispatch) in batch 1 | Live CPU retest passed. RSS plateaued after steps. | Repeat startup, search and feedback after redesign. |
| Hyprland | Pending | Pending | Pending |
| Sway | Pending | Pending | Pending |
| Stock labwc | Pending | Pending | Pending |

For each session time first and warm Settings display from process spawn
with a consistent endpoint, then compare like-for-like managed and unmanaged
medians (≤10% overhead). Check search below 50 ms, immediate recorder
feedback, keyboard and pointer traversal, assignment identity after scroll,
focus restoration and repeated dialogs. Exercise default and Fusion, dark
and light, fractional scaling and larger fonts. Observe file access and
helper creation separately from timings. Require no settled periodic
shortcut polling, no sustained CPU penalty, stable memory and two successful
30-launch p95 results strictly below 100 ms.

M13d retains the pending session evidence and historical PA-15 failures. M27 owns
broader cross-device frame pacing, multi-monitor GPU composition, launcher
indexing and icon costs, list tuning beyond confirmed candidates, image
transport and cache policy, Screenshot export optimization and long-term
regression tracking. Keep overall M13 open.
