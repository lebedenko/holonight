# Shared search roadmap

## Ownership and integration

Build [Search](../../../holonight-search/docs/sdd/search-ranking/README.md)
first, then [File Browser](../../../holonight-file-browser/docs/sdd/recursive-search/DESIGN.md),
[Qt](../../../holonight-qt/docs/sdd/command-search/README.md) and
[Shell](../../../holonight-shell/docs/sdd/launcher-search/README.md).
[Files](../../../holonight-files/docs/sdd/finder-learning/README.md) and
[Settings](../../../holonight-settings/docs/sdd/keyboard-shortcuts.md) use
the installed targets in the same Release prefix. The umbrella catalog brings
Search into coordinated Qt and Shell builds. Their standalone builds can
still use the existing policies without the optional package.

The shared index owns ranking, cancellation and UTF-16 offsets. Consumers
select fields and eligible records. Files owns navigation and history. File
Browser owns scanning and snapshots. The portal and file browser retain
folder membership filtering and listing order. The portal has no new
ranking policy. Settings keeps literal matches ahead of fuzzy rows.

The command palette uses stable command IDs. An enabled visible command
must dispatch before it counts as selected. The launcher uses desktop files
and separates app and action rows. Only completed launches qualify for future
learning. Both surfaces currently use ranking without history. Window
overview, clipboard and package search have separate eligibility and
ordering rules. Content, media, embeddings and local model research remain
outside this initiative.

## Release measurements

Local host, GCC 16.2, i9-9900K, 16 logical CPUs. Each scale query used 20
samples on identical two-million-path inputs. The model alternated a trailing
space and waited for a reset. The provider measured warm indexing separately.
fzf reread the entire file on each sample. Times are p95 in milliseconds.

| Query | Provider before | Provider after | Files before | Files after | fzf with ingestion |
|---|---:|---:|---:|---:|---:|
| lambda | 25 | 8 | 19 | 9 | 177 |
| lambda audit | 27 | 8 | 17 | 10 | 371 |
| audit lambda | 16 | 8 | 14 | 9 | 215 |
| document 42 | 234 | 115 | 161 | 128 | 1006 |
| d | 153 | 69 | 125 | 50 | — |
| document | 218 | 94 | 174 | 84 | — |
| lambda 499992 | 14 | 7 | 10 | 7 | — |
| zzzzzz | 13 | 7 | 10 | 7 | — |

All eight ordinary queries improved against the original baseline. The mixed
common query still misses the Files 100 ms target. A 12-worker experiment
reached 238 ms for that query, so the eight-worker cap stays. Provider index
time fell from 5.85 to 3.64 seconds. The Files model reached its first useful
result in 30 ms at 8,192 paths and stable results in 4.85 seconds. Baseline
times were 40 ms and 5.85 seconds. Peak Files RSS fell from 1,882,960 to
1,619,240 KiB. Model reset p95 ranged from 1 to 21 µs. Cancellation took
193 µs in the provider. Common typo recovery took 486 ms for `documetn`
including the ordinary miss. The selective `lambad audit` took 8 ms.
Files therefore leaves recovery disabled.

On `/usr/include`, 50,044 entries, traversal fell from 71.4 to 60.2 ms
and snapshot writing from 17.3 to 6.5 ms. Snapshot reading took 51.8 ms
and reconstruction 50 ms. The snapshot held 1,903,307 bytes. Process
peak RSS during refresh fell from 163,592 to 152,732 KiB. The run read
4.62 MB and wrote 1.91 MB through process I/O counters. Kernel storage
counters were zero on this cached run. The refresh model p95 was 2 ms.
These figures describe a warm filesystem and a disposable state directory.

## Relevance and small collections

The representative fixture put `holonight-files` first in both term
orders. The two `finder-match` files led the long source name on the
completed index both before and after. The original Home tree and screenshot
were unavailable, so the original report remains unconfirmed. The three
`image service` suffix queries all ranked their intended file first.
The `md` tie with `image-service.md.cpp` became a 52-point lead.
The general scoring experiment with doubled gap penalties and first-boundary
bonuses preserved the original top results and left the suffix tie, so
general scoring stays unchanged.

The 30, 100 and 200 record warm tests used 100 samples per query. The
largest measured p95 was 195 µs. The 200-record index built in 245 µs.
Recovery found the shortcut in 23 µs p95 for that collection. Settings
also measures the full binding conversion, build, search and row filtering
in its shortcut regression. With 200 bindings, end-to-end p95 was
565 µs for `shft sper` and 473 µs for `shfit spuer`.

## Indexing decisions

The experimental postings table used 243,334,672 bytes and 1.94 seconds
of ingestion. The shortest posting still selected 2,000,000 candidates
for `d` and 1,992,031 for `document`. The experiment rebuilt a narrowed
index and checked the same IDs and scores against full search. It took
2.3 seconds for common queries and 15 ms for `lambda audit`. Keep the
existing masks. A direct posting iterator would need separate evaluation.

Neither plocate nor mlocate was available. No locate assistance was adopted.
A demand-started inotify experiment on 10,100 temporary files took 98 ms
to start versus 110 ms for the standalone scan. It used 20 µs of CPU
over one idle second and produced no idle disk I/O. A build-shaped burst
of 200 events was complete with 100 watches. A simulated limit of 20
watches missed 160 changes and needed a 98 ms recovery scan. Retain the
existing cache and refresh policy. This experiment measured a bounded
prototype, with no long-lived service or background process.

## Reproduction

Use the Release `holonight_search_benchmark --relevance`, then
`holonight_search_benchmark 2000000 paths.txt` and
`holonight_search_benchmark --postings paths.txt`. Compare the same file
using `scripts/ci/compare-fzf.py` in Search. Run `files-finder-benchmark
--persist /usr/include` and `files-finder-benchmark 2000000` in Files.
The Linux watch trial is `python3 tests/benchmark_indexer.py` in Files.
Check provider CTest, installed Search and browser consumers, the Qt
installed package, launcher tests, Settings shortcuts and Files finder,
exclusion and cache tests before changing pins.
