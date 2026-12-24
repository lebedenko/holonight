# HoloNight Desktop keyboard layouts

[WM](../../holonight-wm/docs/keyboard-layout.md) manages XKB and
session memory. Its private version 2 protocol is duplicated byte for byte
in [System Services](../../holonight-system-services/docs/sdd/keyboard-layout.md).
Build and install that Compositor component before building Shell and
[Settings](../../holonight-settings/docs/sdd/keyboard-layout.md).
The Shell labwc provider observes standard keyboard events. On HoloNight
Desktop it keeps the current label between a replacement keymap and its
group event, so the OSD can compare the two selections. The top bar lists
all groups on HoloNight Desktop. Selection requires version 2 and leaves the
configuration generation unchanged. Version 1 clients can still edit settings.

Use the source installer with holonight-system-services, holonight-shell,
holonight-wm and holonight-settings in a disposable root. Build the provider
and Settings tests locally. Set HOLONIGHT_DISPLAY_SETTINGS_PROBE to the
absolute path of settings_controls_acceptance for scripts/wm.sh smoke.
The keyboard smoke runs in isolated stock and HoloNight sessions.

For physical acceptance, configure two variants and two other layouts.
Choose a non-first default, log in again and cycle all four shortcuts.
Check the indicator and OSD during manual switching and workspace changes.
Open two windows of one application, another application and an XWayland
client. Check global sharing, application reopening and window reset.
Attach and remove a second keyboard, lock and unlock, then reorder and
remove the active layout. Confirm that a new login forgets selections
while keeping the configuration.
