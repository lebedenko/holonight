# Open Packages on Updates from the status counter

[HoloNight Packages](../../holonight-pkg-manager/README.md) provides `holonight-packages --updates`.
The flag selects Updates when the new window opens. A launch without the flag opens Installed.

[HoloNight Shell](../../holonight-shell/docs/sdd/package-updates-widget.md) passes the flag
when the package-update counter is clicked. For separate rollouts, install the updated
Packages build before the updated shell.

Verify both routes with the updated binaries in an isolated session. The status counter
should open Updates, and the application menu should open Installed.
