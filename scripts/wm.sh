#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
source_dir="$root/holonight-wm"
build="$root/build/wm"
case ${1:-build} in
  status)
    git -C "$source_dir" status -sb
    exec git -C "$source_dir" log --oneline --left-right HEAD...upstream/master ;;
  diff) exec git -C "$source_dir" diff 0.20.3 ;;
  fresh) mkdir -p "$root/build"; build=$(mktemp -d "$root/build/wm-fresh-XXXXXX") ;;
  build) build=${2:-$build} ;;
  nested|smoke) ;;
  *) echo "usage: $0 {build|fresh|nested|smoke|status|diff}" >&2; exit 2 ;;
esac
setup=()
if [[ -f "$build/meson-private/coredata.dat" ]]; then setup+=(--reconfigure); fi
meson setup "${setup[@]}" "$build" "$source_dir" --prefix=/usr --buildtype=release \
  --wrap-mode=nodownload --auto-features=enabled -Db_pie=true -Dman-pages=disabled
meson compile -C "$build" labwc
case ${1:-build} in
  smoke)
    meson test -C "$build" keyboard-config output-arrangement --print-errorlogs
    cmp "$source_dir/protocols/holonight-keyboard-layout-v1.xml" "$root/holonight-system-services/protocols/holonight-keyboard-layout-v1.xml"
    cmp "$source_dir/protocols/holonight-output-layout-v1.xml" "$root/holonight-system-services/protocols/holonight-output-layout-v1.xml"
    grep -q 'name="holonight_output_layout_v1" version="4"' "$source_dir/protocols/holonight-output-layout-v1.xml"
    protocol=protocols/holonight-workspace-membership-v1.xml
    cmp "$source_dir/$protocol" "$root/holonight-system-services/$protocol"
    for capture in holonight-window-capture-v1 holonight-workspace-membership-v1 wlr-foreign-toplevel-management-unstable-v1; do
      cmp "$source_dir/protocols/$capture.xml" "$root/holonight-screenshot/protocols/$capture.xml"
    done
    grep -q 'name="holonight_workspace_observation_v1" version="5"' "$source_dir/$protocol"
    grep -q 'name="holonight_workspace_layout_v1" version="5"' "$source_dir/$protocol"
    cd "$root/holonight-shell"
    for dir in /usr/bin "$build"; do
      test -x "$dir/labwc"
      expected=0
      if [[ "$dir" == "$build" ]]; then expected=1; fi
      python3 scripts/run-isolated-test.py --hide-host env PATH="$dir:/usr/bin" \
        bash "$root/scripts/keyboard-layout-smoke.sh" "$root/holonight-system-services/build/dev/tests/keyboard_layout_smoke" "$expected" "${HOLONIGHT_DISPLAY_SETTINGS_PROBE:-}"
      python3 scripts/run-isolated-test.py --hide-host env PATH="$dir:/usr/bin${WTYPE_DIR:+:$WTYPE_DIR}" \
        bash "$root/scripts/output-layout-smoke.sh" "$root/holonight-system-services/build/dev/tests/output_layout_smoke" "$expected" "${HOLONIGHT_DISPLAY_SETTINGS_PROBE:-}" "$root/holonight-shell/build/dev/holonight-shell"
      python3 scripts/run-isolated-test.py --hide-host env PATH="$dir:/usr/bin${WTYPE_DIR:+:$WTYPE_DIR}" \
        HOLONIGHT_EXPECT_MOVES="$expected" HOLONIGHT_EXPECT_CAPTURE="$expected" HOLONIGHT_EXPECT_MEMBERSHIP="$expected" \
        HOLONIGHT_LABWC_PROTOCOL_PROBE="$root/holonight-system-services/build/dev/tests/labwc_protocol_smoke" \
        bash scripts/labwc-runtime-smoke.sh build/dev/holonight-shell build/dev/tests/labwc_workspace_smoke "$((1 + expected))" keep-outputs
    done ;;
  nested)
    : "${WAYLAND_DISPLAY:?A parent Wayland session is required}"
    parent=$WAYLAND_DISPLAY
    [[ "$parent" == /* ]] || parent="$XDG_RUNTIME_DIR/$parent"
    exec python3 "$root/holonight-shell/scripts/run-isolated-test.py" env \
      WAYLAND_DISPLAY="$parent" WLR_BACKENDS=wayland LABWC_UPDATE_ACTIVATION_ENV=0 \
      XDG_CURRENT_DESKTOP=HoloNight-Labwc:HoloNight:labwc XDG_DATA_DIRS=/usr/share \
      QT_QPA_PLATFORM=wayland "$build/labwc" -C "$root/holonight-shell/data/session/labwc" \
      -s holonight-shell ;;
esac
