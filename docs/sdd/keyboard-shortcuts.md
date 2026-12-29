# M13 keyboard shortcuts

One profile travels between managed HoloNight Desktop, Hyprland, Sway and
stock labwc sessions. A missing or disabled profile preserves native behavior.
Only an explicit Settings save activates management. See the
[user guide](../../README.md#desktop-shortcuts) and
[limitations](desktop-limitations.md#keyboard-shortcuts--m13).

## Contracts and dependency order

1. [Config](../../holonight-config/docs/sdd/keyboard-shortcuts.md) owns
   version 1 of `$XDG_CONFIG_HOME/holonight/shortcuts.toml`. Each action
   overrides all its alternatives together. Empty means disabled. Removing
   the override restores defaults. Approvals belong to combinations across
   sessions. Command arguments remain data throughout editing and validation.
2. [System Services](../../holonight-system-services/docs/sdd/keyboard-shortcuts.md)
   maps IDs to native actions, inspects bindings and generates projections.
   A conflict without approval leaves the native binding active. Layout
   switching takes precedence even with approval. Shell consumes the installed
   `renderPersonalHyprland` API at login and save. The private Lua wrapper
   resolves candidates against live handles on each configuration load.
   Verify the installed consumer and nested Hyprland activation together.
3. [Appearance Adapters](../../holonight-appearance-adapters/docs/sdd/keyboard-shortcuts.md)
   composes the private labwc XML on every render. [Shell](../../holonight-shell/docs/sdd/keyboard-shortcuts.md)
   selects native entrypoints, includes private fragments, owns dispatch
   and delegates reload. No service or extra daemon is needed.
4. [Settings](../../holonight-settings/docs/sdd/keyboard-shortcuts.md)
   owns recording, names, grouping and explicit conflict decisions. It
   stages a validated profile before invoking the helper. Conditional
   rollback protects newer edits. Unmanaged sessions save for later.

Install Config and System Services first, then the adapters and Shell,
then Settings. The umbrella source installer builds each consumer against
installed packages and owns the staged payloads. No changes to the window
manager or the layout document are required.

## Action IDs

| Group | Identifiers |
| --- | --- |
| Shell | `shell.launcher`, `shell.clipboard`, `shell.workspace-overview`, `shell.window-overview`, `shell.sidebar` |
| Applications | `app.files`, `app.settings`, `app.terminal` (current terminal), `app.<uuid>` resolved by desktop entry ID |
| Windows | `window.close`, `window.minimize`, `window.maximize`, `window.fullscreen`, `window.next`, `window.previous`, `window.focus.<direction>`, `window.show-desktop` |
| Workspaces | `workspace.previous`, `workspace.next`, `workspace.activate.<1–10>`, `workspace.move-window.<1–10>` |
| Commands | `custom.<uuid>` resolved to an executable and argument vector |

`app.terminal` invokes `holonight-shortcut terminal` without a profile lookup.
Verify Super+Return twice, change the terminal association in a disposable
configuration, then repeat without reloading. Check native restoration with
management off and leave the Sway baseline unchanged.

## Local acceptance

The table distinguishes capabilities from physical verification. Full means
the listed isolated scenario passed. Partial means narrower coverage or
limited backend capability. Physical results are recorded separately below.

| Acceptance area | Desktop | Hyprland | Sway | Stock labwc |
| --- | --- | --- | --- | --- |
| Action availability | Partial | Partial | Partial | Partial |
| Recording | Partial | Partial | Partial | Partial |
| Two active alternatives | Full | Full | Full | Full |
| Native conflict detection | Partial | Partial | Partial | Partial |
| Application launch | Full | Partial | Partial | Full |
| Command dispatch | Full | Full | Full | Full |
| Live reload | Partial | Full | Full | Partial |
| Physical position matching | Partial | Partial | Partial | Partial |
| Persistence and reset | Partial | Partial | Partial | Partial |
| Personal source preservation | Full | Full | Full | Full |
| Failure recovery | Partial | Partial | Partial | Partial |

Run the Config suite, Compositor tests and installed consumer, adapter CLI
tests, Shell session and shortcut tests and Settings shortcut and controls
checks. Repeat the optional compositor runs described in the component
designs. The labwc variants used virtual keys and a service stub to signal
real private compositors. Sway and nested Hyprland used virtual keys and a
simulated session finalizer. They also shared a saved profile across a
session change. Recording tests use Qt key events. The application picker
and helper tests cover discovery, resolution, missing apps and argv.

### Physical acceptance

M13 remains open. The [Phase II roadmap](desktop-functionality.md) tracks
three independent requirements.

| Area | Status | Remaining work |
| --- | --- | --- |
| Functional · PA-01 through PA-14 | Passed on all four sessions on 2026-12-28. | M13a can start. |
| Visual · M13c | Local Settings review · 2026-12-28 | See [Settings evidence](#m13c-settings-evidence). Physical session checks remain separate. |
| Performance · PA-15 | Desktop installed dispatch failed. Idle CPU retest passed. PA-15 open. | Complete [M13d acceptance](ecosystem-performance.md#pa-15-status-and-handoff) across sessions. |

#### M13c Settings evidence

Reviewed offscreen software renders of the [Settings redesign](../../holonight-settings/docs/sdd/keyboard-shortcuts.md)
in HoloNight Dark and Light at 100%, 125% and 150%. The review covered
the 1244 and 924 logical pixel widths, wrapped alternatives, the 480-high
recorder, live scheme changes and both comparison layouts. At 924 pixels
long footer results elide with the full message available on hover.

The default and Fusion controls runs passed, along with the Hyprland,
Sway and unknown-session fixtures. The default session fixture uses labwc.
The controls fixture uses disposable settings, application discovery and
private D-Bus sessions. It checks page geometry, read-only search, category
state across visits, all filters, keyboard navigation, recording, manual
reassignment, application and command creation, reset and external revision
handling. It does not exercise physical Wayland inhibition or compositor
dispatch. The functional evidence below predates the UI redesign. M13d
performance measurements remain separate.

#### Functional evidence

Reuse PA-01 and PA-11 across sessions. On Hyprland, physical retests
confirmed native precedence after the duplicate dispatch fix, replacement
cancellation and approval, and one registration per tested combination.
Physical recording, US/UA position matching, window and workspace actions,
native restoration after disablement and three lock cycles passed. In a
disposable runtime the installed helper restored the original Lua after a
simulated reload failure and accepted the retry. Shared editor and command
argument checks reuse Desktop evidence. Check ownership after every save.
Keep live changes and physical input under tester control. Use disposable
environments for malformed profiles and induced failures.

On 2026-12-28 Sway passed physical recording, Shell, window, workspace,
application and command dispatch, conflict handling, native resize mode,
US/UA position matching, disablement, reactivation, launcher defaults
and three lock/unlock cycles. The tester reported no queued actions.
After restoration all 21 files matched the login baseline and the tester
confirmed native and managed dispatch with Super+F3 inactive.

Sway PA-12 passed with real Sway validation and simulated
reload responses. The installed helper restored the previous fragment
byte for byte and accepted the retry. In a separate disposable configuration,
the helper warned about incomplete inspection and left a device-specific
binding intact despite replacement approval. Sway validated the resulting
configuration with the same key assigned in default and resize modes.
Physical mode and device-specific dispatch were outside this check.

On 2026-12-28 stock labwc passed recording with manual fallback, Shell,
window and workspace actions, application and command dispatch, conflict
handling and US/UA position matching. Disabling management restored all
19 personal bindings in order. Reactivation restored the saved profile
and generated XML. The tester reported no exposed content or queued
actions across three lock/unlock cycles. Shortcuts and typing resumed
immediately. All 20 login checksums matched after the final unlock.

Stock labwc PA-12 passed on 2026-12-28 with the installed helper and
adapter in a private headless session. A service stub rejected a reload
during disablement. The adapter restored the previous XML byte for byte.
The test harness restored the profile and verified managed dispatch.
Retrying the same change restored personal dispatch without modifying
the personal XML.

The unmanaged baseline, Settings and Shell restarts, compositor reload and
appearance changes passed on all four sessions. The profile retained the
Hyprland replacement approval, Sway command edit and stock labwc alternative
removal on return to Desktop. All 17 personal files matched their baselines.

On Desktop, recording, manual fallback, action dispatch, layout switching,
conflict handling, reset, disablement and three lock/unlock cycles passed.
Ctrl+Shift+2, Ctrl+Left and Ctrl+Mute reached the recorder. Global shortcuts
resumed immediately after each tested recorder exit.

Desktop PA-12 passed. Failure recovery and retry used disposable profiles,
a simulated reload failure and a headless Desktop compositor. The isolated
Settings retest on 2026-12-27 confirmed that competing names and removed
alternatives are distinguishable. Both resolution choices, cancellation,
command concealment, live updates, keyboard scrolling and scheme changes
passed with the default and Fusion styles. The live profile and runtime
configuration retained their baseline checksums.

#### Performance evidence

On 2026-12-29 the [staged helper](ecosystem-performance.md#desktop-findings)
passed standalone Desktop dispatch at 97.74 and 96.86 ms p95. Interleaved
controls still exceeded 100 ms. The [physical Desktop retest](ecosystem-performance.md#physical-desktop-retest)
on the updated installation measured Shell at 1.798% managed, 1.943%
unmanaged and 1.997% restored. Neither difference exceeded 0.5 points.
The profile and runtime configuration returned to their original checksums.
Shell RSS plateaued after discrete increases. Retained memory across
transitions remains unexplained. Separate watches found no periodic profile
access or helper opens.

The [installed Desktop retest](ecosystem-performance.md#installed-desktop-dispatch)
on 2026-12-29 recorded 60 successful UWSM launches. Batch p95 values were
112.63 and 95.84 ms. The first missed the strict 100 ms limit, so Desktop
dispatch remains open. Separate diagnostics showed most time in the UWSM
child but did not isolate the cause of the slow launches.

The [M13e managed launcher evaluation](ecosystem-performance.md#m13e-managed-launcher-evaluation)
retains `uwsm app` pending correctness work. In two Desktop batches of
30 launches each, the Release baseline reached 107.69 / 106.32 ms p95,
`uwsm-app` 68.31 / 67.65 ms and native systemd 51.49 / 54.33 ms. All
launches succeeded. Both candidates missed the 50 ms engineering target.
Native won both paired orders without a resident daemon. Prioritize it
for follow-up while keeping UWSM session management. Require literal
dollar arguments, desktop field and terminal compatibility, per-launch
activation, safe environment propagation and single completion without
fallback. The daemon also took 1.09 seconds on physical first use.
PA-15 requires separate adoption, installation and independent retesting.

Desktop PA-15 failed on 2026-12-27. With live user service activation,
dispatch of `/usr/bin/true` took 117.54 ms at p95 and 117.89 ms on repeat
(30 timed launches each, target below 100 ms). Wayland startup passed
at 222.39 ms managed versus 229.13 ms unmanaged median over 15 launches
each. Filter p95 stayed below 8 ms in both styles. The tester reported
immediate recording feedback.

Ten-minute observations showed stable memory and similar Settings CPU.
Shell used 3.50% of one core managed, 1.79% unmanaged and 3.67% after
restoration. Attribution remains open. A separate 60-second trace found
no periodic shortcut file access or helper launches in settled Settings.
PA-15 remains pending on Hyprland, Sway and stock labwc.

#### M13f opt-in application activation

The [guest comparison](ecosystem-performance.md#m13f-application-activation-experiment)
supports further development for individually selected desktop actions.
Direct dispatch remains the default. A warm native Shell path reached
38.30 and 37.16 ms standalone p95, compared with 70.67 and 67.18 ms
directly. Confirmed reuse stayed below 50 ms in both passes. No production
profile, CLI, Settings control or agent interface changes in this experiment.

The [prototype](../../tests/fixtures/m13f/) uses a fixture-only mapping.
The helper validates the current binding before sending its ID and two
bounded activation strings. A separate experimental object under
`org.holonight.Shell` independently reads the profile and resolves the
desktop file. Callers cannot select a program, environment map or window
handle. ShellApplication owns the service independently of QML.

Require a connected catalog, a completed foreign-toplevel enumeration
fence and committed window states. Prefer exact desktop ID, then exact
StartupWMClass, then an explicit fixture alias. Reject collisions.
Prefer the most recently activated window within a match level, keeping
catalog order for ties. Leave a focused window alone. Validate operations
and identity again for restore and activation. Leave placement to the
compositor. Failure must never launch a replacement.

AlreadyFocused and FocusAccepted distinguish a no-op from an accepted
command. LaunchAccepted acknowledges execution only. Pending means an
earlier request holds the desktop identity. Reserve before submission and
clear on a matching inventory update, definitive failure or the 15-second
deadline. Unavailable, Ambiguous, Failed and Timeout end the request.
Never replay an uncertain result. Reservations disappear on Shell restart.
An explicit second request before a surviving window appears can therefore
launch twice. Window reuse cannot enforce process uniqueness.

Keep adoption gated on the M13e failures and a defined per-request
environment contract. Forwarding a generic caller environment would
undermine the bounded interface. Verify cold readiness, stale desktop
cache handling and compositor-specific placement and presentation before
offering an opt-in setting. PA-15 remains open.

#### M13g native execution contract

The [M13g experiment](ecosystem-performance.md#m13g-native-launch-qualification)
keeps the production shortcut profile, dedicated terminal action, agent
interface and Settings unchanged. UWSM still prepares the environment,
starts the compositor and owns session shutdown. The experiment changes
only application submission in disposable builds.

Direct and mediated native launches share one worker implementation.
Each request snapshots the two bounded activation strings. The manager
provides the application environment and executable search path.
`XDG_ACTIVATION_TOKEN` and `DESKTOP_STARTUP_ID` are the only per-launch
overrides, each limited to 512 Qt string units. Unset omitted fields on
the transient unit so stale manager values cannot reappear. Exclude
notification, socket activation and watchdog controls. Let systemd assign
fresh invocation and execution identifiers. Never modify the Shell
environment or accept a caller environment map.

Send literal custom vectors through `ExecStartEx` with
`no-env-expand`. For desktops, select the action before decoding Exec
arguments. Expand the display name, desktop location, optional icon pair
and literal percent exactly once. Drop deprecated fields and absent file
or URL inputs. Reject unknown fields, ambiguous multi-argument placement
and invalid quoting before submission. Keep the entry working directory.

For `Terminal=true`, resolve the current terminal MIME association and
scan desktop entries on each launch. Retain configured arguments and
`X-TerminalArgExec`, defaulting to `-e`. If the association is unavailable,
consult the manager's `TERMINAL`, then `lab-sensible-terminal` when unset.
Reject malformed preferences and recursion. The compatibility script
executes a set preference itself, so invoking it after a broken preference
would repeat the error. No second submission is permitted.

Use an exec-type transient service with cgroup lifetime in
`app-graphical.slice`, collection on inactivity or failure, no restart,
and After and PartOf dependencies on the active graphical session.
Correlate JobRemoved by job path, complete once within the 15-second
startup budget and never retry an uncertain outcome or downgrade execution
flags. Acknowledgement does not imply a mapped window. The M13f readiness,
selection and pending rules still govern experimental Shell activation.

The completed experiment supports retaining this shared execution
contract for further work. Keep the current production backend until
direct launch and terminal timing meet their gates and the preliminary
Shell allocator failure has stronger fault isolation. Treat launch-or-focus
as a separate opt-in decision. The existing-window acknowledgement gate
also remains open. No live installation or physical acceptance occurred.
