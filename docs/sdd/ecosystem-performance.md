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

### M13g.1 native launch follow-up

Keep the worker experimental and defer M13h. The revised native paths
met the required launch limit in both batches. Shell path D missed the
20 ms existing-window acknowledgement limit in the first batch. PA-15
remains open. All changes to the worker and harness stayed in the
disposable build tree.

AddressSanitizer reproduced a use-after-free during concurrent Qt D-Bus
signature resolution in the earlier dynamic worker. The revised worker
resolves six custom signatures before dispatching concurrent work. This
addresses concurrent first use, though the original allocator abort
remains unattributed. Two sanitizer sessions with leak detection disabled
and two Release stress sessions each matched 240 starts to 240 requests.
Both managed contract sessions and all 15 regression samples passed.

Desktop lookup stops at the first eligible match. Terminal lookup reads
current user preferences per request and delegates ambiguous cases to
xdg-mime. Managed checks covered preference changes, removal and desktop
precedence. Review found no added resident process, polling or persistent
cache. Idle behavior was not remeasured.

The table gives helper acknowledgement p95 in milliseconds for batches
one and two, with 30 samples per batch. B dispatches directly and D uses
Shell activation. Both use the native worker for new launches.

| Scenario | M13g B | M13g.1 B | M13g D | M13g.1 D |
| --- | ---: | ---: | ---: | ---: |
| New window | 81.61 / 107.91 | 59.85 / 56.42 | 66.42 / 77.35 | 58.98 / 53.06 |
| Interleaved new window | 89.20 / 94.51 | 63.90 / 53.60 | 59.30 / 60.23 | 53.55 / 54.83 |
| Terminal wrapper | 132.30 / 158.13 | 53.65 / 67.45 | 192.05 / 129.30 | 63.41 / 58.80 |
| Custom command | 37.79 / 46.56 | 62.04 / 45.06 | — | — |

Only the second custom batch met the preferred 50 ms launch target.
Terminal wrappers measure argument forwarding and omit interactive
emulator startup. Five separate cold boots per native path gave descriptive
p95 values of 40.19 ms for B and 38.13 ms for D.

| Existing window, D | Acknowledgement p95 (ms) | Confirmed focus p95 (ms) |
| --- | ---: | ---: |
| Original matrix | 20.18 / 8.41 | 16.87 / 7.27 |
| Focused repeat | 19.13 / 10.97 | 16.15 / 9.10 |

The first two requests took 30.36 and 20.18 ms, with focus confirmed
after 27.29 and 16.87 ms. The remaining 28 acknowledgements took at most
16.99 ms. With 30 samples, nearest-rank p95 selects the second slowest.
All confirmed focus batches met 50 ms.

A fresh KVM guest ran the same D reuse sequence after A–D warmups,
omitting the preceding launch and C reuse batches. Only the guest driver
hash changed. The first two requests again took longest in batch one
(24.38 and 19.13 ms). Keep the repeat separate and retain all samples.
The delay was already visible at compositor confirmation. Trace the
first two transitions from helper entry through Shell dispatch and
compositor confirmation before attributing a cause. Repeat qualification
with the original ordering after remediation.

The independent audit checked 154 series and 1,334 responses including
warmups. Ignored `build/m13g1` holds the raw sessions, `report`,
`audit.log`, `comparison.md`, `findings.md` and `focus_check.py`.
The SHA-256 digests for `matrix.jsonl` and `focusRepeat.jsonl` are
`5114dcc4bef15662c4c285434db7fac7c6092a57904cb3c81ee038df493cb10b` and
`7a95815e87c56db294e13b4421fa05fc1ace1270f276cdbef307e14e28dac450`.

### M13g.2 existing-window activation

Keep M13h deferred and PA-15 open. All experiments stayed under
`build/m13g2`. The M13g.1 qualification and its first-batch miss stand.

#### Diagnostic boots

Two KVM boots reversed the order of C and D after the existing A–D
warmups. Each path ran two batches of 30 per state. Both paths use
the same helper and Shell selection code for reuse. The table shows
batch one in milliseconds. Each cell gives the first request, second
request and median of the remaining 28. The gap runs from completion
of the preceding helper, including the setup launch for request one.

| Order and path | Gap | Invocation to main | Qt construction | Acknowledgement |
| --- | ---: | ---: | ---: | ---: |
| CD, C | 160.07 / 16.58 / 8.09 | 14.52 / 10.88 / 6.38 | 5.03 / 2.96 / 2.59 | 25.54 / 18.98 / 13.56 |
| CD, D | 150.86 / 12.54 / 7.49 | 15.51 / 7.64 / 5.44 | 6.38 / 2.67 / 1.80 | 28.13 / 14.73 / 10.23 |
| DC, D | 312.90 / 9.01 / 7.38 | 5.91 / 5.43 / 4.43 | 3.02 / 1.78 / 1.51 | 13.26 / 9.38 / 8.33 |
| DC, C | 151.11 / 15.05 / 7.94 | 12.86 / 7.72 / 4.64 | 2.94 / 2.21 / 1.66 | 20.95 / 12.58 / 8.57 |

The first-request penalty followed startup on both paths. Neither order
nor gap alone predicted it. At entry to main the first requests used
2.09–6.75 ms of process CPU, with 538–544 minor faults, zero major
faults, 56 voluntary switches and 0–4 involuntary switches. Elapsed
time also includes parent spawn and off-CPU time. The first two
requests spent at most 0.21 ms constructing the launch service and
preparing its environment, 0.39 ms from Shell reception through
selection and 0.03 ms submitting focus. Preserve profile validation,
desktop freshness and ambiguity checks. A separate outlier at C
sequence 22 spent 157.49 of 169.84 ms between submission to Qt D-Bus
and Shell reception. These timestamps cannot separate bus delivery
from event-loop scheduling.

The helper already links with `--as-needed`. The only named executable
static initializer was for MIME logging. A diagnostic control put
byte-identical helper libraries on the guest's local initramfs in
place of the read-only 9p files. In two reversed boots pre-main
voluntary switches fell to two and the remaining-28 pre-main medians
fell from 4.43–6.38 to 2.17–2.39 ms. First acknowledgements still
reached 24.31 ms and Qt construction reached 9.50 ms. Shared storage
contributes to startup, but the precise cause of the residual delays
remains unresolved. Exclude this guest change from qualification.

Two early D-first diagnostics stopped during C reuse. The catalog
confirmed focus, but the client log lacked both the preceding inactive
transition and a fresh active event. Retain both partial sessions and
the original complete C-first trace separately. Both orders then
required client inactivity alongside the existing setup check before
timing a transition. All 960 reuse requests in the corrected diagnostic
pair returned the expected result. Timed endpoints stayed unchanged.

#### Focused Release comparison

The only candidate change moved the Shell activation branch ahead of
`ApplicationLaunchService` construction, preserving command precedence.
The worker, Shell, compositor plugin and guest filesystem stayed at
M13g.1. Four separate boots ran baseline CD, candidate CD, candidate DC
and baseline DC. All used the corrected setup. The historical full
matrices had different preceding workloads.

Existing-window acknowledgement in ms follows. Each batch cell gives
median / nearest-rank p95 / maximum / count above 20 ms for 30 samples.

| Run | Path | Batch 1 | Batch 2 |
| --- | --- | ---: | ---: |
| M13g matrix | C | 8.38 / 23.16 / 24.11 / 2 | 8.08 / 10.74 / 10.76 / 0 |
| M13g.1 matrix | C | 8.13 / 15.58 / 21.23 / 1 | 8.40 / 11.49 / 11.76 / 0 |
| M13g.1 matrix | D | 8.00 / 20.18 / 30.36 / 2 | 7.52 / 8.41 / 8.55 / 0 |
| Baseline CD | C | 9.53 / 15.21 / 24.33 / 1 | 9.44 / 13.11 / 13.33 / 0 |
| Baseline CD | D | 9.44 / 24.27 / 26.88 / 3 | 8.50 / 15.57 / 64.49 / 1 |
| Deferred CD | C | 9.54 / 17.17 / 22.52 / 1 | 8.13 / 11.40 / 11.48 / 0 |
| Deferred CD | D | 7.76 / 18.68 / 24.26 / 1 | 9.29 / 19.28 / 21.05 / 1 |
| Baseline DC | D | 13.65 / 32.39 / 34.32 / 5 | 11.83 / 13.85 / 13.85 / 0 |
| Baseline DC | C | 8.21 / 19.13 / 28.86 / 1 | 8.62 / 11.76 / 12.49 / 0 |
| Deferred DC | D | 8.47 / 20.92 / 31.15 / 4 | 8.41 / 13.77 / 15.08 / 0 |
| Deferred DC | C | 12.39 / 24.13 / 29.19 / 2 | 8.92 / 14.38 / 62.98 / 1 |

Deferral improved first-batch D p95 in both orders but worsened C in
both. In DC the first two C acknowledgements took 29.19 and 24.13 ms.
D took 31.15 and 14.86 ms, with three later misses. The candidate
passed all minimized, workspace and already-focused acknowledgement
batches (worst p95 16.99 ms). Confirmed focus p95 peaked at 20.74 ms.
Three individual confirmations exceeded 50 ms, reaching 157.20 ms.

Reject deferral as a latency fix. The failed focused gate stops the
full matrix, so there is no new native launch qualification. Startup
and launch-worker code stayed unchanged. Reuse the earlier cold boots
and concurrency evidence only for those unchanged inputs. There is
no new resident process, polling or persistent cache. The historical
allocator abort remains unattributed.

All 57 focused Release tests passed, including private D-Bus timeout
without replay. The candidate passed a managed guest session covering
ambiguity, service absence, pending requests, expiry, mixed responses,
launch context and logout. All 1,920 focused Release reuse samples had
the expected result with no duplicate starts. Rechecking the unchanged
worker evidence matched 240 starts per session in two sanitizer and
two Release stress runs.

The local checkpoint `build/m13g2/progress.md` records session digests.
The raw JSONL and `*.details` files retain individual phases and the
first two samples. For all 160 focused Release series, `independent`
reports median, p95, maximum and counts above the applicable limit.
A second calculation from the catalog and client timestamps agreed.
Resolve the remaining startup variance and intermittent delivery stalls
before repeating qualification. Physical desktop acceptance and
production integration remain pending.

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

### Shell main-thread responsiveness investigation after M13g.4

**Pause M13g.* qualification.** Fix the shared icon cache, surface and
model publication costs, blocking service calls and shutdown hazards below
before comparing launch clients again. Keep M13h deferred, PA-15 open and
the historical allocator abort independently unresolved. This investigation
changes no production behavior, pins or acceptance thresholds.

#### Population and interpretation

The disposable evidence lives in `build/shell-main-thread-audit/`. The
primary comparison used three independent boots per arm, Shell
`4170c1554412`, system services `e0c1d6e7dc61`, Qt 6.12.1, labwc 0.20.3,
four KVM vCPUs, 2 GiB, headless pixman, Qt Quick software rendering and
read-only 9p /usr. Each boot started with an empty guest home cache, 50
synthetic desktop entries alongside the installed catalog and a local
MPRIS player. After a 64 s background observation and a config edit, each
ran one first-use round and 30 more rounds. A second process used the
resulting cache and 31 more desktop files. This measures a populated
restart within each boot. It cannot isolate the effect of cache state
from changes to the catalog, service state and filesystem residency.

The control ran the previous Release binary. The diagnostic Release build
recorded monotonic and thread CPU time around Qt notify, selected C++
methods, dispatcher awake/block and Quick swaps. Main TID comes from the
ready marker. Service spans shorter than 20 µs were filtered. Constructor
bodies exclude member initializers. Dispatcher sleep is never charged as a
stall. Guest schedstat deltas include scheduling between actions and cannot
partition a particular wait. Separate syscall, lock and debugger runs are
excluded from primary timing. Boots overlapped on the host. 9p metadata,
missing icon warnings, unavailable devices and software rendering limit
transfer to physical hardware.

The control and diagnostic cold medians were 1,726.57 and 1,489.47 ms
from process launch to the notification capabilities reply. Populated
medians were 1,085.98 and 1,245.32 ms. Main CPU between cold reply and
quit rose from 22.31 to 24.09 s (+8.0%), with 1.84 and 1.81 s of run
queue delay respectively. Repeat Notify round-trip median/p95 went from
3.94/8.80 to 4.87/8.96 ms. These differences include boot variance and
probe cost. Do not subtract a fixed overhead. First Quick swap is a
readiness proxy. A command to the next swap on any surface took 70.63 ms
median and 126.91 ms p95 for 89/90 repeat launcher requests with a swap
before the next action. Neither proves presentation, input acceptance or
focus. Fixed-rate inputs can queue behind the preceding action.

#### Normal measurements

All durations below are milliseconds. Rows give observed calls across
three boots, inclusive wall time, nearest-rank p95 and cumulative time.
Rows overlap. First-use groups use method order per boot, including the
first five sidebar tab requests and both overview modes. At n=3 the p95
is simply the maximum.

| Main-thread scope | n | Median | p95 | Max | ≥20 | Sum |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Launch to first swap, cold | 3 | 1475.85 | 1586.69 | 1586.69 | 3 | 4504.03 |
| Launch to first swap, populated | 3 | 1230.03 | 1601.79 | 1601.79 | 3 | 3844.85 |
| startShell, cold | 3 | 1254.69 | 1350.01 | 1350.01 | 3 | 3832.36 |
| Notification rules, cold | 3 | 29.56 | 33.00 | 33.00 | 3 | 90.29 |
| Notification rules, populated | 3 | 39.72 | 57.66 | 57.66 | 3 | 134.89 |
| Launcher start, cold | 3 | 38.45 | 44.54 | 44.54 | 3 | 113.40 |
| Launcher start, populated | 3 | 3.47 | 9.03 | 9.03 | 0 | 15.51 |
| Idle daemon detection, cold | 3 | 12.98 | 13.75 | 13.75 | 0 | 39.18 |
| LockedHint subscription, cold | 3 | 6.52 | 6.69 | 6.69 | 0 | 19.43 |
| Missing-daemon timer including toast | 3 | 214.65 | 243.86 | 243.86 | 3 | 634.26 |
| First external Notify | 3 | 85.61 | 115.73 | 115.73 | 3 | 283.33 |
| Repeat external Notify | 90 | 4.06 | 7.64 | 8.21 | 0 | 384.21 |
| First launcher toggle | 3 | 64.24 | 83.66 | 83.66 | 3 | 211.65 |
| Repeat launcher toggle | 90 | 51.21 | 84.29 | 105.59 | 90 | 4935.15 |
| Launcher result rebuild | 649 | 11.29 | 31.65 | 41.01 | 148 | 9122.01 |
| Catalog setEntries | 99 | 1.36 | 3.70 | 28.40 | 2 | 236.22 |
| First sidebar tab sequence, per open | 15 | 355.75 | 1313.81 | 1313.81 | 9 | 6814.86 |
| Later sidebar tabs | 450 | 12.57 | 70.03 | 94.46 | 201 | 11749.89 |
| First clipboard toggle | 3 | 42.07 | 78.98 | 78.98 | 3 | 154.44 |
| Repeat clipboard toggle | 90 | 54.92 | 99.70 | 126.99 | 90 | 5444.34 |
| Clipboard recall | 90 | 6.37 | 12.44 | 15.43 | 0 | 642.79 |
| First window and workspace shows | 6 | 29.92 | 56.83 | 56.83 | 5 | 212.42 |
| Repeat window and workspace shows | 180 | 26.40 | 50.99 | 62.71 | 165 | 5232.05 |

Across the three cold processes, 3,250 non-overlapping outer spans took
at least 4 ms (64,785.26 ms total). Counts at 8/16/20/50/100 ms were
2,001/938/787/224/21. The 787 spans at 20 ms or more totaled 43,412.08 ms.
Populated restarts added 28 spans at 4 ms and nine at 20 ms. There were
also 1,506 groups of sub-4 ms outer calls separated by less than 0.5 ms
and summing to at least 4 ms (5.25 median, 9.87 p95, 32.08 maximum,
9,042.65 total). These are candidates for batching. The grouping does
not establish a missed display frame.

Two additional boots drove `StatusPopupSurface::show` through a disposable
Qt hook, with a media tracking handle, workspace shortcuts and a fixture
focus request. Each recorded 124 shows and 68 compositor publications.
The first timing column below gives the first-call median across the two boots.
Other columns cover 60 later calls per popup. This measures surface
handling without pointer hit testing. No device operation is implied.

| Popup | First | Median | p95 | Max | ≥20 | Sum |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Network | 191.97 | 52.26 | 73.14 | 83.22 | 60 | 3062.15 |
| Audio | 396.85 | 49.54 | 71.91 | 77.27 | 60 | 2800.15 |
| Bluetooth | 249.42 | 52.20 | 73.83 | 79.75 | 60 | 2914.36 |
| Storage | 23.68 | 45.78 | 64.32 | 67.86 | 59 | 2492.92 |

#### Attribution and degraded dependencies

* **Icons and QML.** In each of o1/o2 the main TID held the selection
  mutex 42 times longer than 1 ms. Seventeen holds inside
  `PerMonitorLayerManager.cpp:30` summed to 947/1,151 ms. Another 21
  inside sidebar creation and tab opening summed to 1,675/1,482 ms.
  Four inside toast synchronization and close summed to 382/359 ms.
  The Core module hash matches M13g.4. See `iconthemeresolver.cpp:893,973`
  and `hniconprovider.cpp:41,119`. These are direct holds. M13g.4 separately
  proved worker ownership and main-thread waits of 85.06 and 70.91 ms.
  Other surface work remains material. Cold startShell median main CPU
  was 158.64 ms, launcher toggle 27.65 ms and overview show 12.08 ms.
  Do not attribute all off-CPU time to icons.
* **Search and completion.** In the primary runs the search routine
  itself peaked at 0.67 ms. In two separate 31-round runs r1/r2,
  `LauncherModel.cpp:299` spent 4,605.52 of 4,843.96 ms inside
  endResetModel including synchronous observers (436 samples, 9.80
  median, 17.94 p95, 26.75 maximum). The 96 primary worker scans took
  41.11 ms median and 100.44 ms maximum off-thread. Two future events
  took 35.79 and 38.06 ms on the GUI thread with setEntries, model reset
  and MIME refresh nested in delivery.
* **Missing idle daemon.** The five-second callback in
  `IdleService.cpp:139–162` includes both a second probe and notification
  work. Initial toast synchronization alone took 165.00 ms median.
  The initial close took 85.90 ms median and 97.43 ms maximum. Never
  charge the whole timer to systemctl. Two integration-instrumented
  boots measured locker resolution at 26.56 and 34.71 ms. Across startup
  and recheck, 14 process scans totaled 22.63 ms (1.63 median, 2.03 max)
  and 14 systemctl checks totaled 141.54 ms (8.65 median, 22.67 max).
  The separate d2 main-thread syscall trace shows seven systemctl and
  one loginctl executable access checks.
* **Injected latency only.** Two fresh s boots combined 80 ms helper
  wrappers, a 75 ms open delay on one synthetic desktop entry and 90 ms
  per player GetAll. Attribution comes from the enclosing operation and
  matching fixture calls. The table excludes these boots from normal
  results. A further two ps boots delayed only player responses. Three
  ordinary tracking ticks took 0.75 ms median and 1.55 ms maximum.
  Player registration can race service construction, so compare actual
  property calls. Six normal cold player reads peaked at 1.46 ms.
* **Outstanding work.** In w1/w2 a guest-local marker identified a
  validator opening a new desktop file. A 180 ms delay there and a
  concurrent quit exposed the join in `LauncherService.cpp:172–175`.
  These guests used the instrumented integration library. The ordinary
  guests loaded the installed integration library.

| Injected case | n | Median | p95 and max | ≥20 | Sum |
| --- | ---: | ---: | ---: | ---: | ---: |
| Idle detection | 2 | 194.02 | 194.40 | 2 | 388.04 |
| Session lookup and LockedHint subscription | 2 | 95.79 | 96.24 | 2 | 191.59 |
| Rule load and discovery | 2 | 107.74 | 110.25 | 2 | 215.49 |
| Cold launcher start | 2 | 118.58 | 120.65 | 2 | 237.15 |
| MPRIS init including three reads | 2 | 272.73 | 272.76 | 2 | 545.47 |
| Playing reconciliation | 2 | 91.50 | 92.02 | 2 | 183.00 |
| Launcher destructor | 2 | 212.03 | 214.78 | 2 | 424.06 |

**Shutdown is unresolved.** All three populated diagnostic restarts
faulted after the quit request. Two independent GDB boots using the
Release executable and an injected quit hook also reached SIGSEGV at
address 1 through QObject destruction, handleScreenRemoved, Wayland
display/integration destruction and QGuiApplication teardown. This
localizes the failure but does not identify the invalid owner or prove
the same failure on a normal session exit. Some cold exits also logged
a surface destroyed before its role. The primary controls used SIGTERM.
Do not compare exit latency or conflate either finding with the allocator
abort.

**Unresolved dispatcher work.** Of 796 primary outer spans at least
20 ms, 43 had no named child of at least 1 ms. These were 28 Quick view
exposes, 12 Quick view deferred deletes, one sidebar deferred delete and
two Wayland display metacalls. Trace scene creation, destruction and
queued platform events separately before assigning these to services.
The other 753 have at least a caller or nested operation identified.
Nested attribution indicates where time was spent, without proving the
leaf cause. The ledger also flags nine unresolved outer spans in
supplementary traces. No missing interval is assigned zero cost.

#### Source inventory and execution boundaries

Paths are relative to Shell apps/shell and libs unless identified as
provider code. GUI means the application thread, including direct signal
delivery, model observers and QML bindings. Unqualified synchronous file,
lock and database work has no application-level deadline. Bus calls
without an explicit bound inherit the transport timeout. A measured
scope can contain unexercised branches. The following separates those
from timings above.

| Path and trigger | Thread, scaling and remaining risk | Classification |
| --- | --- | --- |
| main.cpp:89–99, ShellApplication.cpp:206,474,614,685 | GUI constructs services before exec, registers QML, starts services and opens layers on global availability or a 3 s fallback. Engine, theme, bindings and view work per output. Screen changes repeat creation. | Confirmed startup, multi-output unexercised |
| ControlServer, WindowActivationServer, WindowPresentation, CompositorService | Local socket disconnect or bus request enters GUI. Pointer output resolution, catalog matching, snapshot copies, focus callbacks and model signals scale with windows and outputs. A queued request can wait behind any span above. | Confirmed delivery exposure, focus outcome unverified here |
| IntegrationLoader, labwc plugin and system-services LabwcBackend.cpp:310,437,529 | GUI plugin discovery, Wayland callbacks, membership reconciliation, sorting and publication. Reconnect timers and queued updates already defer work. LabwcConfigWatcher debounces and runs adapter asynchronously. Generic Wayland, Sway and Hyprland use protocol or socket callbacks with parsing and snapshot publication. | Mitigated transport, other backends source-only |
| PerMonitorLayerManager, TransientSurfaceHost:30, PairedTransientSurfaceHost, LauncherSurface:25, SidebarManager:80, WindowSurface:61, StatusPopupSurface | GUI creates, configures, places and retires views on open, animation, focus, geometry and hide. Bar, background, toast, OSD, tooltip, media, session overlay, tray menus, sidebar loaders and delegates share layout, icon and binding costs. Scene synchronization can wait on rendering. | Confirmed for measured views, remaining views and GPU rendering potential |
| Qt Core HnIconProvider, IconThemeResolver, GTK cache, HnIconImageProvider, Shell IconImageProvider | GUI URL construction and revision timer share selection state with image loaders. Candidate × theme inheritance × sizes × roots drives file probes. Image-cache mutex is separate. Theme invalidation can repeat misses. | Confirmed, including M13g.4 worker contention |
| Locker.cpp:15–42, ProcessEnvironment.cpp:9–56, IdleService, SessionBackend | GUI constructor and lock action probe up to three daemons, idle checks two, each scans PID comm files or waits up to 1 s per service plus kill/reap. Logout on labwc, Sway or Hyprland probes managed ownership up to 15 s plus reap. Final commands are detached. | Confirmed probes, lock and logout actions unexercised |
| LogindSessionResolver:43–66, IdleService:186, IdleInhibitor:29, ScreenSaverAdaptor, SysfsBackend | GUI session PID lookup, loginctl fallback up to 2 s, session lookup, LockedHint, keep-awake FD acquisition. Screen saver registration conflicts query owner, PID and comm. Backlight discovery repeats session resolution, then inotify and asynchronous writes. | Confirmed subscription, successful seat, conflicts, brightness and inhibitor unexercised |
| SuspendInhibitorService:101–165, ActivityGateManager | Production starts one asynchronous busctl every 5 s while active with 2 s kill timer. GUI parses JSON and replaces rows. Blocking listInhibitors is the synchronous test branch. | Already mitigated, large replies potential |
| MprisDbus:37–66, MprisService:129,172,215,309,401 | GUI lists names, introspects, fetches root/player and may refetch on selection, owner change or invalidation. 500 ms per GetAll, not a total deadline. Playing with tracking reconciles every 20 s. Artwork network and decode are asynchronous, completion, cache metadata and widget ticks reach GUI. | Confirmed delayed player, ordinary reads bounded in sample |
| LauncherService:179–232,525–555, DesktopEntryCache, NotificationRuleModel:50,135 | GUI SQLite open/load or scan and rebuild, separate default-app scan and JSON rule load even on cache hit. Per-file I/O and per-entry SQL and indexing. Validator uses pool and own connection after startup or 500 ms debounce, one rerun pending. GUI resets results and updates watches and MIME. | Confirmed startup, publication and join |
| LauncherModel, RecentAppsTracker:95,132, MimeService:387–535, ApplicationLaunchService:318–345 | GUI scoring, sorting, resets and synchronous recent JSON reads/writes. MIME helpers asynchronous, per-role starts and completion fan-out on GUI. Launch manager, helper and job waits run on pool with 15 s deadline and cleanup. | Confirmed reset, recent I/O potential, launch waits mitigated |
| NotificationServer:138, NotificationService:608, NotificationStore:238–282, NotificationRuleStore:197–208 | Arrival, expiry, dismissal and sidebar unread transitions run GUI matching, grouping, icon and delegate work per item. Full history JSON load on GUI, populated median 0.09 ms, max 0.21. Writes use worker snapshots with dirty coalescing. History destructor waits and may flush synchronously. | Confirmed toast path, large history and final flush potential |
| CalendarService, CalendarCache, CalendarSyncManager:65–67,151–166,290–325 | GUI opens SQLite, prunes, queries ranges, processes provider results, replaces events and schedules boundaries. Startup median 5.44 ms, max 6.07. Empty refresh max 0.37. Configured CalDAV/ICS fetch and parsing run on pool at 15/60 min with provider identity checks. Sync credential access and HTTP loop require worker context. GUI reminder query every active minute can call Notify per event. Destructor joins fetches. | Confirmed open cost, populated transactions, reminders, credentials and join unexercised |
| UDisks2Backend:68,160,359 and StorageService:260–280 | Discovery and operations asynchronous, up to 120 s for operations. GUI model and operation signals rebuild volumes, querying QStorageInfo per mounted volume. Three empty refreshes peaked at 0.04 ms. | Potential, no mounted removable or stalled filesystem exercised |
| ResourceMonitorService:85–119 | First consumer and 1 s ticks read proc, parse CPU/memory and publish on GUI. 93 samples, 0.49 median, 1.25 p95, 4.50 max, 59.88 total. Capacity work every 30 s uses one pool job with session guard. | Capacity mitigated, sustained many-core cost unexercised |
| BatteryService, LidStateMonitor, PowerProfilesService, DbusPropertyClient:56–104, LowBatteryMonitor:106 | GUI startup, owner and device changes use registration, enumeration, property reads and writes, plus synchronous low-battery Notify. UPower enumeration peaked at 1.23 ms and nine GetAll at 0.96 ms. | Potential, no battery transition or delayed system bus |
| NetworkService, NetworkManagerBackend:145–228, BlueZBackend, BluetoothService, PulseAudioBackend:461,481,817, HeadsetService:60–86 | Network polling at 2/2.5 s when active and scan/connection work use pool, BlueZ requests and headset helper asynchronous. GUI merges replies, can take Pulse threaded-mainloop locks and joins network futures or killed helper at destruction. | Transport largely mitigated, audio connection failed, hardware and teardown contention unexercised |
| PortalService, PortalDbus, TrayWatcher:310,448,481,529, TrayModel, DbusMenuClient, AiChatService, PackageUpdatesService, SettingsNavigationService | Startup, owner changes and interaction use watchers, asynchronous calls or NoBlock. Tray requests typically 5 s, some 2 s. GUI still registers services, parses introspection, layouts, pixmaps and property bursts, then resets models. | Mitigated requests, large menus and owner churn potential |
| SessionIntegrationService:150–198, GuardedProcessRunner, weather and system info | Diagnostic pool fans out probes, including helper waits up to 1 s start, 5 s finish and 1 s reap. GUI merges and joins on shutdown. Weather network asynchronous, cache files, JSON, OS release and logo discovery synchronous on startup or refresh. | Worker waits mitigated during interaction, file size and outstanding work potential |
| ConfigService:15–49, ShellRuntime:30,68,88, Logger:88–93,245–255, Qt appearance_runtime and Config document reader | GUI constructor and 200 ms debounced reload read, decode and fan out changes. Explicit preferences sync, theme lookup and settings reads can hit disk. Log writers on any thread serialize and flush. 102 config parses peaked at 0.66 ms. | Small edit measured, large documents, slow writes and log contention potential |
| ClipboardTransport:52–117,339–367 and ClipboardHistory:104–126,246 | Nonblocking notifier transfers, GUI capture, normalization, linear deduplication and recall. History capped at 128 MiB, thumbnail input at 32 megapixels. Provider copies payload under mutex then decodes off-lock. 171 measured captures peaked at 0.37 ms. Two extra boots recorded 248 worker thumbnails (21.49 median, 25.46 p95, 36.43 max, 5,440.66 total) for repeated 1920×1080 PNG and text input. | Decode mitigated, recall and publication confirmed, payload limits unexercised |
| ShellApplication:303–340, OverviewThumbnails:49,248,280,447,666 | GUI protocol delivery, frame copies per stream and shared frame map, provider reads under mutex. Requires eligible window identifiers and workspace membership. | Overview shows confirmed. No frame notification in either capture-probed run. Capture cost, focus confirmation and slow consumer contention unverified |

#### Remediation order and regression gates

1. **Remove icon filesystem work from GUI and shared critical sections.**
   Publish immutable theme/search snapshots and a nonblocking revision.
   Use bounded shared-pool lookups keyed by theme generation, name, size
   and scale. Deduplicate in flight, invalidate on changes, drop stale
   results and coalesce GUI updates. Exercise cold hits, misses, fallback,
   theme replacement, concurrent worker misses and notification arrival.
   Assert no filesystem access under the publication lock and no GUI
   wait for a worker. Repeat the owner trace and activation overlap.
2. **Bound surface creation and publication.** After measuring the icon
   residual, stage GUI construction, avoid redundant opens and full resets,
   batch role changes and preserve selection. Keep views, models, Wayland
   roles and rendering lifecycle on their required threads. Cancel pending
   opens on hide, output removal or owner change. Test typing, selection,
   unread state, popup replacement, overview activation and first input
   during a catalog refresh. Trace the unresolved expose and delete events.
   Only move scoring to a bounded job if it remains material, using an
   immutable index and latest-query generation.
3. **Share desktop discovery and remove synchronous probe chains.**
   One coalesced pool scan should publish an immutable catalog with
   separate default-app and launcher filtering. Serialize SQLite access
   on a worker-owned connection, cancel between directories, fence by
   generation and publish bounded diffs to both consumers. Preserve rule
   decisions before catalog readiness. Test cold, corrupt and populated
   databases, slow files, edits during scanning and shutdown. Use the same
   snapshot pattern for PID scans. Run systemctl, loginctl and session
   ownership helpers with asynchronous QProcess, deadlines, kill and
   asynchronous reap. Revalidate at lock/logout, fail closed on ambiguous
   ownership and test daemon arrival during the delayed warning.
4. **Replace blocking bus round trips.** Start with MPRIS and logind,
   then battery, profile and reminder paths. Use explicit messages and
   bounded pending calls, one refresh per owner, owner/track generations,
   disconnect on destruction and close obsolete inhibitor FDs. Preserve
   notification ordering and reminder deduplication. Test late replies,
   service loss, replacement, timeout and reacquisition during interaction.
5. **Resolve shutdown safety before qualification.** Investigate the
   screen-removal fault independently from the allocator abort. Reproduce
   clean exit without the hook, trace role destruction and use local
   sanitizer guests for lifetime attribution. Replace worker captures of
   service objects with owned inputs and cancellation tokens. Stop
   admission, detach callbacks, serialize final durable writes and drain
   asynchronously before Qt teardown. Test active validator, calendar,
   network, history and diagnostics jobs, including the delayed-open case.
   Apply these ownership rules from the first migration.
6. **Close coverage gaps before promoting speculative changes.** Test
   slow mounted volumes, populated reminders, device/portal churn, log
   backpressure and actual captured frames. If confirmed, coalesce
   capacity jobs by mount identity and discard unmounted results. Use
   one serialized worker-owned calendar connection, transactional writes,
   account generations and immutable range results. For large config or
   history reads use bounded pool parsing with revision checks and
   ordered writes. Limit GUI publication per turn and drop superseded
   frames outside the frame lock. Test cancellation, stale completions,
   persistence and burst latency for each migration.

Repeat the same local controls and trace matrix after each affected
stage. Resolve confirmed blockers before resuming M13g.*. Keep 4/8/16/
20/50/100 ms as diagnostic cutoffs only. The M13g.4 acknowledgement,
focus, native launch and paired-gain requirements above still apply.

#### Evidence and limitations

The 24 boot IDs in `verified` include setup, control and diagnostic boots.
`files.tsv` and `sites.tsv` index the source sweep and candidate locations,
including test-only and alternate paths. `pins`, source archives, guest
roots, initrds, manifests, module hashes and `evidence.sha` identify inputs.
Each raw guest tar contains the available timing, map, error and trace
files. `report.py` produces `summary` and `stalls.tsv` with TID-filtered
timings, action context, outer flag and nested scopes. `locks.py` joins
owner stacks to spans. `verify.py` checks populations and coverage.
Two wrapper processes (p2 and r1) returned 143 after guest output. Both
logs contain DONE and power down, and their complete archives passed
inspection. Their manifests were extracted from the serial logs. The
first syscall pilot d1 timed out stopping strace and was superseded
by d2. The first popup driver could issue duplicate file notifications,
so per-popup figures use only p2/p3 with one recorded show per request.
The ledger covers observed instrumented operations. Uninstrumented
library internals, gaps outside notify, physical input and successful
hardware operations remain outside its guarantees.

#### Shell responsiveness remediation ledger

Local candidate evidence lives under `build/shell-responsiveness/` by
milestone. Keep the original investigation separate. Install the
[Qt icon provider](../../holonight-qt/docs/sdd/icon-lookup/README.md)
into a disposable prefix before building the
[Shell consumer](../../holonight-shell/docs/sdd/shell-responsiveness.md).
No component pin or qualification change follows from a diagnostic run.

* SR1. Atomic revision reads, separate synchronous and worker selection
  caches, coalesced deferred requests and cancellable image responses.
  With 1.5 s injected into icon discovery, the first candidate still
  spent 425.7 ms deleting a view (td1). Moving work out of the engine
  image reader eliminated view deletions over 20 ms in asyncd1. That
  boot recorded worker icon probes and no main-thread icon probes in
  the instrumented stat, lstat and inotify calls. Repeated notification
  round trips had 7.97 ms p95 and 8.04 ms maximum over 30 samples.
  The ordinary Release control asyncc1 had 8.08 ms p95. The guest
  exercised hicolor misses. Use the separate rendering tests for pixels.
* SR2. The asynct1 baseline still had 31 sidebar command dispatches
  over 20 ms. Investigate page incubation, hidden delegates and
  incremental launcher publication separately from icon resolution.
* SR4. The delayed session helper and media guest resumed1 loaded the
  staged modules. Its 30 repeated notification round trips had 7.404 ms
  p95 and 7.442 ms maximum. This guest used SIGTERM for cleanup.
* SR5. All eight earlier instrumented exits returned zero but reported
  a Wayland role ordering error. After rebuilding the staged static
  Wayland library and relinking Shell, rolefix1 and rolefixasan1 each
  completed a cold and a warm quit. All 28 roles were destroyed before
  their surfaces. The guest used a quit hook. The separate provider
  test exercised ordinary Qt quit and stale callbacks at four scale
  combinations. The earlier screen-removal SIGSEGV was not reproduced.
  Its cause and the independent allocator abort remain unconfirmed.
* Catalog, service, lifetime and workload qualification remain open.

M13g.* qualification remains paused. M13h stays deferred and PA-15 open.
Notification round trips do not measure activation acknowledgement,
confirmed focus or native launch.

#### SR6 — Repeated surface creation

On 2026-12-30 the merged baseline was Shell `978fe5c`, Qt `17d7622`,
Config `765a56d`, System Services `e0c1d6e` and Appearance Adapters
`1acb464`. The previous SR2 guest had loaded Config from host /usr.
Rebuild with a private prefix, relink the static Wayland provider and
verify the staged QML plugins, backend, integration and Config at runtime.
The [Shell design](../../holonight-shell/docs/sdd/shell-responsiveness.md)
describes the local changes on top of this baseline.

Evidence lives in `build/shell-responsiveness/SR6/`. Each side uses three
timed boots and three uninstrumented Release controls (b1–3 and c1–3,
then k1–3 and j1–3). Each local KVM guest has four vCPUs, 2 GiB RAM,
read-only /usr over 9p, headless labwc and software Qt Quick. Guests ran
in overlapping groups. Scheduling, filesystem and first-use costs vary.
Treat these as diagnostic comparisons. Keep the historical physical
and launch qualification decisions separate.

The cold process exercises 31 rounds of launcher open, typing, clearing,
Escape, notification delivery and dismissal, sidebar tabs, clipboard
recall and both overviews. Desktop files change every fifth round.
A populated restart exercises three more rounds. Count only the GUI
thread's outer events, with nested instrumentation for attribution.
The first swap is a signal from the created view. It does not confirm
presentation or readiness of asynchronously loaded content.

The baseline spent 32.40 ms at median in launcher QML loading, compared
with 1.47 ms constructing the view across 93 opens. Search scoring
peaked at 0.44 ms and row publication at 2.99 ms across all three boots.
Keep the existing scoring path. Reuse an engine per affected manager and
instantiate only the matching search row. In two focused runs per variant,
search key event p95 dropped from 19.15 / 19.16 to 14.49 / 15.67 ms
(bk3/4 and trialK3/4). Deferring the search panel also increased typing
p95 in a separate trial, so that change was discarded.

Early close exposed a loader binding loop in the sidebar and launcher.
Both regressions failed before the cancellation fix. Scope the fix to
the closing transition and retain ready content until the animation ends.

A warm restart in an intermediate run (g2) faulted on a pool thread
emitting `QQuickImageResponse::finished()`. The test reproduced publication
before the reader finished registering a response, including cancellation.
It did not reproduce the crash itself. The [Qt provider](../../holonight-qt/docs/sdd/icon-lookup/README.md)
now delivers completion on the reader thread and keeps the response out
of the job. Only the Core plugin changed in the private prefix. Retain g2
separately. All six final boots completed both phases with that plugin.

Across 93 cold-process rounds on each side, outer GUI events lasting at
least 20 ms fell from 427 to 83. Median QML load time fell from 32.40 to
11.85 ms for launcher and 33.47 to 11.90 ms for sidebar. View deletion
p95 fell from 13.80 to 8.58 ms (465 each). Time from repeat command
to first swap in ms (90 per row per build) was as follows.

| Surface | Baseline median | Final median | Baseline p95 | Final p95 |
| --- | ---: | ---: | ---: | ---: |
| Launcher | 45.22 | 24.62 | 76.37 | 51.19 |
| Notification sidebar | 39.54 | 17.28 | 54.37 | 44.61 |
| Clipboard | 50.73 | 26.81 | 65.18 | 43.52 |
| Window overview | 22.75 | 9.48 | 33.44 | 19.76 |
| Workspace overview | 32.54 | 14.15 | 47.00 | 27.09 |

The longest outer event increased from 89.51 to 116.66 ms. First
sidebar page incubation still took 77.72 ms at median across three
boots. All three first launcher dispatches exceeded 20 ms, as did
8/90 repeated launcher and 14/90 repeated sidebar dispatches. Search
key event p95 moved from 15.78 to 15.14 ms, while clear increased from
21.19 to 26.27 ms. Isolate the return to browse mode before changing
model publication again.

In Release controls, median RSS after round 31 increased from 174.14
to 186.10 MiB. Separate 60 s idle samples after three rounds (idleB3,
idleK) recorded nine and eight CPU ticks at 100 Hz and stable RSS
of 172.94 and 183.68 MiB. Notification round-trip p95 was 11.98 and
12.21 ms respectively in the controls, with one final 54.08 ms outlier.

The delayed-media popup workload (bp/kp) recorded 124 then 12 outer
events of at least 20 ms. The median time from a repeat request to the
first view swap fell from 45.35 to 16.65 ms for Network, 44.06 to
14.02 for Audio, 40.55 to 13.84 for Bluetooth and 36.38 to 8.09 for
Storage (30 each). The first swap can belong to the dismiss overlay.
The delayed-icon guest (kd) recorded 73 worker probes and zero GUI
probes in the instrumented stat, lstat and inotify calls. Guest icon
misses limit visual coverage. The slow helper and media run (ks) passed.

Release and Shell ASan guests (kquit, kasan, kpopquit) ran cold and
populated quits after rapid toggles and catalog edits. The last guest
also replaced status popups and quit with one open. All six exits
returned zero with 168 layer roles destroyed before their surfaces,
no loader binding loop and no ASan report. The quit hook, uninstrumented
Qt and disabled leak detection limit coverage. Normal timing runs used
SIGTERM. The historical allocator abort and screen-removal fault remain
unexplained.

Four further boots ran sequentially (soloB1, soloG1, soloG2, soloB2).
Both Shell builds used the corrected Qt plugin and a disposable M13g.4
client D overlay. Each boot exercised 30 focus changes and 30 requests
to an already-focused fixture. Five of the latter overlapped launcher
opening. The driver also posted and dismissed notifications.

| Diagnostic p95 in ms | Baseline boots | Final boots |
| --- | ---: | ---: |
| Acknowledgement when switching focus | 15.55 / 13.98 | 15.04 / 15.82 |
| Confirmed focus | 14.70 / 12.46 | 14.03 / 14.58 |
| Already-focused acknowledgement | 52.75 / 54.51 | 27.73 / 28.06 |

Eight of nine final acknowledgements over 20 ms overlapped launcher
dispatch. In the two first opens, 51.87 of 52.82 ms and 49.79 of
50.94 ms elapsed before Shell received the request. Profile launcher
construction and sidebar incubation separately. Preserve immediate
keyboard routing, selection and clipboard behavior. Keep M13g.*
qualification paused, M13h deferred and PA-15 open. These boots neither
launched a new target nor exercised physical input or paired Release gains.

Local checks passed 188 Shell surface tests and 147 cases across six QML
suites, plus architecture, QML type and lint checks. Lint retained 12
warnings outside the changed files. A resource chart column assertion
failed once during concurrent profiling and passed on three reruns and
in the serial suite. The Qt smoke suite passed 170 tests and skipped one
shader test on the software backend. All three deferred-icon tests passed
100 repetitions. See `post-report.sh`, `post-finish.sh`, `verified`,
`overlap`, `inputs.sha` and `outputs.sha` in the evidence directory.

#### SR7 — Launcher mode changes

On 2026-12-30, compare Shell `4187681` with the
[launcher changes](../../holonight-shell/docs/sdd/shell-responsiveness.md#sr7--launcher-mode-changes)
using Qt `67ed724` and the corrected SR6 private prefix. Evidence is in
`build/shell-responsiveness/SR7/`. Use `analyze.sh` for the final runs.
Each timed group (r1–3 and f1–3) and Release control group (rc1–3 and
fc1–3) started baseline and candidate guests in alternating pairs.
Guests within each group ran concurrently. Each used the SR6 KVM setup,
31 cold-process rounds and three more after a populated restart. Exclude
the initial b/bc runs and compare* pilots from the final comparison
because compilation overlapped them. Scheduling and guest icon misses
limit comparisons with physical input and other sessions.

The first trace caught the outgoing search list observing 177–183
browse rows before selection was restored. The component trace
(comparetrace) also showed row creation during layout and again during
mode changes. Keep scoring and incremental row publication unchanged.
In separate 31-round trials (testbase, testdetach, testgated, testempty,
testcombo), clear key p95 was 13.96, 10.80, 9.24, 9.23 and 10.12 ms.
The trials successively detached outgoing observers, gated hidden
details, created empty states on demand and delayed menu construction
until requested. First-key p95 moved from 17.30 to 12.09 ms overall.

All 93 baseline clears exposed browse results to the search list during
selection restoration. All 93 candidate clears exposed zero rows there.
Median time in `selectedIndexChanged` fell from 4.01 to 0.02 ms and the
full rebuild from 5.41 to 1.29 ms. Median `queryChanged` rose from 3.80
to 5.00 ms as the incoming list attached. The following cold-process
measurements include both costs in the key event.

| Diagnostic in ms | Baseline | Candidate |
| --- | ---: | ---: |
| First launcher dispatch median (3) | 37.98 | 37.64 |
| Repeat launcher dispatch p95 (90) | 21.55 | 16.35 |
| Repeat launcher QML load p95 (90) | 20.89 | 15.81 |
| Repeat launcher command to first swap p95 (90) | 40.23 | 33.31 |
| First query-changing key p95 (93) | 18.74 | 15.89 |
| Typing p95 (462 query changes) | 14.64 | 12.73 |
| Clear sequence key p95 (186 including Ctrl+A) | 13.84 | 10.41 |
| Backspace alone p95 (93) | 16.31 | 11.53 |
| Repeat notification sidebar dispatch p95 (90) | 22.87 | 23.99 |
| Repeat notification sidebar first swap p95 (90) | 27.28 | 30.36 |
| First sidebar incubation median (3) | 74.03 | 85.46 |

The 15 ms repeat dispatch goal remains unmet. The outer socket event
still spends most of its time loading QML. The longest first sidebar
incubation was 96.81 ms on baseline and 98.36 ms on candidate. The first
swap does not establish page readiness. Sidebar code was unchanged.

The cold first round produced four query changes for five injected
characters in all six timed guests. Every subsequent round and populated
restart produced five. Sending Shift before the first launch in two
additional guests (pr and pf) yielded five changes in all three rounds
on both builds. This suggests a virtual keyboard initialization effect.
The tests do not establish physical keyboard behavior.

In Release controls, notification round-trip p95 moved from 10.47 to
10.79 ms (93 samples per build). Median RSS after round 31 moved from
185.06 to 183.58 MiB. After three rounds and a settling interval,
ridle and fidle each recorded 12 CPU ticks at 100 Hz in 60 seconds.
RSS stayed at 180.36 and 178.76 MiB respectively.

The separate activation series ran sequentially in baseline, candidate,
candidate, baseline order (ab1, af1, af2, ab2). Each boot exercised
30 focus switches and 30 already-focused requests with five launcher
overlaps, using the same disposable client D overlay as SR6.

| Diagnostic p95 in ms | Baseline boots | Candidate boots |
| --- | ---: | ---: |
| Acknowledgement when switching focus | 13.83 / 15.71 | 16.58 / 15.73 |
| Confirmed focus | 13.13 / 14.61 | 15.42 / 14.68 |
| Already-focused acknowledgement | 16.12 / 20.89 | 27.23 / 19.48 |

The 20 ms acknowledgement threshold still failed in af1. All three
candidate replies over 20 ms overlapped launcher opens. First opens
spent 50.53 of 51.44 ms and 83.40 of 84.72 ms before Shell received the
request. The slow repeat spent 25.29 of 27.23 ms before receipt, with
a 17.8 ms socket dispatch and 6.6 ms of Wayland display processing.
The comparison does not establish an activation gain. Keep M13g.*
qualification paused, M13h deferred and PA-15 open. Resolve dispatch
delays before moving on to the separate SR8 sidebar investigation.

Release and Shell ASan guests (quit, san) exited cleanly on cold and
populated starts after rapid toggles and catalog edits. All 100 layer
roles were destroyed before their surfaces. No binding loop or ASan
error was observed. Qt was uninstrumented and leak detection disabled.
Local checks passed 47 launcher and desktop entry tests, seven launcher
surface tests, 19 sidebar tests, a QML smoke test and 149 cases across
six QML suites. Compiled launcher input passed with Holonight and Fusion
at 1× and 1.25×. Architecture and QML metadata checks passed. Lint
retained 12 warnings outside the changed files.

#### SR7b — Launcher dispatch and activation overlap

Local KVM comparison at umbrella `5695692`, Shell `d7815ae` and Qt
`67ed724`. See the [Shell design](../../holonight-shell/docs/sdd/shell-responsiveness.md#sr7b--launcher-dispatch-and-activation-overlap).
Raw logs, guest archives, stage hashes and analysis are under
`build/shell-responsiveness/SR7b/`. The top level holds pilots and the
rejected footer experiment. Use `third/` for the final comparison.

In the cold activation probe, synchronous component resolution occupied
35.83 ms of 43.78 ms in `setSource`. GUI CPU for resolution was 0.39 ms
with no additional runnable delay. The separate syscall probe recorded
24.95 ms in futex calls and under 0.2 ms in GUI open, readlink and
newfstatat calls combined. This does not measure other threads' file I/O.
Repeat resolution was at most 0.03 ms. The first layout grew the list
from 254 to 383 logical pixels before the first swap.

Clipboard-only loading and clamping initial geometry gave no clear
dispatch gain. The decoration pilot showed no reliable first-swap gain.
Starting the footer and search panel asynchronously cut repeat dispatch
p95 from 18.46 to 10.20 ms, but clear rose from 9.17 to 11.52 ms and
already-focused acknowledgement reached 31.51 / 36.38 / 34.75 / 40.76 ms.
One repeat included a 10.1 ms incubation event after 14.7 ms in Wayland
processing. A separate activation boot without GUI event logging still
measured 35.26 ms. We rejected that prototype.

A second candidate (`second/`) delayed hidden search details until the
panel faded in and resolved the browse component by URL. Dispatch p95
was 14.98 ms, but repeat first swap rose from 32.96 to 36.84 ms and cold
dispatch median from 39.87 to 44.97 ms. We restored the existing browse path.
The following comparison isolates the search change.

Compilation finished before measurement. Each build ran three timed
boots and three uninstrumented Release controls, with 31 rounds per
cold process and three after a populated restart. Each group launched
baseline and candidate guests in alternating order. Use nearest-rank
p95 on pooled cold-process samples, excluding the first open per boot
for repeat metrics.

| Diagnostic in ms | Fresh baseline | Search only |
| --- | ---: | ---: |
| First dispatch median (3) | 33.72 | 29.27 |
| Repeat dispatch p95 (90) | 15.99 | 13.11 |
| Repeat QML source load p95 (90) | 15.43 | 12.55 |
| Repeat command to first swap p95 (90) | 37.33 | 32.18 |
| First query-changing key p95 (93) | 16.89 | 14.81 |
| Typing p95 (463 / 462 query changes) | 13.83 | 12.46 |
| Clear sequence key p95 (186) | 9.48 | 9.81 |
| Backspace alone p95 (93) | 10.69 | 11.08 |
| Repeat notification sidebar dispatch p95 (90) | 24.00 | 22.24 |
| Repeat notification sidebar first swap p95 (90) | 30.46 | 26.82 |
| First sidebar incubation median / max (3) | 75.93 / 83.24 | 83.93 / 88.84 |

First dispatch samples were 33.72 / 30.08 / 67.16 ms and
25.41 / 42.23 / 29.27 ms respectively. The 67.16 ms event used
13.81 ms of GUI CPU. The candidate maximum used 11.56 ms. Populated
restart first dispatches were 39.73 / 33.01 / 46.64 and
33.60 / 34.47 / 27.12 ms. Three samples give limited evidence about
cold variability. Clear includes Ctrl+A and Backspace. Its p95 rose
0.33 ms against the paired baseline and stayed below SR7's 10.41 ms.

The unprimed first round produced four query changes from five injected
characters on two baseline and three candidate boots. All later rounds
and populated restarts produced five changes.
Priming the virtual keyboard with Shift yielded five changes in all
three rounds on both builds. These checks do not establish physical
keyboard behavior.

Release notification round-trip p95 rose from 10.50 to 11.82 ms.
Timed p95 was 14.59 and 11.95 ms respectively. The timed minus control
differences of 4.09 and 0.13 ms include boot variability. The Release
controls have no internal dispatch spans. Median Release RSS after
round 31 was 181.29 / 182.02 MiB. In separate idle guests, both builds
used 12 CPU ticks at 100 Hz over 60 seconds with stable RSS of
180.25 / 180.44 MiB.

Each independent series ran sequentially in baseline, candidate,
candidate, baseline order. Every boot preserved the original 30 focus
switches and 30 already-focused requests, including five launcher
overlaps. Keep the overlaps in the per-boot qualification metric.

| Activation p95 in ms | Baseline boots 1–2 | Candidate boots 1–2 | Baseline boots 3–4 | Candidate boots 3–4 |
| --- | ---: | ---: | ---: | ---: |
| Switching acknowledgement | 14.40 / 14.84 | 14.49 / 14.79 | 17.68 / 16.16 | 15.26 / 16.21 |
| Confirmed focus | 13.38 / 13.06 | 14.48 / 14.77 | 15.92 / 15.34 | 14.79 / 15.18 |
| Already focused | 28.44 / 24.51 | 27.30 / 26.53 | 29.19 / 18.46 | 18.60 / 20.91 |

Across four boots per build, all four first-open overlaps exceeded
20 ms. Candidate samples were 52.66 / 45.53 / 51.32 / 54.06 ms.
Repeat overlaps exceeded 20 ms in 5 of 16 baseline and 3 of 16 candidate
requests. Their maxima were 29.19 and 27.30 ms. The 100 other requests
per build had p95 of 18.46 and 18.12 ms. One per build exceeded 20 ms.
The 20.91 ms candidate reply in boot four had no overlapping GUI event
longer than 2 ms before receipt.

In the 27.30 ms repeat, Shell received the request after 25.63 ms.
Socket dispatch consumed 14.1 ms, followed by 1.3 ms of QML engine work
and 9.4 ms of Wayland processing. The 54.06 ms cold overlap spent
53.28 ms before receipt, including 45.0 ms in dispatch and 6.6 ms in
Wayland processing.

A separate candidate probe explicitly loaded the component and logged
layout and frame markers on the same clock as activation receipt.
One repeat spent 15.26 ms in source loading and 10.82 ms in configure.
The list grew from 254 to 383 logical pixels and receipt followed
configure by 0.04 ms. Already-focused p95 was 29.78 ms with the extra
probe and 37.89 ms in a separate Release activation guest with GUI
event tracing off. Both kept the disposable activation service. Boot
variation precludes a fixed instrumentation correction.

The 20 ms gate failed in three of four candidate boots. Keep SR8 on
hold, M13g qualification paused and M13h deferred. Investigate the two
initial layout passes and cold component wait separately.

Local verification passed 47 launcher and desktop-entry tests, seven
launcher surface tests, 19 sidebar tests, a QML smoke test, 151 cases
across six QML suites and compiled input under Holonight and Fusion at
1× and 1.25×. Architecture and metadata checks passed. Lint retained
12 unrelated warnings. The headless fixtures still logged missing
icons on both builds and the offscreen clipboard mock lacks a preview
provider. Release and Shell ASan rapid close, reopen and quit checks
verified all 112 layer roles were destroyed before their surfaces.
Qt was uninstrumented and leak detection was disabled.

#### SR7c — Launcher activation overlap

Local KVM runs used umbrella `af3eaf8`, Shell `2d2a4b2` and Qt
`67ed724`. See the [Shell design](../../holonight-shell/docs/sdd/shell-responsiveness.md#sr7c--launcher-activation-overlap).
Raw traces, workload sources, build hashes and the patch are under
`build/shell-responsiveness/SR7c/`. Fresh guests reused the SR7b
search-only baseline binaries. Compilation finished before qualification.
The earlier series under `prior/` predates the selection fix and is
excluded from both sides of the comparison.

In the baseline diagnostic, resolving the launcher URL took 41.99 ms
wall time and 0.38 ms of GUI CPU with no increase in runnable delay.
The footer Flow started at −24 px wide. Its implicit height fell from
147.64 to 18.91 px once the parent assigned the final width. This
resized the list from 254 to 383 px between rows four and five.
The list discarded an initial row zero before recreating it.

In the combined diagnostic, activation arrived at 10.88 ms during the
3.88–35.40 ms asynchronous load. During that interval the GUI thread
used 3.29 ms of CPU across all work and accrued 0.13 ms of runnable
delay. The explicit URL lookup before view loading took 0.01 ms,
followed by 5.89 ms in the enclosing source span. The first layout
created rows zero through six once at 383 px. Rows seven through
eleven followed the swap. Repeat lookups took at most 0.04 ms.
Guest counters cannot isolate host scheduling delays.

The footer and viewport pilots removed the redundant work. Replacing
per-icon connections with bindings and delaying offscreen caching until
the fade started still gave 31.52 and 24.15 ms already-focused p95 in
individual pilots. Neither justified a change to delegates or scrolling.
The synchronous hints and existing browse panel remain in place.

Three timed and three uninstrumented Release guests per build ran 31
rounds followed by populated restarts. Use nearest-rank p95 on pooled
cold-process samples. The first dispatch is the socket handler that
starts the load. On the candidate, construction runs later. The first
three candidate dispatches took 1.88 / 1.68 / 3.02 ms. Populated restart
medians were 30.97 / 3.00 ms.

| Launcher diagnostic in ms | Baseline | Candidate |
| --- | ---: | ---: |
| First dispatch median (3) | 28.46 | 1.88 |
| First command to swap median (3) | 41.30 | 40.22 |
| Repeat dispatch p95 (90) | 16.98 | 13.81 |
| Repeat configure p95 (90) | 13.88 | 16.84 |
| Repeat dispatch plus configure p95 (90 paired sums) | 27.52 | 27.96 |
| GUI CPU for those paired sums p95 | 26.85 | 27.19 |
| Repeat command to swap p95 (90) | 36.84 | 33.75 |
| First query-changing key p95 (93) | 17.24 | 16.02 |
| Typing p95 (463 / 462 changes) | 13.78 | 12.52 |
| Clear key p95 (186) | 9.50 | 9.51 |
| Backspace alone p95 (93) | 12.13 | 11.00 |
| Repeat notification sidebar dispatch p95 (90) | 24.61 | 22.38 |
| Repeat notification sidebar swap p95 (90) | 29.78 | 27.81 |
| First sidebar incubation median / max (3) | 88.06 / 90.70 | 91.69 / 92.02 |

Repeat dispatch met 15 ms. Swap missed 33.31 ms by 0.44 ms. First key
and typing improved against the fresh baseline but exceeded SR7b's
14.81 and 12.46 ms. Clear includes Ctrl+A and Backspace. The 0.01 ms
increase does not establish a meaningful difference. Removing the
redundant layout improved geometry and shifted work to configuration.
The paired sums show no net reduction in synchronous cost.

Release notification round-trip p95 was 13.79 / 13.70 ms. With tracing
it was 14.01 / 11.55 ms. The +0.22 / −2.15 ms differences include boot
variation. Release RSS medians after 31 rounds were 184.13 / 182.46 MiB.
Separate idle guests held 179.43 / 181.86 MiB and consumed 12 / 13 CPU
ticks at 100 Hz over 60 seconds.

Two independent series ran sequentially in baseline, candidate,
candidate, baseline order. Per-boot p95 includes all 30 focus switches
or all 30 already-focused requests, including five launcher overlaps.

| Activation p95 in ms | Baseline 1–2 | Candidate 1–2 | Baseline 3–4 | Candidate 3–4 |
| --- | ---: | ---: | ---: | ---: |
| Switching acknowledgement | 16.26 / 17.42 | 16.23 / 14.05 | 14.54 / 15.29 | 16.40 / 16.50 |
| Confirmed focus | 15.30 / 16.92 | 14.73 / 13.48 | 13.78 / 14.38 | 15.52 / 15.60 |
| Already focused | 33.89 / 33.21 | 28.20 / 29.94 | 24.53 / 18.42 | 18.33 / 24.16 |

Cold overlaps fell from 74.88 / 51.20 / 56.37 / 49.63 ms to
16.25 / 13.01 / 13.91 / 13.40 ms. Repeat misses rose from 6 to 10
of 16, with maxima of 33.89 / 36.63 ms. The other 100 requests per
build had p95 of 18.42 / 18.72 ms with one / zero misses. The worst
candidate repeat spent 34.66 ms before receipt. An 11.8 ms socket
handler and a 21.1 ms view event preceded receipt. Confirmed focus
met 50 ms in every boot.

One extra activation guest per build omitted GUI event logging while
retaining the activation overlay. Already-focused p95 was 14.11 /
24.11 ms. Tracing alone cannot explain the misses. Separate keys-only
pilots compared asynchronous loading alone, settled footer, footer
plus delayed model attachment, and delaying only the current index
with the settled footer. Across 60 repeats each, combined GUI CPU p95
was 25.31 / 24.98 / 24.36 / 25.66 ms. Wall p95 ranged from 42.85 to
59.25 ms with guest clock watchdog warnings. These diagnostics do not
establish a repeat latency advantage. Keep the single layout for stable
geometry and the verified removal of the discarded delegate.

In the standard workload, two baseline and three candidate first
rounds produced four query changes for five injected characters.
Every repeat and populated restart produced five. Priming the virtual
keyboard with Shift produced five changes in all three rounds per build.
Separate guests started typing at progressively shorter delays down to
zero. All sequences initiated after observed keyboard entry produced
five changes, including nine triggered directly by entry per build.
Keys sent before acquisition could miss the launcher on both builds.
Across seven primed cold starts per build, median time to keyboard
entry was 30.87 / 53.69 ms. Unprimed starts measured 61.99 / 60.02 ms
and can include virtual keyboard creation.

To investigate that difference, a single guest alternated both builds
in 12 blocks of four fresh Shell processes, reversing the order between
blocks. With a primed keyboard, median / p95 time to entry across 24
starts per build was 61.54 / 80.61 ms on baseline and 53.57 / 78.59 ms
on candidate. Median time to first swap was 71.20 / 62.61 ms. Of 40
characters per condition, the query changed 36 / 40 times on immediate
injection after entry, 31 / 31 times at 50 ms after command and
23 / 26 times at 35 ms. The earlier delay did not reproduce under
alternating starts. This tests a virtual keyboard only. Neither build
guarantees capture before the compositor grants keyboard focus.

The 20 ms gate failed in three of four candidate boots. Retain the
cold dispatch and geometry improvements. Keep SR8 and M13g qualification
paused, M13h deferred and PA-15 open. The Shell design describes a
separate initial-configure experiment. No Qt change was made.

Local verification covered 47 launcher and desktop-entry tests, the
launcher lifecycle and surface policy, five new loading tests repeated
on two offscreen outputs, three ownership tests, 19 sidebar tests, QML
smoke and six QML suites. The 28 launcher input cases passed with
compiled Holonight and Fusion at 1× and 1.25×. Architecture, metadata
and lint passed with 12 unrelated lint warnings. The headless fixtures
still reported missing icons and the offscreen clipboard mock lacks
a preview provider. Release and Shell ASan rapid lifecycle and shutdown
runs verified destruction of all 112 roles before their surfaces.
Qt was uninstrumented and leak detection was off.

#### SR7d — Initial Wayland configuration

**Rejected.** Retain SR7c in Shell and Qt. The candidate missed the
20 ms already-focused gate and the input measurements did not establish
parity. Keep SR8 on hold, M13g qualification paused, M13h deferred and
PA-15 open. See the [Shell findings and activation-dispatch proposal](../../holonight-shell/docs/sdd/shell-responsiveness.md#sr7d--initial-wayland-configuration).

Local KVM guests used umbrella `ae7207d`, Shell `d4e912e` and Qt
`67ed724`. The disposable candidate changed only initial presentation
for the launcher and clipboard. Shell linked against the staged Qt
package. The SR7c baseline binaries, activation overlay, guest workload
and runtime dependencies were reused. Compilation finished before
qualification. See `build/shell-responsiveness/SR7d/` for patches,
commands, binary hashes, guest archives and analysis.

In three unprimed diagnostic boots, six of twelve candidate repeat
requests reached the service before queuing presentation, three between
queue and execution and three after show returned. On baseline, five
arrived before the launcher configure and seven after show. All cold
requests arrived during asynchronous loading. Separate keyboard-primed
protocol traces showed receipt after show on all four repeats per build.
Keep these diagnostics separate from qualification.

In diagnostic d2, repeat 43 queued at 13.42 ms after launcher command,
received activation at 13.80 ms and began presentation at 14.36 ms.
The client finished in 16.06 ms from dispatch start. Repeat 55 queued
at 15.86 ms and began presentation at 26.67 ms. Resize through show
took 20.47 ms wall, 19.77 ms GUI CPU and 0.02 ms runnable delay.
Receipt followed at 47.19 ms and acknowledgement took 49.16 ms.
Guest counters cannot separate host scheduling effects.

Three timed and three uninstrumented Release boots per build ran 31
rounds and a populated restart. The table uses nearest-rank p95 pooled
across the timed cold processes unless marked otherwise. The initial
dispatch starts asynchronous loading. Swap starts at the launcher
command. For input, count only query-changing keystrokes during typing
and include both Ctrl+A and Backspace for clear.

| Local timing in ms | SR7c baseline | Deferred |
| --- | ---: | ---: |
| First dispatch median (3) | 1.66 | 1.35 |
| First dispatch after populated restart, median (3) | 1.95 | 2.70 |
| First command to swap median (3) | 39.91 | 37.05 |
| Repeat dispatch (90) | 11.22 | 12.10 |
| Repeat command to swap (90) | 25.64 | 27.54 |
| First query-changing key (93) | 16.05 | 17.32 |
| Typing (462) | 12.34 | 14.69 |
| Clear (186) | 10.18 | 11.51 |
| Notification sidebar repeat dispatch (90) | 23.44 | 20.89 |
| Notification sidebar repeat swap (90) | 27.58 | 25.94 |
| First sidebar incubation median / max (3) | 82.46 / 98.24 | 83.40 / 86.71 |

Both builds met 15 ms for repeat dispatch and 33.31 ms for swap.
The candidate exceeded the SR7c reference values of 16.02, 12.52 and
9.51 ms for first key, typing and clear. Boot variation limits causal
attribution.

Notification round-trip p95 across 93 samples per build was 12.91 /
10.60 ms in Release and 12.67 / 15.46 ms with tracing. The differences
of −0.24 / +4.86 ms include boot variation. Median Release RSS after
31 rounds was 182.36 / 180.75 MiB. Separate idle guests held 179.24 /
177.28 MiB and used 13 / 12 CPU ticks at 100 Hz over 60 seconds.

Two independent series each ran baseline, candidate, candidate,
baseline sequentially. Each boot includes all 30 focus switches and
30 already-focused requests. Five of the latter overlap launcher opens.
All 480 results matched the expected activation outcome.

| Activation p95 in ms | Baseline 1–2 | Deferred 1–2 | Baseline 3–4 | Deferred 3–4 |
| --- | ---: | ---: | ---: | ---: |
| Switching acknowledgement | 18.79 / 15.77 | 15.15 / 14.50 | 16.74 / 13.20 | 14.28 / 15.51 |
| Confirmed focus | 17.60 / 14.47 | 14.26 / 13.20 | 15.56 / 12.09 | 13.85 / 14.65 |
| Already focused | 24.60 / 23.45 | 18.31 / 24.99 | 22.94 / 26.59 | 17.45 / 17.22 |

Cold overlaps took 14.49 / 13.48 / 16.23 / 13.52 ms on baseline
and 13.29 / 13.77 / 12.35 / 13.96 ms with deferral. Repeat misses
fell from 9 to 5 of 16 and maxima from 31.97 to 26.63 ms. The other
100 requests per build had p95 of 19.08 / 18.44 ms with two / one
misses. Pooled already-focused p95 fell from 23.79 to 19.96 ms, but
candidate boot 2 still failed the per-boot gate. Confirmed focus met
50 ms in all eight boots.

In all six timed boots the unprimed keyboard produced four query
changes for the first five characters. All repeats, populated restarts
and three-round primed checks produced five. In the progressively
earlier tests, 40 unprimed sequences per build began after observed
keyboard entry. All captured five characters. With priming, one of 58 such
baseline sequences captured four and all 56 candidate sequences
captured five. This includes nine injections triggered by keyboard
entry per build, with 44 / 45 changes out of 45. Median cold entry over
seven fixed-delay starts was 48.69 / 49.58 ms unprimed and 49.61 /
50.96 ms primed. Unprimed timings can include keyboard creation.

The matched guest alternated 48 fresh processes in blocks of four,
reversing the order each block. Across 24 starts per build, keyboard
entry median / p95 was 53.75 / 65.72 ms on baseline and 55.58 / 72.80 ms
with deferral. First swap median / p95 was 63.51 / 77.24 ms and 65.87 /
82.62 ms respectively. Out of 40 characters per condition, query changes
totalled 40 / 40 on observed entry, 40 / 36 at 50 ms and 29 / 31 at
35 ms. Every incomplete matched sequence began before entry. These
virtual keyboard results give no evidence of earlier acquisition.

Local checks passed for the Qt host, the four private Sway scale
combinations and the installed-package consumer. Shell passed 32
launcher and sidebar tests, three ownership tests, four QML suites
and compiled input with Holonight and Fusion at 1× and 1.25×.
Architecture and metadata checks passed. Lint retained 12 warnings.
Guest logs include missing icon warnings. Release and Shell ASan
shutdown tests verified all 112 roles were destroyed before their
surfaces. A separate rapid toggle, clipboard replacement and pending
shutdown run verified seven more. Qt used Release and ASan leak
detection was off.

#### SR7e — Activation dispatch isolation

**Rejected at pilot.** Retain SR7c, keep SR8 on hold, pause M13g
qualification, defer M13h and leave PA-15 open. The dedicated receiver
entered earlier but still waited for GUI execution. The
[Shell design](../../holonight-shell/docs/sdd/shell-responsiveness.md#sr7e--activation-dispatch-isolation)
records the ownership boundary and a separate proposal to investigate
independent consumption of committed compositor state.

Local KVM guests used umbrella `060920f`, Shell `e8bcc0c` and Qt
`67ed724`. The two disposable builds reused the SR7d baseline objects,
labwc workload and lightweight client. A received on the GUI thread
and B on a dedicated thread. Both kept decisions on the GUI thread.
Compilation finished before measurement. The diagnostic monitor,
client and service were joined by unique sender and serial using
monotonic timestamps. The monitor records delivery of its own copy.
Guest thread CPU and schedstat runnable delay cannot isolate host stalls.

The matched sequential series used the SR7d runtime library hashes.
Each boot included 30 focus switches and 30 already-focused calls.
All 240 results matched expectations. Independent fixture events
confirmed all 120 focus switches. The table uses nearest-rank p95
in ms except for the single cold overlap and the repeat counts.
Acknowledgement includes client creation through exit.

| Metric | A1 | B1 | B2 | A2 |
| --- | ---: | ---: | ---: | ---: |
| Switching acknowledgement | 14.16 | 15.44 | 14.65 | 16.83 |
| Confirmed focus | 14.58 | 14.37 | 14.25 | 15.76 |
| Already focused | 18.70 | 18.61 | **24.01** | 24.74 |
| Cold launcher overlap | 9.53 | 11.56 | 14.67 | 12.17 |
| Repeat overlaps over 20 ms | 1/4 | 1/4 | 3/4 | 2/4 |
| Other already-focused calls | 18.01 | 18.15 | 19.48 | 19.20 |

Repeat misses increased from 3/8 to 4/8. Each candidate miss spent
9.31–15.91 ms queued for the GUI and 0.17–0.23 ms executing the
decision. All standard already-focused misses are shown in ms from client
start through receiver entry, then by elapsed phase. The tail includes
reply delivery and client exit.

| Boot / request | To entry | Validation and queue setup | GUI wait | Decision | Tail | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A1 / 43 | 27.45 | 0.11 | 0.01 | 0.25 | 1.46 | 29.28 |
| B1 / 37 | 12.87 | 0.20 | 15.91 | 0.23 | 1.29 | 30.49 |
| B2 / 37 | 12.88 | 0.17 | 9.31 | 0.20 | 1.68 | 24.24 |
| B2 / 49 | 12.09 | 0.29 | 9.41 | 0.18 | 1.27 | 23.24 |
| B2 / 55 | 10.22 | 0.17 | 12.21 | 0.17 | 1.24 | 24.01 |
| A2 / 37 | 33.51 | 0.35 | 0.02 | 0.17 | 1.89 | 35.94 |
| A2 / 43 | 22.88 | 0.11 | 0.01 | 0.18 | 1.57 | 24.74 |
| A2 / 52 (unrelated) | 17.11 | 0.29 | 0.05 | 0.51 | 2.35 | 20.31 |

Among the other 50 already-focused calls per build, p95 was
18.70 / 18.43 ms with one / zero misses. Repeat launcher socket
dispatch p95 was 14.47 / 12.37 ms and command to first swap was
33.09 / 31.08 ms. With eight repeats per build these are maxima.
Supplemental contention followed the standard workload. In six
calls per condition per build, misses were 0 / 3 during clipboard
replacement, 3 / 3 during sidebar opening and incubation, and 4 / 5
during rapid dismissal. The separate keyboard smoke check recorded
four query changes for five characters on the first unprimed attempt
and five on both repeats in every boot. Every clear changed the query.

The earlier diagnostic series used the SR7c staged libraries without
the additional keyboard probe. Its B boots reached 17.81 / 19.14 ms
already-focused p95 and repeat misses fell from 5/8 to 2/8. Client
startup varied and GUI waits still reached 13.68 ms. Keep those
samples separate. The matched pilot failed the 20 ms gate and showed
no reduction in misses, so full qualification, including Release
controls, idle, RSS and extended keyboard testing, did not proceed.

Local checks passed for 79 focused Shell tests, including the two-output
launcher case. A private-bus ASan harness exercised the receiver and
decision with a real window catalog and simulated provider and model.
It accounted for 41 calls including 38 delayed replies across invalid
requests, identity and profile changes, restore, loss, concurrent
clients, disconnect, timeout, destruction and shutdown. Guest logs
retain missing icon warnings. See `build/shell-responsiveness/SR7e/`
for the overlay, test harness, guest archives, hashes, per-call CSVs
and analysis. The matched boots are `a3p b3p b4p a4p` in order.

#### SR7f — Independent compositor state

**Stopped at the protocol gate.** Retain SR7c and target synchronous
GUI show and incubation work. Keep SR8 on hold, M13g qualification paused,
M13h deferred and PA-15 open. No SR7g command prototype.

At umbrella `1883ee7`, Shell `06fa8fc`, Qt `67ed724` and System Services
`e0c1d6e`, a private wlroots 0.20.3 provider delivered identical commits
to independent connections. Two windows A and B matched the same desktop
ID. After focus moved A → B → C, separate GUI publications selected B
and coalesced publication selected A. Both the committed reader and the
reader after an additional sync selected B. A new connection could not
distinguish that history from A → C. The [Shell investigation](../../holonight-shell/docs/sdd/shell-responsiveness.md#sr7f--independent-compositor-state)
details the publication schedules and lifetime rules.

The protocol lacks the GUI publication history required for selection
parity even with fixed, unambiguous desktop identity. This triggered
the planned early stop before receiver integration, guest stall tests
and ABBA. No latency projections, overhead estimates or guest regression
claims follow from this check. The local ASan protocol probe passed,
as did 17 focused System Services and 79 Shell tests, including a
separate two-output run. See `build/shell-responsiveness/SR7f/` for the
probe, wire trace, hashes and test logs.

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
