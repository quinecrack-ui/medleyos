#!/usr/bin/env bash
# Stops the build of the Nvidia edition if its initramfs lacks the Nvidia
# driver or still has nouveau (omit-nouveau.sh). Runs after `initramfs`.
set -euo pipefail

for kernel in /usr/lib/modules/*/; do
    # Skip leftover folders that have no kernel.
    [ -e "$kernel/vmlinuz" ] || continue
    files=$(lsinitrd "$kernel/initramfs.img")
    grep -q '/nvidia-drm\.ko' <<<"$files"
    grep -qE '/firmware/nvidia/[0-9.]+/gsp_' <<<"$files"
    if grep -E '/nouveau\.ko|/firmware/nvidia/[a-z0-9]+/gsp/gsp-' <<<"$files" >&2; then
        echo "The initramfs of $kernel still has nouveau" >&2
        exit 1
    fi
    du -h "$kernel/initramfs.img"
done
