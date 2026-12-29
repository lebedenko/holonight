# Desktop notification toast accents

The [agent notification bridge](../../holonightd/docs/holonight-agentd-usage.md)
sets the string hint `category` to `x-holonight.agent.activity` on every
`org.freedesktop.Notifications.Notify` call, including replacements.
The [shell](../../holonight-shell/README.md) uses the exact value to select
`accentBlue` ahead of chat detection. Critical urgency always selects `error`.
This hint affects toast presentation only. The [activation contract](agent-notification-window-activation/README.md)
and ownership of notification actions stay unchanged.

Either component can be updated first. Older shells ignore the category and
older agents omit it. Blue agent toasts require both updates.

For integration verification, run the daemon’s staged `tests/agent_bus.py`
under `dbus-run-session` to check provider hints and activation. Run the shell’s
notification and toast palette tests, then visually check critical, agent,
chat and regular toasts under a compositor.
