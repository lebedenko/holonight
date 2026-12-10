# Automatic Qt Quick Controls styling through the HoloNight platform theme

HoloNight sessions leave `QT_QUICK_CONTROLS_STYLE` unset by default. Compatible
apps that leave the style open get HoloNight controls when their Qt runtime
loads the platform theme and resolves the matching installed QML modules.
Explicit choices and first-party embedded defaults continue to work.

- [Qt provider design](../../../holonight-qt/docs/sdd/automatic-quick-controls-platform-theme.md)
- [Shell session design](../../../holonight-shell/docs/sdd/automatic-quick-controls-session.md)

Build with host Qt and stage the provider first. Configure the shell against
that development prefix, then stage the shell in the same prefix. Run the
provider's installed consumer test and the shell's session and staged
installation tests before running applications in the staged session.

## Local acceptance

- Host Qt 6.12.1 installed consumer acceptance passed. Button and TextField
  resolved to HoloNight automatically and to Fusion for explicit environment,
  configuration, command-line and application selections. Missing, incomplete
  and shadowed modules and an unavailable theme kept the Qt default.
- The shell built against the staged provider. Installation, direct and managed
  session scripts, peer environment and session state checks passed, as did all
  23 session integration diagnostics tests. The UWSM preloader exercised stale
  `Holonight` and preserved login and user-file overrides.
- The staged controls gallery, the host Qt QML runner with a plain Controls
  window, and Haruna all opened in nested Sway. All three mapped the staged
  `qholonight` and HoloNight style plugins. Haruna's Button and TextField imports
  resolved to HoloNight in the runtime trace.
- The staged direct launcher left the selector unset in fresh and upgraded
  compositor processes and preserved an explicit Fusion override. On a
  private standalone D-Bus, activated probes received an empty selector in
  the default cases and Fusion in the override case. The systemd command
  fixtures verified selector removal and import. Broker-specific checks
  verified that the session avoids writing an empty selector through the
  broker.
- Zoom Workplace started cold from the packaged desktop entry with the
  local override bypassed. The test observed the window and tray
  registration, exercised tray activation and the context menu, and
  confirmed `zoommtg:` forwarding opened a second window in the original
  Zoom process. Zoom loaded its bundled Basic style. Its Qt loader rejected
  the incompatible platform-theme plugin before QML startup, and there was
  no incompatible HoloNight QML import error.
- The active host session and its installed defaults still export the old
  `Holonight` selector. The local Zoom override remains in place until the
  updated provider and session are installed and the user has logged into
  the updated session.
