#!/usr/bin/env bash
# Compiles files/src/medleyos_bridge/ in the "windows-bridge" stage:
# medleyos-bridge.exe, which runs in Wine next to the Windows programs that draw
# on the desktop, and three small programs to test it (medleyos-bridge test).
# Their source is part of MedleyOS; nothing comes from Windows.
#
# The result goes to /out, and the main build copies /out into the image.
set -euo pipefail

dnf5 -y install --setopt=install_weak_deps=False mingw64-gcc

"${CONFIG_DIRECTORY:-/tmp/files}/src/medleyos_bridge/build.sh" /out/usr/lib/medleyos/bridge
chmod 644 /out/usr/lib/medleyos/bridge/*.exe
ls -l /out/usr/lib/medleyos/bridge
