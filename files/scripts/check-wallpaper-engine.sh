#!/usr/bin/env bash
# Stops the image build if wallpaper-engine-kde-plugin would not load: a
# library or a QML module it needs is missing from the image. Plasma would
# only say so when the user picks the wallpaper type.
set -euo pipefail

QML=/usr/lib64/qt6/qml
PLUGIN=$QML/com/github/catsout/wallpaperEngineKde/libWallpaperEngineKde.so

if ! libraries=$(ldd "$PLUGIN"); then
    echo "$PLUGIN is missing" >&2
    exit 1
fi
if grep 'not found' <<<"$libraries"; then
    echo "$PLUGIN needs the libraries above" >&2
    exit 1
fi
for module in QtMultimedia QtWebChannel QtWebEngine Qt5Compat/GraphicalEffects; do
    if [ ! -d "$QML/$module" ]; then
        echo "The QML module $module is missing" >&2
        exit 1
    fi
done
test -f /usr/share/plasma/wallpapers/com.github.catsout.wallpaperEngineKde/metadata.json
# What the "Image" wallpaper type needs to show it (add-live-wallpapers.py).
test -f /usr/share/plasma/wallpapers/com.github.catsout.wallpaperEngineKde/contents/ui/WallpaperView.qml
grep -q MedleyosLiveWallpaper /usr/share/plasma/wallpapers/org.kde.image/contents/ui/main.qml
echo "wallpaper-engine-kde-plugin can load"
