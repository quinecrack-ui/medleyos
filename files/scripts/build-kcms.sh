#!/usr/bin/env bash
# Builds the Anti-Cheat module for System Settings
# (files/src/kcm_medleyos_anticheat) in the kcm-anticheat stage, which starts
# from the same base image as MedleyOS so that it links against the same Qt
# and KDE Frameworks. The result is installed into /out, and the main build
# copies /out into the image (see recipes/common/system.yml). The compiler and
# the development packages stay in this stage and never reach the image.
set -euo pipefail

SRC="${CONFIG_DIRECTORY:-/tmp/files}/src/kcm_medleyos_anticheat"
BUILD=/tmp/build-kcm-anticheat

dnf5 -y install --setopt=install_weak_deps=False \
    cmake \
    extra-cmake-modules \
    gcc-c++ \
    gettext \
    kf6-kcmutils-devel \
    kf6-kcoreaddons-devel \
    kf6-ki18n-devel \
    qt6-qtbase-devel \
    qt6-qtdeclarative-devel

cmake -S "$SRC" -B "$BUILD" \
    -DCMAKE_BUILD_TYPE=Release \
    -DCMAKE_INSTALL_PREFIX=/usr \
    -DKDE_INSTALL_USE_QT_SYS_PATHS=ON \
    -DBUILD_TESTING=OFF
cmake --build "$BUILD" -j"$(nproc)"
DESTDIR=/out cmake --install "$BUILD"

echo "Files for the image:"
find /out -type f
