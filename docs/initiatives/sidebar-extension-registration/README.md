# Sidebar Extension Registration

**Status** — Draft

Shell uses a single sidebar registry keyed by stable tab IDs. Each registration supplies a label, fallback icon, QML component, and optional preferred width and local SVG icon. Shell discovers explicitly enabled local extensions at startup.

Local acceptance covers built-in navigation, loading a staged extension without a rebuild, skipping disabled entries, and rejecting duplicate built-in IDs.

Desktop widgets and custom status extensions are future work.

See the [Shell design and extension manifest](../../../holonight-shell/docs/sdd/sidebar-extension-registration/README.md).

## Opening a registered tab

The [Shell CLI guide](../../../holonight-shell/docs/sdd/sidebar-extension-registration/README.md)
documents `holonight-shell --open-sidebar [tab-id]`. Outage Watch checks the
shell's help before its tray activation calls the command with
`outage-watch.schedule`. Build the shell with CLI support and enable the Outage
Watch tab before testing tray activation. Verify locally with the sidebar
closed and open, and check activation with an older or unavailable shell.
