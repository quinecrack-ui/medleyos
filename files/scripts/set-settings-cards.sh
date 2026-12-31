#!/usr/bin/env bash
# Makes System Settings use the QML files that the "mosaic" stage prepared
# (build-mosaic.sh, "settings"), so that the pages of KDE have the look of
# those of MedleyOS. Runs at image build time (BlueBuild script module).
set -euo pipefail

if [ ! -d /usr/lib/medleyos/settings-qml ]; then
    echo "::warning::System Settings: the pages of KDE keep the look of KDE"
    rm /usr/libexec/medleyos-systemsettings
    exit
fi
install -d /usr/libexec/medleyos
mv /usr/bin/systemsettings /usr/libexec/medleyos/systemsettings
mv /usr/libexec/medleyos-systemsettings /usr/bin/systemsettings
chmod 755 /usr/bin/systemsettings
