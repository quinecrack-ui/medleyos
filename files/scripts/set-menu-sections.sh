#!/usr/bin/env bash
# Leaves one section for each system in the application menu: Linux, Windows
# and Android (files/system/etc/xdg/menus/applications-merged/medleyos.menu).
# Runs at image build time (BlueBuild script module), after Waydroid is
# installed. The Android section uses the category of Waydroid's own section,
# so that one has to go.
set -euo pipefail

MENUS=/etc/xdg/menus/applications-merged
test -f "$MENUS/medleyos.menu"
if ! grep -q X-WayDroid-App "$MENUS/waydroid.menu"; then
    echo "Waydroid gives another category to its apps: change medleyos.menu" >&2
    exit 1
fi
rm "$MENUS/waydroid.menu"
systemctl --global enable medleyos-menu-sections.service
