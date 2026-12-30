# Audio settings and popup

Build [System Services](../../holonight-system-services/docs/sdd/audio-routing.md) against host dependencies.
Run the Audio tests and install-tree consumer, then install into a private development prefix.
Build [Settings](../../holonight-settings/docs/sdd/audio-routing.md) and
[Shell](../../holonight-shell/docs/sdd/audio-routing.md) against the installed package. Settings additionally
requires libpulse, libasound and libpipewire-0.3. The source installer maps these dependencies for Arch and Fedora.

The provider owns endpoints, cards, application identity and confirmed routes. Settings owns tests, inspection,
report preview and user-confirmed recovery. Shell sends audio-applications for recording routes and audio
for the gear. Keep clients independent and verify both against the same server.

Check the five endpoint titles and details, unavailable and unknown jacks, defaults, card removal and reattachment,
multiple active recordings, application grouping, activation during transitions and report redaction.
Exercise Teams and browser playback with a live call and confirm that moving a stream changes its actual route.
Update the three pins together after acceptance and provider publication.
