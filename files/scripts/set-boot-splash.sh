#!/usr/bin/env bash
# Makes the MedleyOS boot splash (Plymouth theme "medleyos") the default.
# Runs at image build time (BlueBuild script module).
#
# Plymouth starts from the initramfs, so the change only shows if the
# initramfs is regenerated afterwards: both recipes end with BlueBuild's
# `initramfs` module, and check-boot-splash.sh checks the result.
set -euo pipefail

THEMES=/usr/share/plymouth/themes

# The theme only ships its own logo. The spinner, the password box and the
# keyboard icons are Plymouth's, from its "spinner" theme.
for image in "$THEMES"/spinner/*.png; do
    name=$(basename "$image")
    if [ "$name" != watermark.png ]; then
        install -m 644 "$image" "$THEMES/medleyos/$name"
    fi
done

plymouth-set-default-theme medleyos
current=$(plymouth-set-default-theme)
if [ "$current" != medleyos ]; then
    echo "The default Plymouth theme is '$current', not 'medleyos'" >&2
    exit 1
fi
