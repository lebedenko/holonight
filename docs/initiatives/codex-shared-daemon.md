# Codex shared daemon integration

Status: Draft

HoloNight tracks a Codex conversation by its App Server UUID. Closing or replacing a terminal only
changes its window association. Notifications can use the UUID to activate the conversation after
the toast expires or the agent daemon restarts.

## Repository contracts

- [holonightd agent delivery](../../holonightd/docs/sdd/agent-delivery.md) owns launcher enrollment,
  conversation persistence, read-only App Server polling, and branded notification delivery.
  Extend `org.holonight.AgentActivity1` with conversation registration and activation. Registration
  carries the UUID, original project directory, and current process/window association. Activation
  resolves the UUID against persisted daemon records.
- [HoloNight Shell notification history](../../holonight-shell/docs/sdd/notification-history) owns
  persisted notification actions. Accept a conversation reference only from the verified session bus
  owner of the agent service. History activation delegates UUID lookup to the agent daemon.
- [Existing window activation](agent-notification-window-activation/README.md) provides the first
  activation attempt. If the daemon cannot resolve a live association, the shell resolves the
  current default terminal through MIME settings and launches structured arguments for
  `hn-agent-run codex resume <uuid>` in the stored directory. Suppress repeat launch requests
  while the first launch is pending. Report activation failures in the shell.

The daemon uses `thread/read` for runtime state and `thread/turns/list` for persisted turn
outcomes, including after reconnect or unload. Use `thread/items/list` to find the final assistant
message when needed. Persist the UUID, project directory, last observed turn and state, and
notification delivery identifiers. Resolve pending attention on state transitions and deduplicate
delivery per UUID, turn, and transition.

## Compatibility checkpoint

A disposable Codex 0.178.0 shared daemon accepted a WebSocket upgrade on its Unix control socket.
`thread/start` followed by `thread/read` returned an empty conversation UUID. Both normal
interactive startup and an explicit resume of the daemon-created conversation displayed the
project trust screen.

In trusted test projects, a normal launch with `-m gpt-6-sol -s workspace-write -a never` reached
the idle prompt and displayed GPT-6 Sol. With the same options, `codex resume <uuid>` found the
path of the precreated conversation but failed during TUI bootstrap with
`thread/resume failed: no rollout found for thread id` (code `-32600`). The metadata read alone
does not establish that the empty thread can be resumed. The retry set `includeTurns: true` on
the initial read. The TUI then reached its idle prompt with the requested model and project
directory, and the rollout metadata contained the expected UUID. The precreated conversation was
recorded with the `vscode` source. Effective permissions, the profile override, and any effect
of the recorded source on the CLI workflow remain unverified. The probe used an isolated Codex
home, a disposable daemon, and no submitted turn.

## Dependency order and acceptance

1. Verify the launcher handoff on 0.178.0 for trusted and untrusted projects and compare effective
   model, approval policy, sandbox, profile, and working directory with ordinary startup.
2. Implement the daemon registration and activation contract and the shell terminal launch and
   history consumers. Verify them on a private D-Bus session with a disposable App Server.
3. Stage both components together. Exercise detach, approval, completion, exact UUID activation,
   expired toast activation, and two sessions in the same directory through the existing alias.
4. Migrate the user notification settings and HoloNight-specific hooks with the replacement
   delivery path verified. Advance both umbrella pins after successful local acceptance.
