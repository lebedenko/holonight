# Notification settings

Install [Shell](../../holonight-shell/docs/sdd/notification-settings.md) first
and [Settings](../../holonight-settings/docs/sdd/notification-settings.md)
second. They share the session bus contract
`org.holonight.Shell.NotificationSettings1` on `org.holonight.Shell`.
Settings uses the existing `notifications` activation action. Neither component
needs a new build dependency or a rules migration.

Stage both binaries and point a private bus at the staged Settings activation
service. Use temporary XDG directories. Check cold and warm activation, send
a notification, change its rule and verify suppression. Restart Shell with
the same configuration and verify both the saved rule and Settings reconnection.
Repeat with another owner of `org.freedesktop.Notifications` to check the warning.
Run the sidebar harness and Settings window tests with the installed Qt modules.
