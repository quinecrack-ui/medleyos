#!/usr/bin/env bash
# Makes the menu entries of Discover open it with the original icons of the
# apps (/usr/libexec/medleyos-discover). Runs at image build time (BlueBuild
# script module). The notice of updates and the links of apps also use these
# entries.
set -euo pipefail

test -x /usr/libexec/medleyos-discover
for entry in /usr/share/applications/org.kde.discover*.desktop; do
    sed -i -E 's#^Exec=(/usr/bin/)?plasma-discover( |$)#Exec=/usr/libexec/medleyos-discover\2#' "$entry"
done
grep -q '^Exec=/usr/libexec/medleyos-discover' /usr/share/applications/org.kde.discover.desktop
