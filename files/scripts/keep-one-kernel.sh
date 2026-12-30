#!/usr/bin/env bash
# Leaves only the kernel of the image in /usr/lib/modules. Runs at image build
# time in the Nvidia edition, after `akmods` and before `initramfs`.
#
# The Nvidia installer can replace the kernel of the base image with a newer
# one. The old one leaves behind a folder without a kernel, and the `initramfs`
# module would make a useless initramfs for it. The build stops unless exactly
# one kernel is left.
set -euo pipefail

MODULES=${MODULES:-/usr/lib/modules}  # another folder in the tests

kernels=()
for folder in "$MODULES"/*/; do
    [ -d "$folder" ] || continue
    if [ -e "$folder/vmlinuz" ]; then
        kernels+=("$(basename "$folder")")
    else
        echo "Removing $folder, which has no kernel"
        rm -r "$folder"
    fi
done

if [ "${#kernels[@]}" -ne 1 ]; then
    echo "Expected one kernel in $MODULES, found ${#kernels[@]}: ${kernels[*]}" >&2
    exit 1
fi
echo "Kernel of the image: ${kernels[0]}"
