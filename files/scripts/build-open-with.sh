#!/usr/bin/env bash
# Builds xdg-desktop-portal-kde, the part of Plasma that chooses the app for a
# file, with open-with-default.patch, in the "open-with" stage:
# - A file opened by an app in Flatpak, such as a download of the browser,
#   goes to the default app without a question.
# - "Open With" has two buttons: "Open" and "Set as Default and Open".
#
# It uses the source of the version that the base image has, from KDE's mirror.
# Only the program goes to /out, and the main build copies it over the one of
# Fedora. If the patch does not apply to a new version of Plasma, the image is
# built with the program of Fedora, which works but asks: that is better than
# stopping the updates. The warning appears in the summary of GitHub Actions.
set -euo pipefail

REPO=https://github.com/KDE/xdg-desktop-portal-kde.git
PATCH="${CONFIG_DIRECTORY:-/tmp/files}/scripts/open-with-default.patch"
SRC=/tmp/xdg-desktop-portal-kde
BUILD=/tmp/build-open-with
PROGRAM=/usr/libexec/xdg-desktop-portal-kde

mkdir -p /out/usr/libexec
version=$(rpm -q --qf '%{VERSION}' xdg-desktop-portal-kde)
test -x "$PROGRAM"

git init -q "$SRC"
if ! git -C "$SRC" fetch -q --depth 1 "$REPO" "refs/tags/v$version" ||
    ! git -C "$SRC" checkout -q FETCH_HEAD ||
    ! git -C "$SRC" apply "$PATCH"; then
    echo "::warning::open-with-default.patch does not apply to xdg-desktop-portal-kde $version"
    exit 0
fi

dnf5 -y install --setopt=install_weak_deps=False \
    'cmake(KF6ColorScheme)' \
    'cmake(KF6Config)' \
    'cmake(KF6CoreAddons)' \
    'cmake(KF6Crash)' \
    'cmake(KF6GlobalAccel)' \
    'cmake(KF6GuiAddons)' \
    'cmake(KF6I18n)' \
    'cmake(KF6IconThemes)' \
    'cmake(KF6KIO)' \
    'cmake(KF6Kirigami)' \
    'cmake(KF6Notifications)' \
    'cmake(KF6Service)' \
    'cmake(KF6StatusNotifierItem)' \
    'cmake(KF6WidgetsAddons)' \
    'cmake(KF6WindowSystem)' \
    'cmake(KPipeWire)' \
    'cmake(KWayland)' \
    'cmake(PlasmaWaylandProtocols)' \
    'cmake(Qt6PrintSupport)' \
    'cmake(Qt6QuickWidgets)' \
    'cmake(Qt6WaylandClient)' \
    'pkgconfig(libpipewire-0.3)' \
    'pkgconfig(wayland-client)' \
    'pkgconfig(wayland-protocols)' \
    'pkgconfig(xkbcommon)' \
    cmake \
    extra-cmake-modules \
    gcc-c++ \
    gettext \
    qt6-qtbase-private-devel

cmake -S "$SRC" -B "$BUILD" \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX=/usr \
    -DBUILD_TESTING=OFF
cmake --build "$BUILD" -j"$(nproc)"
install -s -m755 "$BUILD/bin/xdg-desktop-portal-kde" "/out$PROGRAM"
if ldd "/out$PROGRAM" | grep 'not found'; then
    exit 1
fi
