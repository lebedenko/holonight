# SPDX-License-Identifier: GPL-3.0-or-later
Name:           uwsm
Version:        %{upstream_version}
Release:        1.holonight.%{upstream_commit}
Summary:        Universal Wayland Session Manager
License:        MIT
URL:            https://github.com/Vladimir-csp/uwsm
Source0:        uwsm.tar.gz
BuildArch:      noarch
BuildRequires:  meson
BuildRequires:  ninja-build
BuildRequires:  python3-devel
BuildRequires:  python3-dbus
BuildRequires:  python3-pyxdg
BuildRequires:  scdoc
Requires:       python3-dbus
Requires:       python3-pyxdg
Requires:       systemd
Requires:       util-linux
Recommends:     newt

%description
A session manager for standalone Wayland compositors using systemd user units.

%prep
%autosetup -n uwsm

%build
meson setup build --prefix=%{_prefix} --libexecdir=%{_libexecdir} \
  --mandir=%{_mandir} -Dpython-bin=%{__python3} -Duwsm-app=enabled
meson compile -C build

%install
DESTDIR=%{buildroot} meson install -C build --no-rebuild

%files
%license %{_licensedir}/uwsm
%doc %{_docdir}/uwsm
%{_bindir}/uwsm
%{_bindir}/uwsm-app
%{_bindir}/uwsm-terminal*
%{_datadir}/uwsm/
%{_libexecdir}/uwsm/
%{_prefix}/lib/systemd/user/*
%{_mandir}/man1/uwsm*
%{_mandir}/man3/uwsm-plugins*
