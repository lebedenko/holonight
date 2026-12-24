#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
[[ "$HOME" == /tmp/uqc102-tests-* ]]
probe=$1
export LABWC_UPDATE_ACTIVATION_ENV=0 WLR_BACKENDS=headless WLR_RENDERER=pixman WLR_HEADLESS_OUTPUTS=2
export QT_QPA_PLATFORM=wayland XDG_CURRENT_DESKTOP=labwc
unset WAYLAND_DISPLAY LABWC_PID
mkdir "$HOME/config"
cat > "$HOME/config/rc.xml" <<'XML'
<labwc_config>
  <keyboard><keybind key="F12"><action name="VirtualOutputRemove" output_name="HEADLESS-1"/></keybind></keyboard>
</labwc_config>
XML
echo 'echo "$WAYLAND_DISPLAY" > "$HOME/socket"' > "$HOME/startup"
start() {
  labwc -C "$HOME/config" -s "sh $HOME/startup" >"$HOME/wm.log" 2>&1 &
  pid=$!
  for _ in {1..100}; do
    if [[ -s "$HOME/socket" ]]; then
      export WAYLAND_DISPLAY="$(cat "$HOME/socket")"
      return
    fi
    sleep .05
  done
  cat "$HOME/wm.log"
  exit 1
}
stop() {
  kill "$pid" 2>/dev/null || true
  wait "$pid" || true
  : > "$HOME/socket"
}
positions() {
  wlr-randr | awk '/^HEADLESS-/ { name=$1 } /Position:/ { print name, $2 }' | sort
}
trap stop EXIT
start
if [[ -n ${3:-} ]]; then
  HOLONIGHT_DISPLAY_RENDER=1 HOLONIGHT_DISPLAY_ACCEPTANCE="$2" "$3"
fi
if [[ "$2" == 0 ]]; then
  "$probe" stock
else
  "$probe" disconnect
  "$probe" test
  if command -v wtype >/dev/null; then "$probe" hotplug; fi
  stop
  # A regular file in place of the state directory forces an atomic save failure.
  touch "$HOME/blocked-state"
  XDG_STATE_HOME="$HOME/blocked-state" start
  "$probe" save-failure
  stop
  start
  "$probe" save
  stop
  start
  "$probe" restored
  positions > "$HOME/confirmed"
  wlr-randr --output HEADLESS-2 --off
  wlr-randr --output HEADLESS-2 --on
  positions > "$HOME/reconnected"
  cmp "$HOME/confirmed" "$HOME/reconnected"
  if command -v swaylock >/dev/null; then
    "$probe" locking &
    preview=$!
    for _ in {1..100}; do
      [[ -s "$HOME/preview" ]] && break
      sleep .05
    done
    [[ -s "$HOME/preview" ]]
    swaylock --ready-fd 3 3>"$HOME/locked" &
    locker=$!
    for _ in {1..100}; do
      [[ -s "$HOME/locked" ]] && break
      sleep .05
    done
    [[ -s "$HOME/locked" ]]
    wait "$preview"
    "$probe" locked
    stop
    wait "$locker" || true
  else
    stop
  fi
  cat > "$HOME/config/rc.xml" <<'XML'
<labwc_config>
  <privilegedInterfaces><allow>ext_workspace_manager_v1</allow></privilegedInterfaces>
</labwc_config>
XML
  start
  "$probe" stock
fi
