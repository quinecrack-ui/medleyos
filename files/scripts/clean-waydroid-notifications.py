#!/usr/bin/env python3
"""Makes Waydroid remove its notifications from the desktop when it closes.

It adds two pieces to notification_manager.py of Waydroid, which use
/usr/lib/medleyos/waydroid_notifications.py. That file explains the rest.
The build stops here if Waydroid changes its file: find the new place for the
two texts below, or drop this if Waydroid does it by itself.
Usage: clean-waydroid-notifications.py [FILE]
"""

import sys
from pathlib import Path

FILE = "/usr/lib/waydroid/tools/services/notification_manager.py"

CHANGES = {
    "    listeners = []\n    pending_tokens = dict()\n":
        "    # Added by MedleyOS.\n"
        "    import sys\n"
        '    sys.path.append("/usr/lib/medleyos")\n'
        "    from waydroid_notifications import Notifications\n"
        "    dbus_proxy = args.medleyos_notifications = Notifications(dbus_proxy)\n\n",
    "    for signal in bus_signals:\n        signal.remove()\n":
        '    if getattr(args, "medleyos_notifications", None):  # added by MedleyOS\n'
        "        args.medleyos_notifications.close_all()\n",
}


def main():
    file = Path(sys.argv[1] if len(sys.argv) > 1 else FILE)
    text = file.read_text("utf-8")
    for anchor, added in CHANGES.items():
        if text.count(anchor) != 1:
            sys.exit(f"{file} has changed. See the start of this script.")
        text = text.replace(anchor, added + anchor)
    compile(text, file, "exec")
    file.write_text(text, "utf-8")


main()
