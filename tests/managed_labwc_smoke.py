#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
# SPDX-FileCopyrightText: 2026 Andrii L <lebeden@gmail.com>
"""Run via Shell's run-isolated-test.py with a staged usr prefix and screenshot directory."""
import os
from pathlib import Path
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

from PIL import Image, ImageChops

repo = Path(__file__).resolve().parents[1]
prefix, output = (Path(arg).resolve() for arg in sys.argv[1:])
assert str(Path.home()).startswith('/tmp/uqc102-tests-') and os.environ['DBUS_SESSION_BUS_ADDRESS']
runtime = Path(os.environ['XDG_RUNTIME_DIR'])
client_script = repo / 'holonight-appearance-adapters/tests/labwc_smoke.py'
fixture = client_script.with_name('adapter_cli_tests.sh').read_text().split("<<'EOF'\n", 1)[1].split('\nEOF', 1)[0]
fixture = fixture.replace('HoloNight-Dark', 'Adwaita')


def wait_for(condition):
    for _ in range(120):
        if condition():
            return
        time.sleep(.05)
    raise AssertionError('timed out waiting for ' + str(condition))


def exercise(binary, label, packaged):
    root = Path.home() / label
    root.mkdir()
    session = runtime / ('holonight-session-' + label)
    session.mkdir(mode=0o700)
    effective = session / 'rc.xml'
    config = prefix / 'share/holonight/session/labwc' if packaged else root
    source = config / 'rc.xml'
    if not packaged:
        source.write_text('''<labwc_config><desktops><number>4</number></desktops>
          <keyboard><keybind key="W-a"><action name="ShowMenu" menu="root-menu"/></keybind>
          <keybind key="W-d"><action name="GoToDesktop" to="4"/></keybind>
          <keybind key="W-f"><action name="GoToDesktop" to="1"/></keybind>
          <keybind key="A-Tab"><action name="NextWindow"/></keybind></keyboard>
          <windowRules><windowRule title="Active*"><action name="MoveTo" x="200" y="200"/></windowRule></windowRules>
          </labwc_config>''')
        (root / 'menu.xml').write_text('<openbox_menu><menu id="root-menu" label="Applications">'
                                       '<item label="Files" icon="folder"/></menu></openbox_menu>')
        (root / 'environment').write_text('XCURSOR_THEME=Adwaita\nXCURSOR_SIZE=32\n')
    appearance = root / 'appearance.toml'
    appearance.write_text(fixture)
    env = dict(os.environ, PATH=f"{root}:{prefix}/bin:/usr/bin", XDG_DATA_DIRS=f'{prefix}/share:/usr/share',
               XDG_STATE_HOME=str(root / 'state'), XDG_DATA_HOME=str(root / 'data'),
               HOLONIGHT_LABWC_CONFIG_DIR=str(config), HOLONIGHT_LABWC_EFFECTIVE_CONFIG=str(effective),
               HOLONIGHT_APPEARANCE_FILE=str(appearance), LABWC_UPDATE_ACTIVATION_ENV='0',
               WLR_BACKENDS='headless', WLR_RENDERER='pixman', WLR_HEADLESS_OUTPUTS='1',
               QT_QPA_PLATFORM='wayland', GDK_BACKEND='wayland', GSETTINGS_BACKEND='keyfile',
               XDG_CURRENT_DESKTOP='HoloNight-Labwc:HoloNight:labwc')
    log = (output / (label + '.log')).open('w')

    def run(*args):
        subprocess.run(args, env=env, check=True, stdout=log, stderr=log, timeout=15)

    def start(*args):
        return subprocess.Popen(args, env=env, stdout=log, stderr=log)

    original = source.read_bytes()
    run('holonight-appearance-adapter', 'labwc-render', '--appearance', appearance)
    doc = ET.parse(effective)
    assert doc.findtext('theme/name') == 'HoloNight' and doc.findtext('theme/icon') == 'Adwaita'
    assert doc.findtext('theme/font/size') == '12'
    assert (doc.find('keyboard/default') is not None) == packaged
    assert source.read_bytes() == original
    startup_file = root / 'startup'
    startup_script = root / 'capture.sh'
    startup_script.write_text(f'printenv WAYLAND_DISPLAY XCURSOR_SIZE XCURSOR_THEME > {startup_file}\n')
    compositor = start(binary, '--config-dir', config, '--config', effective, '-V',
                       '--startup', f'sh {startup_script}')
    processes = [compositor]
    try:
        wait_for(lambda: startup_file.exists() and startup_file.stat().st_size)
        display, *cursor = startup_file.read_text().splitlines()
        assert display and (runtime / display).is_socket()
        env.update(WAYLAND_DISPLAY=display, LABWC_PID=str(compositor.pid))
        if packaged:
            return
        assert cursor == ['32', 'Adwaita']
        reloads = root / 'reloads'
        systemctl = root / 'systemctl'
        systemctl.write_text(f'''#!/bin/sh
case "$*" in
  "--user show -p ActiveState -p MainPID wayland-wm@labwc.service")
    echo ActiveState=active; echo MainPID={compositor.pid} ;;
  "--user reload wayland-wm@labwc.service")
    echo reload >> {reloads}; kill -HUP {compositor.pid} ;;
  *) exit 1 ;;
esac
''')
        systemctl.chmod(0o755)
        processes.append(start(sys.executable, client_script, '--client'))
        time.sleep(1)
        for scale in ('1', '1.25'):
            run('wlr-randr', '--output', 'HEADLESS-1', '--custom-mode', '1920x1080', '--scale', scale)
            widths = []
            for size in (12, 18):
                appearance.write_text(fixture.replace('ui_size = 12', f'ui_size = {size}'))
                run('holonight-appearance-adapter', 'apply', '--appearance', appearance, '--policy', 'replace')
                time.sleep(.5)
                shot = output / f'{label}-{scale}-{size}.png'
                run('grim', shot)
                image = Image.open(shot).convert('RGB')
                crop = image.crop(tuple(round(n * float(scale)) for n in (247, 205, 500, 230)))
                bounds = ImageChops.difference(crop, Image.new('RGB', crop.size, crop.getpixel((0, 0)))).getbbox()
                assert bounds, shot
                widths.append(bounds[2] - bounds[0])
            assert widths[1] > widths[0], widths
        assert source.read_bytes() == original

        def key_capture(key, name):
            run('wlrctl', 'keyboard', 'type', key, 'modifiers', 'SUPER')
            time.sleep(.3)
            shot = output / f'{label}-{name}.png'
            run('grim', shot)
            return Image.open(shot).convert('RGB')

        fourth = key_capture('d', 'fourth')
        first = key_capture('f', 'first')
        assert first.getpixel((300, 315)) != fourth.getpixel((300, 315))
        time.sleep(1)
        menu = key_capture('a', 'menu')
        assert ImageChops.difference(menu, first).crop((125, 125, 420, 180)).getbbox()
        run('wlrctl', 'pointer', 'move', '-300', '-300')
        run('wlrctl', 'pointer', 'click')
        shell = start('holonight-shell', '--debug', '--no-log-file')
        processes.append(shell)
        time.sleep(2)
        assert shell.poll() is None
        previous = effective.read_bytes()
        source.write_text('<broken>')
        time.sleep(.6)
        assert effective.read_bytes() == previous
        updated = original.replace(b'W-a', b'W-b')
        replacement = root / 'replacement'
        replacement.write_bytes(updated)
        replacement.replace(source)
        wait_for(lambda: b'W-b' in effective.read_bytes())
        time.sleep(.2)
        count = len(reloads.read_text().splitlines())
        source.write_bytes(updated)
        time.sleep(.6)
        assert len(reloads.read_text().splitlines()) == count
        (root / 'themerc-override').write_text('menu.overlap.x: 12\n')
        wait_for(lambda: len(reloads.read_text().splitlines()) == count + 1)
        appearance.write_text(fixture.replace('holonight-dark', 'holonight-light'))
        wait_for(lambda: ET.parse(effective).findtext('theme/font/size') == '12')
        shell.terminate()
        shell.wait(timeout=5)
        source.write_bytes(original)
        processes.append(start('holonight-shell', '--debug', '--no-log-file'))
        wait_for(lambda: b'W-a' in effective.read_bytes())
    finally:
        for process in reversed(processes):
            process.terminate()
            process.wait(timeout=5)
        log.close()


output.mkdir(parents=True, exist_ok=True)
for binary, label in [('/usr/bin/labwc', 'system'), ('/usr/lib/holonight-wm/labwc', 'desktop')]:
    for packaged in [True, False]:
        exercise(binary, label + ('-packaged' if packaged else '-personal'), packaged)
print('Both managed labwc executables passed')
