#!/usr/bin/env bash
# Turns off the automatic system updates of the base image. Runs at image
# build time (BlueBuild script module).
#
# Universal Blue enables rpm-ostreed-automatic.timer with the "stage" policy:
# every night it downloads the newest image and installs it for the next
# restart. In MedleyOS the user decides, with medleyos-update or the Updates
# page in System Settings. See docs/decisions.md.
set -euo pipefail

TIMER=rpm-ostreed-automatic.timer
CONF=/etc/rpm-ostreed.conf

systemctl disable "$TIMER"
# is-enabled returns an error for disabled units, so read its text instead.
state=$(systemctl is-enabled "$TIMER" || true)
if [ "$state" != disabled ]; then
    echo "$TIMER is '$state', not 'disabled'" >&2
    exit 1
fi

# Also the policy, so that starting the service by hand installs nothing.
sed -i 's/^#\?AutomaticUpdatePolicy=.*/AutomaticUpdatePolicy=none/' "$CONF"
if ! grep -qx 'AutomaticUpdatePolicy=none' "$CONF"; then
    echo "$CONF does not set AutomaticUpdatePolicy=none" >&2
    exit 1
fi
