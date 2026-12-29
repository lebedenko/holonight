# M13g launch qualification

Use the [M13f guest prerequisites and isolation rules](../m13f/README.md)
plus GNU patch. Run from the umbrella root with a fresh ignored
`build/m13g` and the installed development packages. All guest programs
belong inside the isolated VM. Never invoke them in the host session.
The M13f build and boot recipes are inputs. M13g fixes their two gitlinks
and applies source patches after the M13f transformations. No built M13f
artifacts are needed. The guest retains the M13f kernel command line key.

Build and test locally with assertions enabled.

```sh
python3 scripts/m13g-build.py --tests
dbus-run-session -- ctest --test-dir build/m13g/out --output-on-failure \
  -R '^(Activation\.|test_application_launch_private_bus$|test_shortcuts$)|LauncherService|DesktopEntryScanner|LauncherCommand|WindowCatalog|CompositorService|ApplicationLaunchService|WindowActivation'
python3 -m unittest discover -s tests -p 'test_m13*.py'
python3 scripts/m13g-build.py --phases
```

The phase build replaces the intermediate Ninja output and preserves the
primary binaries. The boot recipe selects diagnostic binaries only for
diagnostic mode. Use the following sequence with a quiet host. Stop on
any failure and retain logs under their original names. Use unique stems
for investigation and keep incomplete sessions out of the report.

```sh
set -e
bash build/m13g/vm.sh contracts contract1
bash build/m13g/vm.sh contracts contract2
bash build/m13g/vm.sh smoke regression
bash build/m13g/vm.sh stress bursts
python3 -m scripts.m13g --contracts
bash build/m13g/vm.sh full matrix
for i in 0 1 2 3 4; do
  for v in B D; do bash build/m13g/vm.sh cold$v cold$v$i; done
done
bash build/m13g/vm.sh diagnostic phases
python3 -m scripts.m13g >build/m13g/report
```

The two contract sessions compare the M13e caller override with the
manager policy. The guest checks child output and error paths before
printing DONE. The offline verifier also checks lifecycle properties,
activation pairings, unique sessions, primary executable hashes, overlap,
sample counts and ordering. The stress run requires 60 four-app bursts
in one Shell before timing. Each measurement records helper creation
through exit. The new-window fixture waits 120 ms before showing.
Appearance and compositor focus are separate from client activation.
Only diagnostic launches record the interval from launch submission to
completion. Existing-window requests skip the backend.

The report prints milliseconds and counts strictly above 20, 50 and 100
ms. M13f's independent order-statistic and seeded resampling checks run
alongside M13d calculations. Positive paired gains favor the second
variant. Require both orders to gain at least 5% with both lower bounds
above zero. Each terminal timing uses a fresh association lookup. The
guest stand-ins for preferred and fallback terminals check arguments
and exec the target directly.
