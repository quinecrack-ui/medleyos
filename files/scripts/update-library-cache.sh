#!/usr/bin/env bash
# Makes the list of libraries of the image, which medleyos-library-cache copies
# on the first boot of each version. Runs at image build time, after the last
# module that installs packages.
set -euo pipefail

ldconfig -X
test -s /etc/ld.so.cache
# The drop-in in files/system/ does nothing if the service changes its name.
grep -q '^ExecStart=.*ldconfig -X' /usr/lib/systemd/system/ldconfig.service
