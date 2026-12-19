# HoloNight umbrella

Before changing UI or theme contracts, read the [theme usage rules](docs/design/theme-usage.md).

## Codex session scope

The repository where the session starts defines its scope for the entire session.
Start cross-repository work and umbrella work, including changing component
pins and coordinated installation, from the HoloNight umbrella root.

If the session starts in a component checkout or any directory within it,
keep edits, Git operations, and verification scoped to that component. If the
task requires work in the umbrella or another component, stop and tell the
user which work must be done from a new session at the umbrella root. Changing
directories or invoking tools against another checkout does not broaden the
session's scope.

Read CONTRIBUTING.md. Preserve repository boundaries, installed-package tests, and the
installer staging, ownership, collision and conservative uninstall protections.
Build deployed binaries against host dependencies; container binaries are acceptance only.
Use Conventional Commits. Do not publish repositories or images without authorization.

Before executing a supplied plan, evaluate each step for relevance, cost, and redundant
checks. Apply the proportional-verification guidance in CONTRIBUTING.md. Explain material
departures from the plan before expensive work; proceed within the authorized scope
without routine approval requests.

## Package-manager deployment

Use the build tree, a staging directory, or a disposable root for development.
For an explicitly requested live package-manager deployment, run
`./scripts/install.sh holonight-pkg-manager` from the umbrella checkout. If a required
check fails or the installer refuses deployment, report the blocker. Never copy the
helper directly into the live system, run a privileged component install, or edit the
installer's ownership records to bypass deployment checks.
