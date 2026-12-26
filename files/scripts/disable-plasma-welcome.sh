#!/usr/bin/env bash
# Stops Plasma's Welcome Center from opening by itself, so that a new user
# sees only the MedleyOS assistant (medleyos-welcome). Runs at image build
# time (BlueBuild script module).
#
# A module of KDE's background service (kded) opens the Welcome Center at the
# first login and after each new version of Plasma. Only that module is
# removed: the program stays in the application menu.
set -euo pipefail

MODULE=/usr/lib64/qt6/plugins/kf6/kded/kded_plasma_welcome.so

if [ -e "$MODULE" ]; then
    rm "$MODULE"
elif rpm -q plasma-welcome >/dev/null; then
    echo "plasma-welcome is in the image, but $MODULE is not: find what opens it now" >&2
    rpm -ql plasma-welcome | grep -E 'kded|autostart' >&2 || true
    exit 1
fi
echo "Plasma's Welcome Center does not open by itself"
