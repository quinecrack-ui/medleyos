#!/usr/bin/env bash
# Leaves nouveau, the open Nvidia driver, out of the initramfs of the Nvidia
# edition. Runs at image build time, before the `initramfs` module.
#
# This edition never loads nouveau (rd.driver.blacklist=nouveau), but its
# firmware took about 100 MB of the 330 MB that the boot loader has to read
# from the disk on every boot. nova_core uses the same firmware. The drivers
# stay in /usr/lib/modules.
set -euo pipefail

cat >/usr/lib/dracut/dracut.conf.d/99-medleyos-omit-nouveau.conf <<'EOF'
omit_drivers+=" nouveau nova_core nova_drm "
EOF
