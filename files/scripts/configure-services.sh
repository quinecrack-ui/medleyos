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

# Remote access ships turned off; medleyos-remote turns it on.
for unit in sshd.service tailscaled.service; do
    systemctl disable "$unit"
done
# The daily copies of the home folders: medleyos-protection turns them on.
systemctl disable medleyos-protection-copy.timer
systemctl cat --global app-org.kde.krdpserver.service >/dev/null

# The antivirus only runs when medleyos-antivirus starts it, and downloads its
# signatures for each user. The service of Fedora would do it for everyone.
systemctl disable clamav-freshclam.service
systemctl --global disable medleyos-antivirus-scan.timer medleyos-antivirus-update.timer medleyos-antivirus-clamd.service

# Once a day, each user session looks for a system update and shows a
# notification if there is one. It downloads and installs nothing.
systemctl --global enable medleyos-update-notify.timer

# Shows on the desktop the wallpaper chosen in Wallpaper Engine. Without that
# program it does nothing, and no process waits for it.
systemctl --global enable medleyos-wallpaper-engine.path medleyos-wallpaper-engine-sync.service

# Gives the window buttons of Mosaic to the apps that draw their own, once at
# login and when a browser creates its profile.
systemctl --global enable medleyos-window-buttons.path medleyos-window-buttons.service

# Once at login, adds or removes the icon next to the clock that offers a newer
# version already on the disk. It ends at once.
systemctl --global enable medleyos-version-icon.service
# The icon runs commands with this part of Plasma.
test -e /usr/lib64/qt6/qml/org/kde/plasma/plasma5support/qmldir

# Once for each user: the Epic Games Launcher installed before had a general icon.
systemctl --global enable medleyos-epic-icon.service

# Lets apps such as Firefox read text aloud. Without this socket, Firefox warns
# that Speech Dispatcher cannot be opened. systemd starts the program only when
# an app connects, and it ends by itself (speech-dispatcher.service.d).
systemctl --global enable speech-dispatcher.socket

# During shutdown, marks the older versions of the system in the boot menu.
systemctl enable medleyos-boot-labels.service
# It has to stop after this unit of OSTree, which writes the menu.
systemctl cat ostree-finalize-staged.service >/dev/null

# medleyos-update rollback needs this subcommand of ostree.
ostree admin set-default --help >/dev/null
# It reads the history of rpm-ostree with GLib, and medleyos-controller-activity
# talks to Plasma with it.
python3 -c "from gi.repository import GLib"

# Programs the medleyos-* commands and WinBoat call.
missing=0
for program in btrfs busctl clamd clamdscan clamscan distrobox docker efibootmgr firewall-cmd flatpak freshclam gpasswd kcmshell6 kreadconfig6 rsvg-convert \
    grub2-editenv kdialog krdpserver kwriteconfig6 nft notify-send openssl \
    pkexec pkill plasma-apply-colorscheme podman rpm rpm-ostree skopeo sshd \
    systemsettings tailscale update-desktop-database waydroid xdg-open xfreerdp; do
    if ! command -v "$program" >/dev/null; then
        echo "$program is not in the image" >&2
        missing=1
    fi
done
[ "$missing" -eq 0 ]
test -x /usr/libexec/plasma-changeicons
docker compose version
# WinBoat's AppImage needs FUSE 2.
test -e /usr/lib64/libfuse.so.2
