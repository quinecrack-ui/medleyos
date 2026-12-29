"""Keeps the old notifications of Android off the desktop.

Waydroid copies the notifications of Android to the desktop, but it does not
remove them when Android closes, and then nobody can. Some Android apps also
show the same ones every time Android starts, for example those of finished
downloads. files/scripts/clean-waydroid-notifications.py puts this class
between Waydroid and the notifications of Plasma.
"""

import hashlib
import os
import threading
import time
from pathlib import Path

REPEATS = 180   # seconds after the start in which a known one is a repetition
REMEMBERED = 200
SAVE_AFTER = 5  # seconds, so that a progress bar does not write all the time


def state_file():
    state = os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state"
    return Path(state) / "medleyos/android-notifications"


def save_later(save):
    from gi.repository import GLib  # Waydroid already uses it
    GLib.timeout_add_seconds(SAVE_AFTER, save)


class Notifications:
    """Does the same as the D-Bus interface that it receives, except that."""

    def __init__(self, desktop, path=None, later=None, clock=time.monotonic):
        self.desktop = desktop
        self.path = path or state_file()
        self.later = later or save_later
        self.clock = clock
        self.start = clock()
        self.lock = threading.Lock()
        self.on_screen = set()
        self.closed = False
        self.waiting = False
        try:
            self.known = self.path.read_text("ascii").split()
        except (OSError, ValueError):
            self.known = []
        self.earlier = set(self.known)

    # The names of these methods are those of org.freedesktop.Notifications.

    def Notify(self, app, replaces, icon, title, text, actions, hints, timeout):
        """Returns the number of the notification, or 0 if it is not shown."""
        if self.closed or not (title or text):  # Android groups others in an empty one
            return 0
        if self.repeated(str(hints.get("desktop-entry")), title, text) and not replaces:
            return 0
        number = self.desktop.Notify(app, replaces, icon, title, text, actions, hints, timeout)
        with self.lock:
            self.on_screen.add(int(number))
        return number

    def CloseNotification(self, number):
        with self.lock:
            self.on_screen.discard(int(number))
        self.desktop.CloseNotification(number)

    def connect_to_signal(self, *args, **kwargs):
        return self.desktop.connect_to_signal(*args, **kwargs)

    def repeated(self, *parts):
        """Remembers a notification. True if it is from before this start."""
        # Only a summary is saved, not what the notification says.
        key = hashlib.sha256("\0".join(map(str, parts)).encode()).hexdigest()
        with self.lock:
            if key in self.known:
                self.known.remove(key)
            self.known.append(key)
            del self.known[:-REMEMBERED]
            wait, self.waiting = not self.waiting, True
        if wait:
            self.later(self.save)
        return key in self.earlier and self.clock() - self.start < REPEATS

    def save(self):
        with self.lock:
            self.waiting = False
            text = "\n".join(self.known) + "\n"
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            new = self.path.with_name(self.path.name + ".new")
            new.write_text(text, "ascii")
            new.replace(self.path)
        except OSError:
            pass  # they will be shown again, nothing worse
        return False  # GLib does not call it again

    def close_all(self):
        """Android is closing: removes its notifications from the desktop."""
        self.closed = True
        with self.lock:
            numbers, self.on_screen = sorted(self.on_screen), set()
        for number in numbers:
            try:
                self.desktop.CloseNotification(number)
            except Exception:  # the user is logging out and Plasma has ended
                break
        if self.waiting:
            self.save()
