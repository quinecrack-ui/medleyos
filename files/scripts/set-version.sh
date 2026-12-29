#!/usr/bin/env bash
# Writes the version number of MedleyOS in /usr/lib/os-release. Runs at image
# build time, after the os-release module and before the initramfs module.
# build.yml calculates the number and leaves it in files/version. An image
# built on a computer has no such file, and no number.
set -euo pipefail

file="${CONFIG_DIRECTORY:-/tmp/files}/version"
release=/usr/lib/os-release
if [ ! -s "$file" ]; then
    echo "There is no version number."
    exit 0
fi
version=$(<"$file")
if [[ ! "$version" =~ ^[0-9]+\.[0-9]+(-test)?$ ]]; then
    echo "'$version' is not a version number" >&2
    exit 1
fi
# PRETTY_NAME is the name in the boot menu.
# The new line goes after it and not at the end of the file, which has no line
# break there.
sed -i -e '/^MEDLEYOS_VERSION=/d' \
    -e "s/^PRETTY_NAME=.*/PRETTY_NAME=\"MedleyOS v$version\"\nMEDLEYOS_VERSION=\"$version\"/" "$release"
grep -x "PRETTY_NAME=\"MedleyOS v$version\"" "$release"
grep -x "MEDLEYOS_VERSION=\"$version\"" "$release"
