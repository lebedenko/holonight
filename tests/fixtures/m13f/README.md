# M13f disposable activation experiment

Run from the umbrella root on Arch with matching booted linux kernel,
modules, installed HoloNight development packages, Qt, systemd, UWSM,
labwc, XWayland, wlrctl, wlr-randr, QEMU/KVM, gcc with static libc,
cpio, zstd, CMake and Ninja. Use a fresh ignored build/m13f directory.
The scripts read both gitlinks from HEAD and export the pinned sources.
The default build saves the original Shell and labwc plugin before editing
the copies. Leave all production sources, profiles and installations alone.

Only run the guest programs through the VM wrapper. They create and stop
a graphical session, restart its Shell, exercise failure paths and power
down the guest. The initramfs has no host runtime or home mount, no network
device and a read-only /usr. The wrapper uses the installed kernel and
matching modules. A host with different packaging needs its own boot
adapter. Each run keeps an initramfs, tree, console log and JSONL file.
Use a unique output stem to preserve earlier trials.

```sh
python3 scripts/m13f-build.py --tests
dbus-run-session -- ctest --test-dir build/m13f/out --output-on-failure \
  -R '^(Activation\.|test_application_launch_private_bus$|test_shortcuts$)|LauncherService|DesktopEntryScanner|LauncherCommand|WindowCatalog|CompositorService|ApplicationLaunchService|WindowActivation'
python3 -m unittest discover -s tests -p 'test_m13*.py'
bash scripts/m13f-vm.sh smoke
bash scripts/m13f-vm.sh full
for i in 0 1 2 3 4; do
  for v in C D; do bash scripts/m13f-vm.sh cold$v cold$v$i; done
done
bash scripts/m13f-vm.sh contracts compatibility
bash scripts/m13f-vm.sh baseline control2 &
control=$!
bash scripts/m13f-vm.sh idle activation2
wait "$control"
python3 scripts/m13f-build.py --phases
bash scripts/m13f-vm.sh diagnostic phases
python3 -m scripts.m13f
```

A and B use ordinary app.a0. The same helper linked under the name native
selects the M13e systemd variant for B. The temporary app.c0 and app.d0
bindings resolve the same desktop file through the Shell. Numeric suffixes
select fixture entries. Only the compiled table authorizes mediation.
The service reads the current profile, uses the launcher's scanner-backed
model, and consults the compositor catalog. The provider places the
enumeration fence in a disposable snapshot diagnostic so ordinary window
history survives incomplete updates. The guest observer records catalog
events on change and switches workspaces for setup. Idle runs omit it.
The separate phase build logs monotonic markers. The test copy changes
the native slice expectation to app-graphical.slice and adds a manager
test for the experimental endpoint. No production expectation changes.

Inspect the console on any missing DONE. Preserve the entire failed run.
The report requires complete successful timing groups and checks overlap,
response counts, new processes, focus events, executable consistency
across cold boots and matched order. Timing columns after the group and
sample count give median, p95, maximum and counts over 20, 50 and 100 ms.
Idle columns give sample index, CPU seconds, final RSS MiB, scheduler
wakeups, bus monitor lines and guest process count. Contract gaps are
expected observations. The lifecycle fixture uses the M13e desktop verifier
and keeps literal command and daemon evidence in M13e. Do not enable
Python optimization because verification uses assertions.
