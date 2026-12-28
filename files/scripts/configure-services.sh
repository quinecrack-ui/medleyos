#!/usr/bin/env bash
# Decides which services of the phase 2 packages start by themselves. Runs at
# image build time (BlueBuild script module), after the packages are installed.
set -euo pipefail

# Docker ships turned off. Fedora enables docker.socket by default, and
# medleyos-winboat turns it on when the user asks for it. The preset file
# (files/system/usr/lib/systemd/system-preset/) keeps it off if systemd
# applies the presets on the first boot.
for unit in docker.socket docker.service; do
    systemctl disable "$unit"
    state=$(systemctl is-enabled "$unit" || true)
    if [ "$state" != disabled ]; then
        echo "$unit is '$state', not 'disabled'" >&2
        exit 1
    fi
done

# Once a day, each user session looks for a system update and shows a
# notification if there is one. It downloads and installs nothing.
systemctl --global enable medleyos-update-notify.timer

# Shows on the desktop the wallpaper chosen in Wallpaper Engine. Without that
# program it does nothing, and no process waits for it.
systemctl --global enable medleyos-wallpaper-engine.path medleyos-wallpaper-engine.service

# During shutdown, marks the older versions of the system in the boot menu.
systemctl enable medleyos-boot-labels.service
# It has to stop after this unit of OSTree, which writes the menu.
systemctl cat ostree-finalize-staged.service >/dev/null

# medleyos-update rollback needs this subcommand of ostree.
ostree admin set-default --help >/dev/null
# It reads the history of rpm-ostree with GLib.
python3 -c "from gi.repository import GLib"

# Programs the medleyos-* commands and WinBoat call.
missing=0
for program in busctl docker efibootmgr gpasswd kwriteconfig6 notify-send \
    pkexec plasma-apply-colorscheme skopeo systemsettings waydroid xfreerdp; do
    if ! command -v "$program" >/dev/null; then
        echo "$program is not in the image" >&2
        missing=1
    fi
done
[ "$missing" -eq 0 ]
test -x /usr/libexec/plasma-changeicons
docker compose version
# apply-theme-defaults.py turns on this KWin plugin. Without it, the screen
# turns off while playing with a game controller.
test -e /usr/lib64/qt6/plugins/kwin/plugins/gamecontroller.so
test "$(kreadconfig6 --file /etc/xdg/kwinrc --group Plugins --key gamecontrollerEnabled)" = true
# WinBoat's AppImage needs FUSE 2.
test -e /usr/lib64/libfuse.so.2
