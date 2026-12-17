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

**Failed on Codex CLI and App Server 0.178.0. Automatic enrollment remains gated.**

The local probe used fresh Git repositories, isolated Codex homes, synthetic authentication, and a
disposable shared daemon for each run. It initialized a WebSocket connection on the daemon's Unix
control socket, sent `thread/start` with the target `cwd`, then sent `thread/read` with the returned
UUID and `includeTurns: true`. It verified empty history, closed that connection, and launched
`codex resume <uuid>` with the same options as the corresponding normal launch. An earlier run
without `includeTurns: true` failed with `no rollout found for thread id`. The probe captured the
TUI's own startup RPCs and read back the attached thread. It submitted no prompt.

| Case | Result |
| --- | --- |
| Trusted defaults | `thread/start` and `thread/resume` matched on model, reasoning effort, approval policy, sandbox, active permission profile, working directory, and workspace roots. |
| `-m gpt-6-sol -s workspace-write -a never` | All seven fields matched, including the explicit `never` policy and a null active permission profile. |
| `-C` targeting a second repository | All seven fields matched. The response reported the target repository as both working directory and workspace root. |
| Fresh repository, accept trust | Both TUIs showed the trust prompt before their startup RPC and recorded the project as trusted. Normal startup applied the project's `high` reasoning effort. Resume reported a null reasoning effort. |
| Fresh repository, exit from trust prompt | Ctrl+C exited both TUIs. Neither sent a TUI start or resume request or recorded project trust. |
| `-p compat`, configured with `low` effort | Neither invocation exposed a startup RPC on the default shared-daemon socket. With `--remote unix://` both reported `low`, but normal startup reported a null active permission profile and resume reported `:workspace`. Seeding `sandbox: workspace-write` with the native workspace roots and `low` effort still produced `:workspace` on resume. |

The successful shared-daemon handoffs in the default, flags, directory, and trust-acceptance cases
reached the idle prompt with the exact seeded UUID and an empty turn history. Both default launches
produced persisted empty rollouts classified as `vscode`. After equivalent reads with
`includeTurns: true`, the default `thread/list` and the CLI resume picker returned zero rows for
both. The picker explicitly requested both `cli` and `vscode`, so the observed source made no
difference in this comparison.

The smallest settings mismatch uses a fresh repository with
`model_reasoning_effort = "high"` in `.codex/config.toml` and no CLI overrides. Adding the native request's `runtimeWorkspaceRoots` to the seed preserved the trust prompt
and reproduced the effort mismatch. A second retry set the workspace roots and permission
profile together with the expected effort. The seed response reported `high`, the TUI skipped
the trust prompt, and resume reported a null effort.

## Native startup registration checkpoint

**Automatic enrollment remains gated on Codex CLI and App Server 0.178.0.**

The smallest observed failure was a single ordinary TUI in a fresh Git repository. After
accepting project trust, the TUI received a successful `thread/start` reply and reached the
idle prompt. The trusted `SessionStart` hook wrote zero records before the TUI closed.

The [local probe](../../build/codex-compat.py) runs with `--registration`. It starts a
disposable shared daemon for each case, verifies persisted trust for the hook in the disposable
Codex home, and assigns a distinct `HOLONIGHT_AGENT_SESSION_ID` to each TUI. The hook records
only the inherited launch ID, the session ID, and the working directory. The probe associates
shared-daemon RPC replies with the TUI using Unix socket peer PIDs. It submits no prompts.

| Case | Result |
| --- | --- |
| Two ordinary TUIs in the same trusted repository | Both reached idle. Their `thread/start` replies returned distinct UUIDs. The hook wrote zero records. |
| Two ordinary TUIs with `-C` | Both replies reported the target repository and distinct UUIDs. The hook wrote zero records. |
| Two ordinary TUIs with `-p compat` | Both reached idle. The shared socket exposed zero startup RPCs and the hook wrote zero records, leaving no UUID pair to compare. |
| Fresh repository, accept trust | The TUI showed the trust prompt, then received a successful startup reply. The hook wrote zero records. |
| Fresh repository, exit from trust prompt | Ctrl+C exited the TUI with zero startup requests and zero hook records. |
| Explicit resume after closing an ordinary TUI | The probe used a UUID from the wire as a control because the hook captured none. An empty-history read materialized the rollout. `codex resume <uuid>` reached idle and its `thread/resume` reply returned that UUID. The hook wrote zero records for the new launch ID. |

All five disposable daemons stopped successfully. Local evidence is in
`build/codex-startup-v6batrkv/`. These runs establish that the hook supplied no usable
pre-prompt registration. They do not establish when it would run after a prompt.
Directory and timestamp matching cannot distinguish concurrent launches in the same repository.

## Launch-specific socket checkpoint

The [local probe](../../build/codex-compat.py) runs this matrix with `--launch-sockets`.
Each remote TUI uses `--remote unix://PATH` with its own mode-0600 socket, relayed to
one disposable App Server per case. The probe binds the launch ID to the startup
reply on that socket. It records startup UUIDs, the seven settings under comparison,
and trust and startup outcomes. It submits no prompts. Ordinary controls use fresh
repositories with equivalent setup. The comparison normalizes the disposable root paths
and distinguishes missing settings from explicit null values.

| Case | UUID and trust outcome | Settings versus ordinary startup |
| --- | --- | --- |
| Two concurrent launches in one trusted repository | Both reached idle with distinct UUIDs, each tied to its launch socket. | Active permission profile changed from `:workspace` to null. The other six fields matched. |
| `-p compat` | The private socket returned the UUID and reported low reasoning effort. | Ordinary startup reached idle with zero startup RPCs on the shared socket. The seven-field comparison was unavailable. |
| `-C` to a second repository | The reply returned the UUID and the target working directory. | Active permission profile changed from `:workspace` to null. The other six fields matched, including the target workspace root. |
| Fresh repository, accept trust | Ordinary startup prompted for trust before starting the thread. The remote TUI started a thread and reached idle without displaying the prompt. | Reasoning effort changed from high to null, sandbox from workspace-write to read-only, and active permission profile from `:workspace` to null. The other four fields matched. |
| Fresh repository, exit from trust prompt | Ordinary startup exited with zero startup requests. The remote TUI displayed no trust prompt and returned a startup UUID. | The remote trust-exit path could not be exercised. |
| Explicit resume | After an empty-history read, both modes resumed their original UUID before any prompt submission. | Active permission profile changed from `:workspace` to null. The other six fields matched. |

**Automatic enrollment remains gated.** A single remote launch in a fresh, untrusted
Git repository returned a UUID and reached idle without the trust decision the ordinary
TUI presented. The permission-profile mismatch also reproduced in trusted defaults.
The registration design checkpoint remains open. All ten disposable daemons stopped
successfully. Local evidence is in `build/codex-startup-fuauf4ka/`.

## Dependency order and acceptance

1. [Codex issue #68958](https://github.com/openai/codex/issues/68958) tracks the startup signal
   request. See the [local reproduction draft](codex-startup-upstream-report.md) for details.
   Keep automatic enrollment gated pending a Codex build with a supported invocation-specific
   signal after trust resolution and before the first prompt.
2. Rerun the no-prompt matrix on that build with disposable daemons and equivalent ordinary
   startup controls. Cover two concurrent launches in one repository, `-p`, `-C`, accepting
   trust, exiting at the trust prompt, and explicit resume. For each successful launch, verify
   that the signal is tied to its own invocation and that its UUID matches the App Server
   conversation, including the original UUID on resume. Require zero enrollment signals on
   trust exit. Compare effective model, reasoning effort, approval policy, sandbox, active
   permission profile, working directory, and workspace roots against ordinary startup. Require
   evidence for all seven fields, including for `-p`.
3. After the matrix passes, design and implement daemon registration and activation and the shell
   terminal launch and history consumers. Verify them on a private D-Bus session with a disposable
   App Server.
4. Stage both components together. Exercise detach, approval, completion, exact UUID activation,
   expired toast activation, and two sessions in the same directory through the existing alias.
5. Migrate the user notification settings and HoloNight-specific hooks with the replacement
   delivery path verified. Advance both umbrella pins after successful local acceptance.
