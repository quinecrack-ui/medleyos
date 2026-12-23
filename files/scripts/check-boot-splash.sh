#!/usr/bin/env bash
# Stops the image build if the initramfs does not contain the MedleyOS boot
# splash. Runs after BlueBuild's `initramfs` module.
set -euo pipefail

LOGO=usr/share/plymouth/themes/medleyos/watermark.png

for initramfs in /usr/lib/modules/*/initramfs.img; do
    if ! lsinitrd -f "$LOGO" "$initramfs" | cmp - "/$LOGO"; then
        echo "$initramfs does not include /$LOGO" >&2
        exit 1
    fi
    echo "MedleyOS boot splash found in $initramfs"
done
