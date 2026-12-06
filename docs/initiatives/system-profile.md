# System profile

[Settings](../../holonight-settings/docs/sdd/system-profile/DESIGN.md) owns the
editor and [Shell](../../holonight-shell/docs/sdd/system-profile/DESIGN.md) owns the
sidebar refresh. Both use the current account on the AccountsService system bus.
AccountsService stores the profile and broadcasts user changes. The components
can be built and installed in either order.

Run the component private-bus tests and QML lint. In a Wayland session with a
disposable account, verify that Settings saves both fields and that the open
sidebar updates after two avatar replacements and an external profile edit.
With AccountsService absent, verify that Settings hides Profile and the sidebar
shows the result of `id -un`.
