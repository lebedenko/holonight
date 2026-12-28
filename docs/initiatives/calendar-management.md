# Calendar management

1. [Shell sidebar and synchronization](../../holonight-shell/docs/sdd/calendar-management.md)
   keep the month grid independent of source availability. Calendar1 exposes
   status and retry on the existing Shell session service.
2. Install [Config](../../holonight-config/docs/sdd/named-tables.md) first,
   then Shell or its standalone configuration build. That build supplies both
   the schema and the optional calendar client package.
3. Build [Settings](../../holonight-settings/docs/sdd/calendar-management.md)
   against those installed packages. Account edits and week start share the
   Shell TOML save. No Shell process is required to edit accounts.

Install Shell's schema and calendar client together before rebuilding Settings.
New ICS entries use hostname and url_keyring_key. Test legacy removal and
replacement with a fake keyring before using live accounts.

The installed calendar client also provides color resolution. Calendar1 adds
collection metadata without changing existing fields. Test duplicate UIDs,
cache upgrades and the keyboard picker against the same staged provider.

The final Shell pin adds activeEvents alongside upcomingEvents. Check offline
start and end transitions, reminder boundaries, and both sidebar tabs with
the offscreen harness. No deployment or remote event changes are required.

Run the Config document and installed consumer checks, Shell calendar, HTTP,
sidebar and package tests, and Settings document, calendar startup and package
tests. Check both built-in themes offscreen and run QML lint and registration.
Use private session buses and disposable configuration for acceptance.
