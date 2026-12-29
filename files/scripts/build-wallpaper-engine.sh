#!/usr/bin/env bash
# Builds wallpaper-engine-kde-plugin in the "wallpaper-engine" stage. It is
# the Plasma wallpaper plugin that plays the wallpapers a user has subscribed
# to in Wallpaper Engine (Steam). The plugin is free software (GPL 2.0); it
# includes nothing from Wallpaper Engine.
#
# The source is the maintained fork: the original repository
# (catsout/wallpaper-engine-kde-plugin) moved to another project in 2026. See
# docs/decisions.md. To update it, change COMMIT and test in a virtual machine.
#
# The result goes to /out, and the main build copies /out into the image. The
# libraries it needs at run time are in recipes/common/system.yml, and
# check-wallpaper-engine.sh checks them.
set -euo pipefail

REPO=https://github.com/RainyPixel/wallpaper-engine-kde-plugin.git
COMMIT=f470d34ad3cf5d1f6b6b636c700fdd284ca7eeb4
PATCHES="${CONFIG_DIRECTORY:-/tmp/files}/scripts"

dnf5 -y install --setopt=install_weak_deps=False \
    cmake \
    extra-cmake-modules \
    freetype-devel \
    gcc-c++ \
    git-core \
    kf6-kconfig-devel \
    kf6-kcoreaddons-devel \
    kf6-kpackage-devel \
    libplasma-devel \
    lz4-devel \
    mesa-libGL-devel \
    mpv-devel \
    plasma-workspace-devel \
    pulseaudio-libs-devel \
    qt6-qtbase-devel \
    qt6-qtbase-private-devel \
    qt6-qtdeclarative-devel \
    qt6-qtwebchannel-devel \
    vulkan-headers \
    vulkan-loader-devel

# Optional: video inside "scene" wallpapers. The base image takes FFmpeg from
# a repository other than Fedora's, so the name of the package can vary.
dnf5 -y install --setopt=install_weak_deps=False ffmpeg-devel ||
    echo "Without the FFmpeg headers: videos inside scene wallpapers will not play."

SRC=/tmp/wallpaper-engine-kde-plugin
git init -q "$SRC"
git -C "$SRC" fetch -q --depth 1 "$REPO" "$COMMIT"
git -C "$SRC" checkout -q FETCH_HEAD
# If one of these does not apply after changing COMMIT, see whether the plugin
# does something like it already.
# - follow: reads the choice that medleyos-wallpaper-engine saves, also when
#   it is a packed scene, and lets the last choice win. MedleyOS uses the plugin inside the "Image"
#   type; this is for those who choose the type of the plugin.
# - scenes: loads scene wallpapers faster and draws their particles.
# - placeholder: shows black, not an unrelated image, while a scene loads.
git -C "$SRC" apply "$PATCHES/wallpaper-engine-follow.patch"
git -C "$SRC" apply "$PATCHES/wallpaper-engine-scenes.patch"
git -C "$SRC" apply "$PATCHES/wallpaper-engine-placeholder.patch"
git -C "$SRC" submodule update -q --init --depth 1 \
    src/backend_scene/third_party/{Eigen,SPIRV-Reflect,glslang,miniaudio,nlohmann}

cmake -S "$SRC" -B /tmp/build-wallpaper-engine \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX=/usr
cmake --build /tmp/build-wallpaper-engine -j"$(nproc)"
DESTDIR=/out cmake --install /tmp/build-wallpaper-engine --strip
python3 "$PATCHES/make-wallpaper-engine-view.py" \
    /out/usr/share/plasma/wallpapers/com.github.catsout.wallpaperEngineKde
install -Dm644 "$SRC/LICENSE" /out/usr/share/licenses/wallpaper-engine-kde-plugin/LICENSE

echo "Files for the image:"
find /out -type f
