# Sidebar Extension Registration

**Status** — Draft

**Scheduling** — Initially on hold until Outage Watch passes local acceptance. The daemon checkpoint and local sidebar acceptance passed on 2026-12-09.

The shell will use a single sidebar registry keyed by stable tab IDs. Each registration supplies a label, icon, QML component, and optional preferred width. The shell owns discovery of explicitly enabled local extensions and loads them without a rebuild.

Outage Watch is a private standalone project and the first external consumer. Its daemon owns schedule retrieval, persistence, freshness, and notifications. Its private tab consumes the session D-Bus snapshot and change signal, and reports freshness and service availability.

Before shell implementation begins, Outage Watch must pass fixture and controlled-clock checks, a live comparison for group `2.1` against the operator's published schedule, and desktop notification delivery. Sidebar acceptance covers built-in navigation, loading the private tab without rebuilding, and recovery after a daemon restart.

Desktop widgets and custom status extensions are future work.

See the [Shell design and extension manifest](../../../holonight-shell/docs/sdd/sidebar-extension-registration/README.md).
