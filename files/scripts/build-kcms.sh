#!/usr/bin/env bash
# Builds the MedleyOS pages for System Settings (files/src/kcm_medleyos_*) and
# the first-boot assistant (files/src/medleyos_welcome), and installs the panel
# icon (files/src/plasmoid_medleyos_version), in the "kcms" stage, which starts from the same base image as MedleyOS so that
# they link against the same Qt and KDE Frameworks. The result is installed
# into /out, and the main build copies /out into the image (see
# recipes/common/system.yml). The compiler and the development packages stay
# in this stage and never reach the image.
set -euo pipefail

SRC="${CONFIG_DIRECTORY:-/tmp/files}/src"

dnf5 -y install --setopt=install_weak_deps=False \
    cmake \
    extra-cmake-modules \
    gcc-c++ \
    gettext \
    kf6-kcmutils-devel \
    kf6-kcoreaddons-devel \
    kf6-kdbusaddons-devel \
    kf6-ki18n-devel \
    kf6-kiconthemes-devel \
    qt6-qtbase-devel \
    qt6-qtdeclarative-devel

for source in "$SRC"/kcm_medleyos_*/ "$SRC"/medleyos_welcome/ "$SRC"/plasmoid_medleyos_version/; do
    build=/tmp/build-$(basename "$source")
    cmake -S "$source" -B "$build" \
        -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_INSTALL_PREFIX=/usr \
        -DKDE_INSTALL_USE_QT_SYS_PATHS=ON \
        -DBUILD_TESTING=OFF
    cmake --build "$build" -j"$(nproc)"
    DESTDIR=/out cmake --install "$build"
done

echo "Files for the image:"
find /out -type f
