# Contributing

Before changing UI or theme contracts, read the [theme usage rules](docs/design/theme-usage.md).

Keep verification proportional to the change. Start with focused regressions and checks for directly affected paths. Broaden verification only to address a concrete remaining risk, and reuse valid results when the tested inputs have not changed. Documentation-only changes need review and whitespace checks, without builds or automated suites.

Use `task build` and `task test` for incremental native CMake/CTest work. Native builds
consume installed packages; use `CMAKE_PREFIX_PATH` for an explicit development prefix.
Use `task format` for the pinned formatter and `task check` for container acceptance.
Full component and ecosystem acceptance are CI/release gates. Run them locally when
affected packaging, dependency contracts, shared interfaces, or evidence of wider
failures justify the scope; use `task check:integration` for relevant installation/runtime
acceptance. Container builds use fresh build/prefix directories, separate from
`build/dev` and `build/release`.
clangd reads `build/dev/compile_commands.json` directly.

Umbrella builds, container builds and clang-tidy use all available CPUs by default.
Set `JOBS=4 task build` or `JOBS=4 task check` to override the job count. Container
acceptance detects CPUs inside Docker and logs the selected count. Native component
builds use Ninja defaults; limit them with `CMAKE_BUILD_PARALLEL_LEVEL=4 task build`.
Native ecosystem tests use private D-Bus sessions without host service activation.

Routine changes need verification appropriate to the change and a commit explanation; update user documentation when
behavior changes. Substantial designs need one local SDD describing intent, decisions,
interfaces and acceptance. Cross-project changes need one umbrella note linking local
designs and stating contracts, dependency order and integration checks. Historical SDDs
remain historical. No separate planning, readiness, handoff or closure commits are required.
Keep routine logs and generated evidence in ignored build directories or CI artifacts.
Provider and consumer implementation may proceed together; publish providers before
consumer commits that reference them. Update umbrella pins per coherent milestone.

Use Conventional Commits. Preserve component boundaries and installed-package tests.
The umbrella owns coordinated installation and conservative uninstall.

See the [clang-tidy translation contract](docs/initiatives/clang-tidy-compatibility.md)
for synchronized standalone helpers and focused analysis verification.
