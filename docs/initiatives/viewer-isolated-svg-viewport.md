# Viewer isolated SVG viewport

The [Images overlay](../../holonight-images/experiments/svg-viewport/README.md)
renders captured, self-contained static SVGs into a viewport-sized image using
the canvas transform in device coordinates. The
[Viewer lab](../../holonight-viewer/experiments/svg-viewport/README.md) owns
document and view revisions, coalescing and presentation. Linked SVGs, clipboard
rendering and production integration are outside this experiment.

## Reproduce

Run from the umbrella checkout on a Linux host with Qt 6.11 or later, bubblewrap,
a running systemd user manager and cgroup v2. The staging command builds matched
native Release packages. The runner uses the existing privileged test stager to
verify disposable root-owned bundles under `/run`, exercises them as the
ordinary user and removes the staging directory when it exits. The default
assumes a configured sudo askpass. Use `--sudo=-n` with cached sudo credentials.

```sh
mkdir -p build/svg-viewport
bash holonight-images/experiments/svg-viewport/stage.sh \
  build/svg-viewport/native /usr/lib/qt6/plugins
cmake -G Ninja -S holonight-viewer/experiments/svg-viewport \
  -B build/svg-viewport/lab -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_PREFIX_PATH="$PWD/build/svg-viewport/native/clipped"
cmake --build build/svg-viewport/lab --parallel 4
python3 holonight-images/experiments/svg-viewport/test_wire.py \
  build/svg-viewport/native/clipped-build/holonight-images-helper
python3 holonight-viewer/experiments/svg-viewport/run.py \
  build/svg-viewport/native build/svg-viewport/lab/viewer-svg-viewport \
  build/svg-viewport/results
```

Use new staging and results directories for each run. The raw CSV records
per-trial runtime and SVG outcomes, launches and phase times. The summary gives
median and nearest-rank p95 over successful frames and counts failures
separately. The 20 trials rotate path order for each fixture and device scale.
The timer starts before each scripted canvas update and ends at the first
offscreen Qt Quick frame swap carrying that revision. Inputs are resident in
memory and intrinsic geometry is supplied by the fixtures. Device scales are
simulated through canvas geometry and device-sized presentation surfaces.
The common presentation step includes a blit for all paths. Physical compositor
latency, file I/O, production document loading and continuous gestures are
outside the measurements. Timed runs disable phase tracing.

## Whole-document limit

The fixtures declare a 631 × 397 intrinsic size. Images' 256 MiB output budget
allows 67,108,864 four-byte pixels. Whole-document output crosses that limit at
approximately 16.37× physical magnification. At 32× it would require
20,192 × 12,704 pixels, or about 979 MiB. The whole-document baseline returned
`ResourceLimit` on the zoom and pan cases at both device scales. The clipped
path's 640 × 400 and 1,024 × 640 surfaces use about 0.98 and 2.50 MiB respectively.

## Measured decision

**Qualify clipped one-shot rendering for a Viewer integration experiment.**
The protected Release run on Arch Linux, Qt 6.12.1 and an Intel Core
i9-14900HX passed the 250 ms open and 150 ms settled zoom or pan p95 gates in
every case. Continuous gesture quality remains an integration criterion.

| Fixture | Scale | Open median / p95 (ms) | Zoom median / p95 (ms) | Pan median / p95 (ms) |
|---|---:|---:|---:|---:|
| Fractional view box | 1× | 97.3 / 106.2 | 100.1 / 112.3 | 99.4 / 110.1 |
| Fractional view box | 1.6× | 106.4 / 114.8 | 102.2 / 112.2 | 103.1 / 112.6 |
| Embedded raster | 1× | 100.4 / 106.9 | 101.8 / 112.1 | 104.8 / 114.8 |
| Embedded raster | 1.6× | 106.9 / 116.3 | 112.2 / 126.3 | 112.5 / 125.0 |
| Complex SVG | 1× | 116.5 / 123.9 | 105.1 / 115.1 | 107.7 / 116.1 |
| Complex SVG | 1.6× | 129.3 / 140.1 | 111.0 / 115.7 | 111.5 / 122.2 |

The clipped path presented all 360 frames with 360 worker launches. The
direct canvas also presented all 360, with zero launches and worst-case p95s
of 33.3 ms open, 14.8 ms zoom and 13.2 ms pan. The whole-document baseline
launched 360 workers and presented all 120 open frames. Its open p95 reached
126.8 ms and all 240 deep-zoom and pan requests hit the output limit.

The independent comparison found zero differing pixels across 14 checks,
including fit and panned 32× at both device scales, a rotated and resized
case, and the frame presented after rapid navigation. The lab rejected
linked SVGs, oversized input and output, and an invalid transform. Cancellation
after readiness and deliberate worker termination returned no pixels and left
their scopes empty or removed. The post-run scan found no new populated
worker scopes.

The clipped path's per-case startup medians were 76.5–85.5 ms, including
runtime verification. Its request/reply operation medians were 3–35 ms.
Startup dominates these settled requests, but the measured latency gives
no reason to open a bounded per-document renderer experiment for this milestone.

Raw samples, the per-case summary for all three paths and verification logs are
under the ignored `build/svg-viewport/final-qualification/` directory. CSV path
values 0, 1 and 2 identify direct, whole and clipped. Step values 0, 1 and 2
identify open, zoom and pan.
