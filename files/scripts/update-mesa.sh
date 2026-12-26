#!/usr/bin/env bash
# Updates Mesa to the version in the repositories. Runs at image build time
# (BlueBuild script module), only in the Nvidia edition and before the akmods
# module.
#
# The Nvidia installer adds the 32-bit Mesa packages, always in the newest
# version. RPM refuses to install them next to 64-bit packages of another
# version ("conflicts with file from package"), and that happens whenever the
# base image is older than the repositories.
set -euo pipefail

mapfile -t packages < <(rpm -qa --queryformat '%{NAME}\n' 'mesa-*' | sort -u)
if [ "${#packages[@]}" -eq 0 ]; then
    echo "No Mesa packages found" >&2
    exit 1
fi

# Universal Blue locks these packages, so that they keep coming from the
# fedora-multimedia repository. Unlock them for the update, then lock them
# again. Unlocking fails if there was no lock, which is fine.
dnf5 -y versionlock delete "${packages[@]}" || true
dnf5 -y upgrade "${packages[@]}"
dnf5 -y versionlock add "${packages[@]}"

rpm -q "${packages[@]}"
