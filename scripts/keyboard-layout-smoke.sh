#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
[[ "$HOME" == /tmp/uqc102-tests-* && "$XDG_CONFIG_HOME" == "$HOME/"* ]]
probe=$1
expected=$2
settings=${3:-}
export LABWC_UPDATE_ACTIVATION_ENV=0 WLR_BACKENDS=headless WLR_RENDERER=pixman WLR_HEADLESS_OUTPUTS=1
export QT_QPA_PLATFORM=wayland XDG_CURRENT_DESKTOP=labwc XKB_DEFAULT_LAYOUT=us,de
unset WAYLAND_DISPLAY LABWC_PID
mkdir "$HOME/config"
echo '<labwc_config><keyboard><layoutScope>window</layoutScope></keyboard></labwc_config>' >"$HOME/config/rc.xml"
echo 'echo "$WAYLAND_DISPLAY" > "$HOME/socket"' >"$HOME/startup"
stop() {
  if [[ -n ${pid:-} ]]; then
    kill "$pid" 2>/dev/null || true
    wait "$pid" || true
    pid=
  fi
}
trap stop EXIT
run() {
  : >"$HOME/socket"
  labwc -C "$HOME/config" -s "sh $HOME/startup" >"$HOME/wm.log" 2>&1 &
  pid=$!
  for _ in {1..100}; do
    [[ -s "$HOME/socket" ]] && break
    sleep .05
  done
  [[ -s "$HOME/socket" ]] || { cat "$HOME/wm.log"; exit 1; }
  export WAYLAND_DISPLAY="$(cat "$HOME/socket")"
  [[ -S "$XDG_RUNTIME_DIR/$WAYLAND_DISPLAY" ]]
  if [[ $1 == settings ]]; then
    HOLONIGHT_KEYBOARD_ACCEPTANCE="$expected" "$settings"
  else
    "$probe" "$1"
  fi
  stop
  unset WAYLAND_DISPLAY
}
if [[ $expected == 1 ]]; then
  run apply
  run restart
  mkdir "$HOME/failed"
  touch "$HOME/failed/holonight"
  XDG_CONFIG_HOME="$HOME/failed" run readonly
else
  run stock
fi
if [[ -n "$settings" ]]; then
  mkdir "$HOME/editor"
  XDG_CONFIG_HOME="$HOME/editor" run settings
fi
