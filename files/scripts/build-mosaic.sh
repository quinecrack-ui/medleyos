#!/usr/bin/env bash
# Builds three parts of the Mosaic desktop from KDE's source, in the "mosaic"
# stage:
# - dock: Plasma's task manager with dock-marks.patch, which adds a small tile
#   to the apps of Windows (blue) and Android (amber). It replaces the one of
#   Fedora, so the source is that of the installed version.
# - buttons: Breeze's window decoration with window-buttons.patch, which draws
#   the buttons as tiles. It is installed as another decoration, "MedleyOS"
#   (org.medleyos.decoration), and Breeze stays as it is.
# - settings: copies of the QML files that draw the pages of KDE in System
#   Settings, with settings-cards.patch, which gives them the cards and the
#   margins of the pages of MedleyOS (org.medleyos.cards). Only System Settings
#   uses them: see files/system/usr/libexec/medleyos-systemsettings.
#
# If a patch does not apply to a new version of Plasma, or it does not compile,
# the image is built without that part: the dock of Fedora has no marks, and
# KWin uses Breeze when it does not find the decoration, and the pages of KDE
# keep their look. That is better than stopping the updates. The warning appears in the summary of GitHub Actions.
set -euo pipefail

FILES="${CONFIG_DIRECTORY:-/tmp/files}/scripts/mosaic"
PLUGINS=$(rpm --eval '%{_libdir}')/qt6/plugins

fetch() { # repository package folder patch
    local version
    version=$(rpm -q --qf '%{VERSION}' "$2")
    git init -q "$3"
    git -C "$3" fetch -q --depth 1 "https://github.com/KDE/$1.git" "refs/tags/v$version"
    git -C "$3" checkout -q FETCH_HEAD
    git -C "$3" apply "$FILES/$4"
}

build() { # build-folder target plugin folder
    # CMAKE_SKIP_RPATH: without it, KWin and Plasma would look for libraries in
    # /tmp, where any program can write.
    cmake --build "$1" -j"$(nproc)" --target "$2"
    local plugin
    plugin=$(find "$1" -name "$3.so" -print -quit)
    if ldd "$plugin" | grep 'not found'; then
        return 1
    fi
    install -D -s -m755 "$plugin" "/out$PLUGINS/$4/$3.so"
}

dock() {
    local plugin=org.kde.plasma.taskmanager
    test -e "$PLUGINS/plasma/applets/$plugin.so"
    fetch plasma-desktop plasma-desktop /tmp/dock dock-marks.patch
    # Only this widget, without what the rest of plasma-desktop needs.
    cp "$FILES/dock.cmake" /tmp/dock/CMakeLists.txt
    cmake -S /tmp/dock -B /tmp/build-dock -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_INSTALL_PREFIX=/usr -DCMAKE_SKIP_RPATH=ON -DBUILD_TESTING=OFF
    build /tmp/build-dock "$plugin" "$plugin" plasma/applets
}

buttons() {
    test -e "$PLUGINS/org.kde.kdecoration3/org.kde.breeze.so"
    fetch breeze plasma-breeze /tmp/buttons window-buttons.patch
    python3 "$FILES/plugin-name.py" /tmp/buttons/kdecoration/breeze.json
    cmake -S /tmp/buttons -B /tmp/build-buttons -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_INSTALL_PREFIX=/usr -DCMAKE_SKIP_RPATH=ON -DBUILD_TESTING=OFF -DBUILD_QT5=OFF \
        -DBUILD_CURSOR=OFF -DWITH_WALLPAPERS=OFF
    build /tmp/build-buttons breezedecoration org.medleyos.decoration \
        org.kde.kdecoration3
}

settings() {
    local qml target=/out/usr/lib/medleyos/settings-qml module file log
    qml=$(rpm --eval '%{_libdir}')/qt6/qml
    mkdir -p /tmp/settings
    for module in org/kde/kcmutils org/kde/kirigami/layouts \
        org/kde/kirigami/forms/private/{cards,templates}; do
        mkdir -p "/tmp/settings/$module"
        # Links to the files of KDE, except the changed ones. "prefer" would
        # make Qt read the copy inside KDE's library instead of these files.
        for file in "$qml/$module"/*; do
            ln -s "$file" "/tmp/settings/$module/"
        done
        rm "/tmp/settings/$module/qmldir"
        grep -v '^prefer ' "$qml/$module/qmldir" >"/tmp/settings/$module/qmldir"
    done
    while read -r file; do
        rm "/tmp/settings/$file"
        cp "$qml/$file" "/tmp/settings/$file"
    done < <(sed -n 's/^+++ b\///p' "$FILES/settings-cards.patch")
    (cd /tmp/settings && git apply "$FILES/settings-cards.patch")
    log=$(QML_IMPORT_PATH=/tmp/settings KDE_KIRIGAMI_FORMS_STYLE=cards QT_FORCE_STDERR_LOGGING=1 \
        QT_QPA_PLATFORM=offscreen QT_QUICK_BACKEND=software \
        timeout 60 "$(rpm --eval '%{_libdir}')/qt6/bin/qml" "$FILES/settings-test.qml" 2>&1) || true
    echo "$log"
    grep -q 'cards: true true' <<<"$log"
    if grep -q '/tmp/settings/' <<<"$log"; then
        return 1
    fi
    mkdir -p "$(dirname "$target")"
    cp -a /tmp/settings "$target"
}

# Each part runs in its own process, because bash ignores "set -e" inside "if".
if [ $# -eq 1 ]; then
    "$1"
    exit
fi

mkdir -p /out
dnf5 -y install --setopt=install_weak_deps=False \
    'cmake(KDecoration3)' \
    'cmake(KF6ColorScheme)' \
    'cmake(KF6Config)' \
    'cmake(KF6CoreAddons)' \
    'cmake(KF6GlobalAccel)' \
    'cmake(KF6GuiAddons)' \
    'cmake(KF6I18n)' \
    'cmake(KF6IconThemes)' \
    'cmake(KF6ItemModels)' \
    'cmake(KF6KCMUtils)' \
    'cmake(KF6KIO)' \
    'cmake(KF6Notifications)' \
    'cmake(KF6Service)' \
    'cmake(KF6WindowSystem)' \
    'cmake(KF6XmlGui)' \
    'cmake(KSysGuard)' \
    'cmake(LibNotificationManager)' \
    'cmake(Plasma)' \
    'cmake(PlasmaActivities)' \
    'cmake(PlasmaActivitiesStats)' \
    'cmake(Qt6Quick)' \
    'cmake(Qt6Svg)' \
    'pkgconfig(x11)' \
    'pkgconfig(xcb)' \
    cmake \
    extra-cmake-modules \
    gcc-c++ \
    gettext
for part in dock buttons settings; do
    if ! bash "$0" "$part"; then
        echo "::warning::Mosaic: \"$part\" could not be built, so the image does not have it"
    fi
done
find /out -type f
