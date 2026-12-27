# Files bookmark management integration

[Config table editing](../../holonight-config/docs/sdd/table-editing/DESIGN.md)
precedes [Files bookmark management](../../holonight-files/docs/sdd/bookmark-management/DESIGN.md).
Build and install Config into a disposable prefix first. Files consumes
the installed HoloNight::Config target and the existing HolonightQt::Appearance
DocumentWatcher. No Settings, shared browser or XDG user directory changes
are involved.

An ordered array is one conflict value. Files supplies the version 1 schema,
visible-to-source mapping and reviewed conflict baseline. Config protects
unrelated content, verifies candidate semantics and distinguishes failures
before replacement from a committed file with failed directory sync.

## Verification

1. Run Config document and storage cases, installed consumer and container checks.
2. Configure Files with the installed provider. Run focused offscreen cases,
   then `task check:integration -- --siblings ..` from Files to build current
   providers into a clean prefix, run portable checks and stage the runtime.
3. Verify native menus, keyboard focus, fractional scaling, unavailable
   destinations and two-instance conflicts manually before closing M2.

Publication, provider revision changes, umbrella pins and live deployment
remain separate steps.

## Automated verification on 2026-12-27

Config passed both CTest registrations, including its installed consumer,
and container acceptance. Files integration with sibling providers passed
24/24 CTest registrations in both runs, static and QML checks, Release staging,
the isolated desktop launch and both filesystem isolation tests.

After the integration snapshot, a regression exposed deletion of a
version-only document while adding the first bookmark. Files now includes
the version edit whenever the collection is absent. The final host build
passed 100 focused cases and the portable smoke lane (721 passed, seven
skipped). The additional tests passed inventory checks. The updated app
passed staged offscreen startup with the same installed Config provider.
Native acceptance remains open.
