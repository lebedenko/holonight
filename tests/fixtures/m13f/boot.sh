# SPDX-License-Identifier: GPL-3.0-or-later
[[ $$ == 1 ]] || exit 1
export PATH=/usr/bin
mount -t proc proc /proc
mount -t sysfs sysfs /sys
mount -t tmpfs tmpfs /run
chmod 1777 /tmp
chown 1000:1000 /home/test
mkdir -p /etc/dbus-1 /etc/systemd/user
cp /usr/share/dbus-1/{session,system}.conf /etc/dbus-1/
exec /usr/lib/systemd/systemd --unit=experiment.service
