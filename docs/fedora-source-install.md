# Install HoloNight on Fedora

From a Fedora 45 x86_64 console or terminal, clone the umbrella with its component
pins and run the installer.

```sh
git clone --recurse-submodules https://github.com/lebedenko/holonight.git
cd holonight
./scripts/install.sh
```

The installer checks the submodule revisions, lists missing prerequisites, and
asks before invoking DNF. It builds QMarkdown from the same source commit as the
Arch package and installs the resulting RPM. If the enabled Fedora repositories
lack UWSM, the installer builds and installs an RPM from a pinned UWSM commit.
The installer asks again before deploying HoloNight. Use `./scripts/install.sh
--check` to check pins and prerequisites without installing packages, refreshing
DNF metadata or building components. `task install` runs the same installer.

The default selection includes the Shell, desktop apps, the portal and the
greeter. HoloNight Packages requires Arch's libalpm. Hyprlock is opt-in via
`./scripts/install.sh holonight-hyprlock` and requires an installed Hyprlock executable or a package from an enabled repository.

From a clean console login, run one of the following for an installed
compositor. The installer offers Sway and its portal backend if it finds no
supported compositor.

```sh
/usr/bin/holonight-session sway
/usr/bin/holonight-session labwc
/usr/bin/holonight-session hyprland
```

## Upgrade or uninstall

```sh
git pull --recurse-submodules
./scripts/install.sh
```

Use `./scripts/install.sh --resume` to retry an interrupted deployment using the
saved build. It checks the saved files, the build host's RPM and Qt identity,
and the deployment target's RPM ownership. Uninstall with
`./scripts/uninstall.sh`. The installer preserves user settings and leaves the
Fedora prerequisites and local RPMs installed. The same ownership manifest
records paths from upgrades, including older managed files retired by a new
layout.

## Activate the greeter

Fedora creates the `greetd` system account and supplies the greetd SELinux policy.
HoloNight installs its greeter system-wide and defaults to Cage on Fedora.
HoloNight's session selector can then start the installed compositor you choose.

1. Keep a separate authenticated console available. Save
   `/etc/greetd/config.toml` and record the active login service and its enablement
   state. Choose a VT free of a getty, kmscon and any display manager. Fedora can
   start kmscon automatically on the lower-numbered VTs. VT 9 is a candidate
   for an isolated smoke test if it is free.
2. Apply the `default_session` values from
   `/usr/share/doc/holonight-greeter/greetd-config.toml` to
   `/etc/greetd/config.toml`. Use the chosen VT in its `terminal` section.
   Retain `user = "greetd"`. Inspect `/etc/holonight/greeter.toml` for the Cage
   backend and session default.
3. From the recovery console, start `sudo systemctl start greetd.service` and
   test an actual login. Check `sudo journalctl -b -u greetd.service` if the
   greeter fails. After a successful test, switch the boot login service by
   disabling the previous display manager and enabling greetd.
4. To roll back, stop greetd from the recovery console and restore the saved
   configuration. If you enabled greetd for boot, disable it and restore the
   previous login service's recorded enablement state. Start that service
   again. Roll back before uninstalling the HoloNight greeter.

## Migrate an SSD or manual installation

After preparing a system installation, the installer reports matching
user-local files such as `~/.local/bin/holonight-session`, desktop entries in
`~/.local/share/wayland-sessions`, or Shell and Polkit units and drop-ins under
`~/.config/systemd/user`. To see what the active user manager and login shell
resolve, use these commands.

```sh
type -a holonight-session
systemctl --user cat holonight-shell.service
systemctl --user list-unit-files 'holonight-polkit-agent@*.service'
```

Move the specific obsolete launchers, units, or drop-ins reported by the
installer to a backup directory outside the lookup paths. For a Polkit
instance, inspect its effective unit with `systemctl --user cat UNIT` before
moving any override. Keep `~/.config/holonight` and compositor configuration.
If you previously added manual Qt path exports for the SSD installation,
remove those exports from your login startup files. Run `systemctl --user
daemon-reload`, then log out and start a fresh console session using
`/usr/bin/holonight-session`.

## Layout and acceptance

HoloNight requires Qt 6.11 or newer. The Fedora build passes Qt's native CMake directory, QML directories and
plugin paths through preparation. The installer locates the staged
`Holonight.Core` module and checks its declared plugin before building
consumers. Shared libraries use Fedora's RPM library directory. Units and
tmpfiles land in `/usr/lib/systemd` and `/usr/lib/tmpfiles.d`, respectively.
The umbrella normalizes those integration files before recording the staged
inventory so resume and uninstall see the actual deployment paths. For
`--root` installations, use a Fedora target with an initialized RPM database.
Build prerequisites are installed on the build host.

For desktop acceptance, use a clean Fedora VM with SELinux enforcing.
Install a pinned checkout, boot into a clean console session and check Sway
and labwc. Verify the Shell and Polkit units resolve to the system files and
that the bar, background and a Polkit prompt render. Exercise greetd from an
isolated VT and restore the previous login setup. Upgrade to a second umbrella
revision, repeat the system launcher and unit checks, then uninstall and
confirm that user settings and the prerequisites remain. Use a disposable
copy of the Fedora SSD setup for Hyprland and the user-local override checks.
