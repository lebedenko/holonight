# Agent delivery and Active Window coordination

The [shell](../../holonight-shell/docs/sdd/agent-window-binding.md) provides
`BindAgentSession(sssaus) → b` on `org.holonight.Shell.WindowActivation1` at
`/org/holonight/Shell`. The [activity daemon](../../holonightd/docs/sdd/agent-delivery.md)
sends session ID, provider ID, icon, ordered unsigned process IDs and launch
title. The shell returns whether it resolved a window. The existing
`RequestWindowActivation(aus)` uses the same descriptor. SessionRemoved and
bus owner changes invalidate associations.

Build the shell provider first, then the daemon and launcher. Older peers
retain the existing activation method. Stage both components before updating
the pins. Review the two guarded Codex commands in `/hooks` before live use.

Private-bus acceptance covers one branded completion and approval, no native
override on direct or failed launches, all installed icons, replay and delivery
errors. On Hyprland check two Ghostty windows with the same process, launch
agents from matching project names, click notifications after title changes
and verify bar icons and titles per output. Exit each agent and check that
ordinary terminal presentation returns. Keep unrelated terminal settings intact.
