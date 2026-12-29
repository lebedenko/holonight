#!/usr/bin/env bash
# SPDX-License-Identifier: GPL-3.0-or-later
set -euo pipefail
mode=${1:?guest mode}
name=${2:-$mode}
[[ $name =~ ^[A-Za-z0-9_-]+$ && $mode =~ ^[A-Za-z0-9_-]+$ ]]
d=build/m13f
f=tests/fixtures/m13f
vm=$(mktemp -d "$d/root.XXXXXX")
mkdir -p "$vm"/{dev,proc,sys,run,tmp,root,home/test,var/log,usr,etc/fonts,etc/systemd/system,opt/holonight/backends}
for link in bin sbin lib lib64; do ln -s usr/${link/64/} "$vm/$link"; done
ln -s /usr/lib/os-release "$vm/etc/os-release"
printf '%s\n' root:x:0:0:root:/root:/bin/bash test:x:1000:1000:test:/home/test:/bin/bash dbus:x:81:81:dbus:/:/bin/false >"$vm/etc/passwd"
printf '%s\n' root:x:0: test:x:1000: dbus:x:81: tty:x:5: >"$vm/etc/group"
echo '<fontconfig><dir>/usr/share/fonts/TTF</dir><cachedir>/tmp/fonts</cachedir></fontconfig>' >"$vm/etc/fonts/fonts.conf"
cp "$f"/{boot.sh,start,run-test} "$vm"
cp "$f"/experiment.service "$vm/etc/systemd/system"
gcc -static "$f/init.c" -o "$vm/init"
for mod in netfs 9pnet 9pnet_virtio 9p; do zstd -dc "$(modinfo -n "$mod")" >"$vm/$mod"; done
printf '%s\n' '#!/bin/sh' 'exec /usr/bin/Xwayland -glamor off -extension GLX "$@"' >"$vm/opt/xwayland"
chmod +x "$vm/opt/xwayland"
cp tests/fixtures/m13e/{probe,term,verify.py} "$f/guest.py" "$f/contracts.py" "$vm/opt"
cp "$d/out/holonight/backends/"*labwc* "$vm/opt/holonight/backends"
extra=""
if [[ $mode == baseline || $mode == idle ]]; then extra="schedstats=enable"; fi
if [[ $mode == baseline ]]; then
  cp "$d/baseline" "$vm/opt/holonight-shell"
  cp "$d/primary/manifest.json" "$vm/opt"
  cp "$d/baseline.so" "$vm/opt/holonight/backends/libholonight_backend_labwc.so"
else
  folder=$d/primary
  if [[ $mode == diagnostic ]]; then folder=$d/diagnostic; fi
  cp "$folder"/{holonight-shell,holonight-shortcut,native,fixture} "$vm/opt"
  cp "$folder/manifest.json" "$vm/opt"
fi
(cd "$vm" && find . | cpio -o -H newc) >"$vm.cpio"
timeout 600 qemu-system-x86_64 -enable-kvm -cpu host -m 2048 -smp 4 -nodefaults -no-reboot -display none -serial stdio -kernel /boot/vmlinuz-linux -initrd "$vm.cpio" -append "m13f=$mode $extra console=ttyS0 quiet systemd.firstboot=no systemd.mask=systemd-firstboot.service panic=-1 systemd.show_status=false" -virtfs local,path=/usr,mount_tag=usr,security_model=none,readonly=on >"$d/$name.log" 2>&1
sed -n 's/^DATA //p' "$d/$name.log" >"$d/$name.jsonl"
grep '^DONE' "$d/$name.log"
