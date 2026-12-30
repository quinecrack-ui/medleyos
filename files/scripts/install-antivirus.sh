#!/usr/bin/env bash
# Installs ClamAV for medleyos-antivirus, which is off until the user turns it
# on. The Fedora package brings more than 100 MB of signatures that would be old
# by then, and each user downloads new ones. They are deleted here, in the same
# script (and layer of the image) that installs them, so that nobody downloads
# them with the system.
set -euo pipefail

dnf5 -y install --setopt=install_weak_deps=False clamav clamav-freshclam clamd
rm -f /var/lib/clamav/*.cvd /var/lib/clamav/*.cld
