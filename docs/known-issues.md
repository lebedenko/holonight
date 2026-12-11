# Known installation issues

## Arch greeter tries to write under `/.local`

With Arch's `greetd` package and HoloNight Greeter, `getent passwd greeter`
may show `/` as the account home. WirePlumber or GNOME Keyring can log
permission errors under `/.local`. Configure a private `/var/lib/greeter`
from a separate text console before activating the greeter, or follow the
same recovery procedure on an existing installation.
[Greeter home setup and rollback](../holonight-greeter/docs/CAGE.md#private-home-for-the-arch-greeter-account)

## Personal portal preferences still select an old backend

After upgrading from a setup that used `holonight-filechooser`, a personal
portal preference can still select that backend and override the packaged
routing. Review personal and administrator overrides and migrate the old
backend name to `holonight` where appropriate.
[Portal preference migration](initiatives/unified-portal-backend/README.md#personal-routing-migration)

## Switching to greetd requires explicit activation

An existing display manager may still own the graphical login, and local
greetd or PAM configuration may differ from the packaged examples. When
switching, use a separate recovery console, preserve the existing
configuration, and resolve the active display manager before enabling
greetd. Review local PAM settings before changing authentication behavior.
[Greeter deployment and recovery](../holonight-greeter/docs/CAGE.md) ·
[Fedora greetd activation](fedora-source-install.md)
