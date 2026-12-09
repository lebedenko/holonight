# SPDX-License-Identifier: GPL-3.0-or-later
# Use the same Release build without LTO as the Arch recipe.
%global _lto_cflags %{nil}
Name:           holonight-qmarkdown
Version:        %{upstream_version}
Release:        1.%{upstream_commit}
Summary:        QMarkdown renderer and development files for HoloNight
License:        MIT AND BSD-2-Clause AND BSD-3-Clause AND OFL-1.1
URL:            https://github.com/lebedenko/qmarkdown
Source0:        qmarkdown.tar.gz
BuildRequires:  gcc-c++
BuildRequires:  cmake
BuildRequires:  ninja-build
BuildRequires:  qt6-qtbase-devel
BuildRequires:  qt6-qtdeclarative-devel
BuildRequires:  kf6-syntax-highlighting-devel
Provides:       qmarkdown = %{version}-%{release}

%description
The pinned QMarkdown shared library, QML module and CMake exports for HoloNight.

%prep
%autosetup -n qmarkdown

%build
cmake -S . -B build -G Ninja \
  -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=%{_prefix} \
  -DCMAKE_INSTALL_LIBDIR=%{_lib} -DQt6_DIR=%{qt_cmake} \
  -DQMARKDOWN_QML_INSTALL_DIR=%{qt_qml} \
  -DBUILD_SHARED_LIBS=ON -DBUILD_TESTING=OFF \
  -DQMARKDOWN_WITH_KSYNTAXHIGHLIGHTING=ON
cmake --build build --parallel

%install
DESTDIR=%{buildroot} cmake --install build

%files
%license %{_licensedir}/QMarkdown
%{_libdir}/libQMarkdown.so*
%{_libdir}/cmake/QMarkdown/
%{qt_qml}/QMarkdown/
