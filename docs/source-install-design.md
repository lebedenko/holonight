# Source installation state and explicit retry

The umbrella coordinates source installation. Components continue to own CMake
packages and installed-consumer tests. Native caches under `.source-install` are
separate from development and container acceptance builds. Container outputs
never become deployment inputs.

`scripts/install_catalog.py` is the component catalog: provider edges, build
options, Arch requirements, and refresh hooks. An explicit selection expands
through installed dependents only. Arch uses local checkouts for explicit
selections. Fedora validates the umbrella pins for every selection. CMake validates required
installed package versions before deployment. Full installation enforces umbrella
pins. The development ecosystem builder also reads this catalog.

Preparation holds an exclusive lock on the persistent workspace directory inode.
CMake and Ninja always run; their dependency tracking decides what recompiles.
Full builds reuse `.source-install/build` and the stable staging prefix. Explicit
selections use distinct caches, so installed-provider and coordinated package
paths do not share CMake cache entries. Each preparation gets an independent
payload directory, source-content identities, build options, host package
identity, and six-column payload inventories. Prefix reconciliation preserves
identical files and timestamps and removes obsolete inventoried entries.

Completed preparation publishes a pointer only after all components succeed.
`--resume` loads that exact preparation, validates every payload and host package
identity, and performs no configure or build. Source edits do not affect it.
Failed preparations and deployments remain available for diagnosis.

Deployment holds a target-wide lock on the persistent state directory inode at
`/var/lib/holonight/source-install`. That directory is never uninstalled. Approved
payloads are copied into private state and validated before deployment intent is
published. `transaction.json` retains previous ownership, intended ownership,
actions, and completed steps. Intent is fsynced before mutation; publication uses
atomic replacement and directory fsync. Retry accepts each action only in its
previous or intended state. A conflicting administrator change stops recovery.
Refresh failures leave the transaction pending after ownership publication.
Recovery is explicit forward completion, without automatic rollback or an
atomic replacement of the whole ecosystem.

`scripts/install_state.py` validates the shared six-column format, entry types,
modes, digests, paths, duplicate ownership, and non-directory ancestors. Install
merges selected records with untouched records. Uninstall and obsolete cleanup
retain original evidence for modified files, including repeated removal attempts.
Deployment verification checks the files delivered by the current transaction.
Directories may be shared and are removed only when empty. Symlinked ancestors
are rejected for deployment and preserved during removal.

The `holonightd` payload moves `holonight-agentd.service` from
`/usr/lib/systemd/system` to `/usr/lib/systemd/user`. Normal obsolete-file cleanup
retires the unchanged managed system unit. Local acceptance covers upgrades with
unchanged, modified, and untracked copies of the old unit, plus uninstall of the
new managed unit. See the [agent daemon usage guide](../holonightd/docs/holonight-agentd-usage.md)
for per-account activation.

A normal `task install` or `--resume` can replace untracked regular files and
symlinks at exact staged destinations. Both HoloNight portal descriptors and the
Images runtime reject unmanaged collisions. A normal upgrade can
also replace modified regular files under `/usr/bin/` and `/usr/libexec/` when
the previous and staged inventories both record an executable owned by the same
selected component. Recorded execute bits determine eligibility even when the
live file has lost those bits.

Deployment queries the target root's pacman file inventory once per attempt
when there are replacement candidates and stops if the inventory is unreadable
or claims a candidate. The journal records the observed live and staged states,
including hashes and modes. Atomic replacement discards the old entry without
a backup. An identical untracked entry keeps its inode and enters the ownership
manifest. After interruption, `task install -- --resume` rechecks package
ownership and preserves any destination that matches neither the recorded
previous state nor the staged state. If the staged state is already present,
retry completes without copying the entry again. Saved preparations and
pending journals can resume with obsolete adoption fields present, and existing
backups remain on disk.

On Fedora, prerequisite approval precedes DNF and local RPM builds. Preparation
records RPM package identity and the selected native Qt metadata. Fedora
normalization uses the staged Qt provider's QML module and relocates vendor units
and tmpfiles before recording inventories. Deployment checks the target's RPM
database for every non-directory write or removal, including missing destinations
and managed entries, and rechecks pending actions on resume. RPM keeps possession
of the prerequisite files. See [Fedora installation](fedora-source-install.md)
for the runtime layout, activation and acceptance procedure.

Protected Images generations remain lease-managed, verified protected copies
with a two-generation bound. Writers serialize on the stable parent directory
inode; new operations create no ownership-sensitive lock files. The umbrella
journal authorizes Images generation publication and control-file writes before
they occur. The Images journal records allowed previous/intended states; recovery
rejects unexpected changes. The resulting generation inventory is merged into
the same pending umbrella transaction before manifest publication. Journaled
staging uses the runtime filesystem so generation publication remains atomic
when the system mounts /usr and /var separately.

New upgrades of an existing managed runtime check generation leases before
replacing any consumer files. The umbrella journal records that activation
follows consumer installation and inventory verification. Resume rechecks
completed files before entering or resuming the Images transaction. If a
retired generation becomes busy after preflight, the previous selector stays
in place and the saved upgrade can resume once the lease is released.

Running processes retain their loaded code across file replacement. A live
rollout of the AVIF and HEIF bundle requires a maintenance window that
quiesces old image consumers, including installed dependents such as Settings,
until activation and ownership publication finish.

Legacy conversion remains maintenance-only, with consumers stopped. Reserved
legacy locks require complete payload ownership validation and must be empty,
root-owned regular files with mode 0644 and protected ancestors. Explicit
maintenance records quarantine intent durably before moving them into retained
backups. Other unowned files are never inferred to be installer output.

Verification uses disposable roots, inert application fixtures for ordinary
ownership and recovery, and a host-built Images helper for protected runtime
acceptance. Container acceptance remains a separate integration gate.

Before marking an install complete, deployment verifies selected ordinary files
and symlinks against their prepared inventories (including modes and SHA-256),
after refresh hooks. A mismatch leaves the transaction pending for explicit retry.
Managed Images resources keep their existing generation validation. Successful
verification prints the deployed component revisions. Resume explicitly reports
that it deploys saved payloads rather than rebuilding current checkouts.

For the package manager on the host, deployment checks systemd's effective helper
ExecStart after daemon-reload. A previous running helper inode is reported without
restarting it: package transactions must finish, and the helper normally exits
60 seconds after becoming idle. Reopen GUI applications to load their newly
installed code. A desktop-shell restart is not needed for helper activation.

## Host configuration and administrator actions

Arch `greetd` owns the `greeter` account declaration. Its vendor
`/usr/lib/sysusers.d/greetd.conf` leaves the home unset in the observed
`greetd 0.10.3-2` package, so sysusers defaults to `/`. Changing the vendor
declaration would set a default for new accounts. Existing accounts require
an explicit migration.

Arch preflight warns when the Greeter is selected for the live root and the
account home is `/`. A safe migration requires stopping greetd and ensuring
the greeter account has no processes. Stopping the login manager can disrupt
the session running the installer, and alternate-root installs must preserve
host accounts. Login-manager activation, local PAM settings, and personal
portal routing overrides are administrator or user actions. See
[known installation issues](known-issues.md) for the supported procedures and
the [Arch greetd package tracker](https://gitlab.archlinux.org/archlinux/packaging/packages/greetd/-/issues)
for packaging reports.

## Opt-in GRUB archive

The [GRUB component](../holonight-grub/README.md#package-and-install) owns theme
generation, asset validation, packaging, and manual activation. It has no
desktop component dependencies. The umbrella checks its build tools on Arch
and Fedora, builds from bundled assets in the preparation directory, and
stages its single archive through the existing ownership transaction.
Scoped install is explicit. Full removal selects the component when its
archive is recorded in the manifest. The archive transaction leaves boot
files and settings alone.

`tests/test_install_grub.py` exercises disposable roots with Arch and Fedora
package inventories, including preflight, collision, resume, and conservative
removal. The component's CTest suites cover the archive payload and standalone
installer.
