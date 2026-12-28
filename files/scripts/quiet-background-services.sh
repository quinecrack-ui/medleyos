#!/usr/bin/env bash
# Keeps services that nobody is using from starting with the system. Runs at
# image build time (BlueBuild script module), after the default-flatpaks
# module, which turns its own services on.
set -euo pipefail

# Waydroid starts by itself when an Android app opens, through D-Bus.
systemctl disable waydroid-container.service
grep -qx 'SystemdService=waydroid-container.service' \
    /usr/share/dbus-1/system-services/id.waydro.Container.service

# This one installs apps for a single user, and MedleyOS has none of those.
CONFIG=/usr/share/bluebuild/default-flatpaks/configuration.yaml
if ! grep -q 'scope: user' "$CONFIG"; then
    systemctl --global disable user-flatpak-setup.timer
fi

# The drop-ins in files/system/ do nothing if their service changes its name.
for unit in system-flatpak-setup.service flatpak-system-update.{service,timer} \
    fedora-atomic-desktop-{appstream-cache-refresh,mandb-update}.service \
    atomic-update-ca-trust.service; do
    test -e "/usr/lib/systemd/system/$unit"
done
test -e /usr/lib/systemd/user/flatpak-user-update.service
test -e /usr/lib/systemd/user/flatpak-user-update.timer

# None of the apps is installed at build time, so the answer has to be "yes"
# and name the first one: it shows that the list can be read.
grep -q 'is not installed' <<<"$(/usr/libexec/medleyos-flatpaks-missing)"
