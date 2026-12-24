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
  <keyboard>
    <keybind key="F11"><action name="VirtualOutputAdd" output_name="HEADLESS-1"/></keybind>
    <keybind key="F12"><action name="VirtualOutputRemove" output_name="HEADLESS-1"/></keybind>
  </keyboard>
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
  if [[ -n $shell_pid ]]; then
    kill "$shell_pid" 2>/dev/null || true
    wait "$shell_pid" || true
    shell_pid=
  fi
  kill "$pid" 2>/dev/null || true
  wait "$pid" || true
  : > "$HOME/socket"
}
positions() {
  wlr-randr | awk '/^HEADLESS-/ { name=$1 } /Position:/ { print name, $2 }' | sort
}
shell_pid=
shell_binary=${4:-}
check_shell() {
  local output=$1 surface
  [[ -n $shell_pid ]] || return 0
  sleep .5
  for surface in launcher window-overview workspace-overview; do
    "$shell_binary" "--toggle-$surface"
    sleep 1.5
    if command -v grim >/dev/null; then
      grim -o "$output" "$HOME/$output-$surface.png"
    fi
    "$shell_binary" "--toggle-$surface"
    sleep .3
  done
  kill -0 "$shell_pid"
  if grep -Ei 'ReferenceError|TypeError|failed to load|assertion.*failed' "$HOME/shell.log"; then
    exit 1
  fi
}
trap stop EXIT
start
if [[ -n ${3:-} ]]; then
  HOLONIGHT_DISPLAY_RENDER=1 HOLONIGHT_DISPLAY_ACCEPTANCE="$2" "$3"
fi
if [[ "$2" == 0 ]]; then
  "$probe" stock
else
  # Use independent state for enablement and the M9 mode regression.
  stop
  if command -v wtype >/dev/null; then
    XDG_STATE_HOME="$HOME/wake" start
    "$probe" interrupt
    # Recreate with the virtual backend's default timing so a wake
    # reconnect offers the same mode as the disabled monitor.
    wtype -s 300 -k F11
    wlr-randr --output HEADLESS-1 --off
    "$probe" wake
    "$probe" wake-keep
    wlr-randr --output HEADLESS-1 --off
    "$probe" wake-unplug
    stop
  fi
  XDG_STATE_HOME="$HOME/enablement" start
  if [[ -n $shell_binary ]]; then
    "$shell_binary" --debug --no-log-file >"$HOME/shell.log" 2>&1 &
    shell_pid=$!
    sleep 3
  fi
  "$probe" external
  check_shell HEADLESS-1
  if command -v wlopm >/dev/null; then
    wlopm --off HEADLESS-1
    wlopm --on HEADLESS-1
    "$probe" reconnect
  fi
  if command -v wtype >/dev/null; then
    "$probe" unplug
    check_shell HEADLESS-2
  fi
  stop
  LABWC_FALLBACK_OUTPUT=FALLBACK XDG_STATE_HOME="$HOME/enablement" start
  "$probe" reconnect
  if command -v wtype >/dev/null; then
    "$probe" unplug save-single
    # Keep 125% for the panel alone, but capture 100% in the paired profile.
    wlr-randr --output HEADLESS-2 --scale 1
    # VirtualOutputAdd creates a 1920x1080 custom mode. Save that exact
    # timing before testing a same-connector reconnect.
    wtype -s 300 -k F11
    "$probe" external
    "$probe" unplug check-single
    wtype -s 300 -k F11
    "$probe" reconnect
  fi
  stop
  start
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
