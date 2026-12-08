# Isolated SVG grid thumbnails

Files and Viewer share the File Browser grid thumbnail decoder and its source
revision contract. Build and stage Images, Thumbnails, and File Browser in
dependency order, then build Files and Viewer against the staged packages.
The grid uses the installed Images SVG source transaction and isolated PNG
decoder. The Thumbnails request revision is mandatory for disk hits when the
grid supplies one. [File Browser design](../../holonight-file-browser/docs/sdd/isolated-svg-grid/README.md)

Run host-native Release regressions with a disposable cache and the staged
Images runtime. Run Files `GridThumbnails.*` and Viewer
`ThumbnailDecoder.*:ThumbnailProvider.*:ThumbnailGrid.*`. Verify a retarget
during decoding leaves no delivered pixels or committed PNG. Trace remote
rejection to verify that the decoder opens no disk thumbnail.

## Host measurement

The workload queued 36 self-contained SVGs at a 320-pixel bound with the
normal 16-thread limit on the test host. Timings are medians of five untraced
runs and measure the first and last successful texture response. A separate
trace counted launches and checked cleanup. Both builds used the same staged
Images runtime.

| Cache state | Baseline first / full | Candidate first / full | Baseline / candidate launches |
| --- | ---: | ---: | ---: |
| Cold | 28.8 / 81.1 ms | 145.4 / 388.2 ms | 0 / 36 |
| Disk | 153.6 / 350.2 ms | 261.0 / 677.9 ms | 36 / 72 |
| Memory | 0.120 / 0.125 ms | 0.150 / 0.219 ms | 0 / 0 |

The traced runs left no worker scopes. The cold and disk latency increases
warrant profiling and optimizing helper startup before expanding isolation
to Viewer's full canvas.

## SVG grid latency follow-up

The grid uses the cache-aware Images transaction with capable bundles and
shares one Images runtime owner for protected SVG generations. Mutable bundles
continue to verify the full inventory per launch. See the Images transaction
and File Browser selection contracts for capability, cleanup, and cache
publication. [Images design](../../holonight-images/docs/sdd/shared-isolated-svg-preview/DESIGN.md)
[File Browser design](../../holonight-file-browser/docs/sdd/isolated-svg-grid/README.md)

Each row reports first and last successful texture delivery in milliseconds
over five interleaved Release trials. Each grid queues 36 items at a 320-pixel
bound with the normal 16-thread limit. The expensive corpus uses 2,400 filled
paths per SVG. The current isolated implementation is the baseline for each
runtime class. The render-only control measures a cold fixed-bound
operation without cache lookup or commit.

| Runtime and implementation | Original cold | Original disk | Expensive cold | Expensive disk |
| --- | ---: | ---: | ---: | ---: |
| Mutable, current isolated | 140.0 / 358.9 | 250.6 / 661.6 | 169.7 / 416.6 | 257.7 / 683.7 |
| Mutable, isolated render-only | 129.9 / 340.9 | — | 146.7 / 401.8 | — |
| Mutable, same-worker PNG | 133.5 / 354.1 | 133.8 / 371.0 | 158.7 / 425.6 | 138.4 / 372.6 |
| Mutable, in-process SVG context | 19.1 / 43.9 | 133.5 / 350.3 | 58.7 / 161.6 | 137.1 / 358.0 |
| Managed, current isolated | 153.5 / 378.2 | 276.4 / 736.0 | 175.7 / 465.9 | 296.1 / 746.4 |
| Managed, isolated render-only | 151.3 / 367.2 | — | 187.3 / 435.8 | — |
| Managed, same-worker PNG only | 153.1 / 381.8 | 149.8 / 363.7 | 174.2 / 451.7 | 150.7 / 407.8 |
| Managed, shared generation only | 93.5 / 289.5 | 153.1 / 499.7 | 114.5 / 339.2 | 184.4 / 534.8 |
| Managed, combined | 110.8 / 292.6 | 92.2 / 263.2 | 115.6 / 329.2 | 108.7 / 285.1 |

Same-worker PNG decoding improved median original full-grid disk latency by
44% with a mutable bundle and 51% with a managed bundle. Shared generation
validation improved median original managed cold latency by 23%. Each target
case improved in all five paired trials, and both optimizations met the 10%
first-thumbnail and other-case regression limits. Retain both. The combined
managed run improved original cold and disk latency by 23% and 64%.

The final traces observed 36 worker launches for 36 cold renders, 36 for 36
valid disk hits, and zero for memory hits on both corpora and runtime classes.
No traced worker scopes remained. The isolated baseline launched 72 workers
for 36 valid disk hits. Native staged Files and Viewer regressions and Images,
Thumbnails, and File Browser installed-package tests passed, including the
older-bundle disk fallback. Protected tests covered selector replacement,
failed selection, recovery, and launch disablement after cleanup failure. The
remote-reference trace opened no cached PNG. Retarget and cancel traces
delivered no pixels, committed no PNG, and left no worker scope.

A separate phase run on the original corpus reported these per-request medians
in milliseconds. Worker operations include the protocol round trip and parent
validation. Disk lookup excludes the PNG decode round trip. Terminal cleanup
shows worker exit and scope verification separately.

| Runtime and cache | Capture | Per-launch verification | Launch | SVG inspection | Disk lookup | SVG render or PNG decode | Worker exit | Scope cleanup |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Managed cold | 0.009 | <0.001 | 77.0 | 2.84 | 0.034 | 2.12 | 1.23 | 12.49 |
| Managed disk | 0.013 | <0.001 | 64.5 | 2.25 | 0.73 | 2.67 | 0.99 | 14.73 |
| Mutable cold | 0.017 | 47.66 | 64.4 | 1.97 | 0.018 | 1.58 | 0.72 | 12.69 |
| Mutable disk | 0.021 | 49.75 | 63.7 | 3.11 | 0.90 | 3.60 | 0.91 | 14.26 |

The first managed selection and concurrent waiters reached 45–49 ms in this
run. Subsequent selection checks and lease acquisitions had a median below
0.004 ms. Across the expensive corpus, median SVG inspection and render each
stayed at or below 13 ms, while launch took 55–77 ms. The measured residual
supports investigating launcher startup separately while preserving terminal
cleanup verification.

## SVG worker attachment timing outcome

All capture checks passed across five paired runs of the original 36-SVG
grid with a fresh cache and a managed runtime. Each of the 180 traced worker
launches matched exactly one cgroup attachment event, and all ten runs
delivered 36 textures and verified worker cleanup. With recording enabled,
the median paired changes were −3.7% for first texture and −3.9% for full-grid
delivery. Both absolute changes were below the 5% overhead threshold.

The pre-attachment median exceeded the post-attachment median in every trial.
Three post-attachment medians reached 3 ms and two fell below it. The decision
rule requires all five medians to reach 3 ms for a parent wakeup prototype, or
all five to fall below 3 ms with pre-attachment leading for a systemd scope
startup investigation. The mixed result closes this round without selecting
an optimization. Keep the current SVG worker launch path and hold both
follow-ups.
