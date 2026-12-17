# Request for a launch-correlated conversation UUID before the first prompt

HoloNight launches the ordinary interactive Codex CLI in a terminal and needs the exact
App Server conversation UUID to associate that window with the conversation. Multiple
Codex processes can start in the same directory at the same time.

## Minimal reproduction

Observed on Linux with Codex CLI and App Server 0.178.0. Start with a fresh Git repository,
an isolated Codex home with synthetic authentication, and a disposable shared App Server.
Install a user-level `SessionStart` command hook that reads JSON from stdin and appends
the payload's `session_id` and `cwd` plus an inherited launcher ID to a file. Approve the
hook and verify that `hooks/list` reports it as trusted.

1. Launch ordinary interactive `codex` with a unique launcher ID in its environment.
2. Accept the project trust prompt and wait until the input prompt is ready.
3. Check the hook capture before closing the TUI. Submit no prompt.

The TUI reached idle and received a successful `thread/start` reply carrying its UUID
on the shared Unix control socket. The hook capture contained zero records. This
observation covers startup through the idle prompt.

Two related controls explain why the socket observations alone are insufficient.

| Control | Observed result |
| --- | --- |
| Ordinary `codex -p compat` in a trusted repository with the profile set to low reasoning effort | Both concurrent TUIs reached idle. The shared control socket exposed zero startup RPCs from those TUIs, and the hook wrote zero records. |
| `codex --remote unix://PATH` through a dedicated socket into the disposable App Server, in a fresh untrusted repository with project reasoning effort set to high | The remote launch returned a UUID and reached idle without showing the trust prompt. The ordinary control prompted for trust. After acceptance the ordinary startup reported high reasoning effort, workspace-write sandbox, and the `:workspace` active permission profile. The remote reply reported null effort, read-only sandbox, and a null active permission profile. |

The local HoloNight probe runs these cases from the umbrella root with
`python3 build/codex-compat.py --registration accept profile` and
`python3 build/codex-compat.py --launch-sockets accept exit`. It requires Python with
`pexpect`, Git, and the Codex CLI on PATH. The probe uses a separate disposable daemon
per run, associates shared-socket replies with TUI peer PIDs, and submits no prompts.

## Requested contract

Could Codex expose a supported opt-in startup signal for an ordinary interactive invocation?
The launcher needs to receive the exact App Server conversation UUID after project trust
is resolved and before the first prompt can be submitted. The signal should be attributable
to that specific invocation even during concurrent launches in one directory. It should
carry the newly created UUID on start and the attached UUID on explicit resume. Exiting
at the trust prompt should emit zero enrollment signals.

Enabling the signal should preserve ordinary startup behavior and effective model, reasoning
effort, approval policy, sandbox, active permission profile, working directory, and workspace
roots. The transport can be chosen by Codex maintainers as long as the launcher can reliably
attribute the signal to its own invocation.
