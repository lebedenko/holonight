# Shared HoloNight search engine — Coordination Ledger

## Native feedback — 2026-10-16

The user explicitly deferred finder ranking quality to this initiative. In the
Shared File Selection Toolkit walkthrough, a Home query for `finder-match` showed
unrelated long source paths ahead of the expected fixture filenames. Reproduce
with a completed index and add representative relevance cases before changing
ranking; do not infer final ranking from partial scan results.

Background Home warmup remains implemented and its focused lifecycle tests pass.
The toolkit triage separately confirmed slower extracted traversal; that regression
belongs to toolkit closure rather than being deferred here. See the
[measurements and scope decision](../shared-file-selection-toolkit/TASKS.md#finder-triage-after-native-feedback).
Broader end-to-end indexing performance work remains appropriate here after the
extraction regression is resolved.

| ID | Repository | Deliverable | Depends on | Local SDD | State | Commit | Verification |
|---|---|---|---|---|---|---|---|
| S-001 | `holonight-search` | Installed search engine and performance evidence | — | [SDD](../../../holonight-search/docs/sdd/shared-search-engine/README.md) | Done | `d12e441` | 2026-09-30: Release CTest (6 tests), installed consumer, REUSE, two-million-path benchmark passed; canonical `main` verified at this revision. Latest CI query returned no runs. |
| S-002 | `holonight-files` | Replace prototype ranking, retain finder UI | S-001 | [SDD](../../../holonight-files/docs/sdd/shared-search-adoption/README.md) | Done | `7593bd3` | 2026-09-30: implementation `51cef84` and documentation closure `7593bd3` published on canonical `main`. Twelve focused finder tests, Release build, formatting, and focused tidy passed. User confirmed shortcuts, roots, hidden toggle, both term orders, responsiveness, navigation, and scan reuse. At the single latest CI check, [one run succeeded](https://github.com/lebedenko/holonight-files/actions/runs/36774136288) at `7593bd3` and [another was in progress](https://github.com/lebedenko/holonight-files/actions/runs/36774136325). |
| S-003 | umbrella | Review pinned revisions and integration | S-001, S-002 | — | Done | `d12e441` + `7593bd3` | 2026-09-30: canonical remotes and clean submodule trees verified at both pinned revisions. Provider `ctest --test-dir build/release --output-on-failure` passed 6/6 and installed `search-consumer` ran; Files `files-smoke --gtest_filter='PathFinderModel.*'` passed 12/12 and `bash tests/shared_provider_revisions_test.sh .` passed. The previously verified Release Files build and two-million-path benchmark use unchanged implementation code at these pins. `task license-check` passed for the umbrella and submodules. The user completed the native finder check at the same Files implementation revision. |

## Reopened adjustment cycle — 2026-10-02

The user reported that Shared Search needs adjustments and cannot yet be considered Integrated.
S-001–S-003 retain the historical 2026-09-30 delivery evidence; they do not accept the pending adjustments.

| ID | Repository | Deliverable | Depends on | Local SDD | State | Commit | Verification |
|---|---|---|---|---|---|---|---|
| S-004 | umbrella | Specify reported behavior, expected results, owning repositories, exact baselines and adjustment work packages | Approved exclusion/reload plan | Files exclusion SDD below | Done | This checkpoint | 2026-10-02: approved Files-only exclusion/reload scope; exact Files baseline `2b8da3fccc0829a2b9c33b79e56304e9861f7b97`; provider unchanged |
| S-005 | umbrella | Verify corrected published revisions and native finder behavior | S-004, S-006 | — | Planned | — | Files published and pinned; pending baseline lint resolution and corrected-revision integration |
| S-006 | `holonight-files` | Search indexing exclusions, search config reload, diagnostics and cache invalidation | S-004; unchanged pinned provider | [SDD](../../../holonight-files/docs/sdd/search-index-exclusions/README.md) | In Progress | `b6e4a9680faba9fde74eed0d2cbebe193d5d2aa5` (published) | Baseline `2b8da3fccc0829a2b9c33b79e56304e9861f7b97`; 38 focused tests, 27 CTest entries, changed-file tidy, remaining checks and isolated runtime passed; user native acceptance confirmed 2026-10-02. Implementation `823a921` plus documentation closure `b6e4a96` published and pinned at user request. Full task check remains blocked by baseline tidy errors; final reacceptance pending |

`Done` records a locally verified repository commit. The initiative becomes `Integrated` only after S-005 records integration checks and the required native result for the adjusted delivery.

## Files publication and pin — 2026-10-02

The user authorized publication and pinning after reviewing the recorded baseline lint blocker.
Files implementation `823a921` and documentation closure `b6e4a96` were sent in one `git push origin main`.
`git ls-remote origin refs/heads/main` confirmed canonical `lebedenko/holonight-files` at
`b6e4a9680faba9fde74eed0d2cbebe193d5d2aa5`; the Files working tree is clean. This checkpoint updates only
its gitlink; the search provider pin is unchanged. The umbrella checkpoint remains local.

CI checked once, without waiting or polling: the latest available run was **Licensing**, revision
`b6e4a9680faba9fde74eed0d2cbebe193d5d2aa5`, status `in_progress`, conclusion not yet available,
[run 37007830595](https://github.com/lebedenko/holonight-files/actions/runs/37007830595).
This records that run's state, not successful CI or an older revision's acceptance.

Documentation-only closure changed no application code after the recorded focused tests, CTest, native check
and isolated runtime acceptance. Documentation links, REUSE and diff checks passed before publication.
The user accepted the native exclusion/reload behavior at the same implementation code. Required full local lint
is still blocked by the recorded baseline findings; S-006 remains In Progress and S-005 remains Planned.
Publication and pinning do not mark Shared Search Integrated. No final umbrella integration is claimed.

## Search roadmap

This cycle uses the checked-out components and a disposable Release prefix.
The original S-005 and S-006 acceptance requirements remain open. Publication
and pins need separate approval. The [measurements](ROADMAP.md) record local
evidence and the outstanding latency target.

| Milestone | Local state | Owner and verification |
|---|---|---|
| M0 | Measured | Search fixtures, Files model and filesystem profile. A representative fixture covers the original Home report. |
| M1 | Verified locally | Search and File Browser. Both term orders, file suffixes, ancestor and filename tests. |
| M2 | Verified locally | Search and Settings. Weighted records, input order and binding isolation. |
| M3 | Verified locally | Files. Two successful choices across restart, decay and literal priority. |
| M4 | Verified locally | Settings recovery enabled. Files fallback exceeds budget and stays disabled. |
| M5 | Open | File Browser and Search. Common mixed query remains above 100 ms p95. |
| M6 | Evaluated | Postings and demand-started watches tested. No usable locate database. |
| M7 | Verified locally | Qt commands and Shell applications use the installed provider when present. |
