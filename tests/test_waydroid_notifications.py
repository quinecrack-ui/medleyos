import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from helpers import ROOT, load

MODULE = ROOT / "files/system/usr/lib/medleyos/waydroid_notifications.py"
SCRIPT = ROOT / "files/scripts/clean-waydroid-notifications.py"

# The parts of Waydroid 1.6.3 that matter here.
WAYDROID = '''\
stopping = False
bus_signals = []

def start(args, session):
    def notify(summary):
        return dbus_proxy.Notify("App", 0, "", summary, "", [], {}, -1)

    dbus_proxy = args.desktop

    listeners = []
    pending_tokens = dict()
    args.notify = notify

def stop(args):
    global stopping
    stopping = True
    for signal in bus_signals:
        signal.remove()
'''


class Desktop:
    def __init__(self):
        self.number = 0
        self.shown = {}

    def Notify(self, app, replaces, icon, title, text, actions, hints, timeout):
        if not replaces:
            self.number += 1
            replaces = self.number
        self.shown[replaces] = title
        return replaces

    def CloseNotification(self, number):
        del self.shown[number]


class NotificationsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "medleyos/android-notifications"
        self.module = load(MODULE)
        self.now = 0

    def session(self):
        self.now = 0
        self.desktop = Desktop()
        return self.module.Notifications(self.desktop, self.path, later=lambda save: None,
                                         clock=lambda: self.now)

    def notify(self, session, title, text="", replaces=0):
        return session.Notify("App", replaces, "", title, text, [],
                              {"desktop-entry": "waydroid.app"}, -1)

    def test_closing_android_removes_its_notifications(self):
        session = self.session()
        first = self.notify(session, "one")
        self.notify(session, "two")
        session.CloseNotification(first)
        session.close_all()
        self.assertEqual(self.desktop.shown, {})
        self.assertEqual(self.notify(session, "late"), 0)
        self.assertEqual(self.desktop.shown, {})

    def test_old_ones_do_not_come_back(self):
        session = self.session()
        self.notify(session, "Download", "a.apk")
        session.close_all()
        for _start in range(2):  # they are still known the second time
            session = self.session()
            self.assertEqual(self.notify(session, "Download", "a.apk"), 0)
            self.assertTrue(self.notify(session, f"New {_start}", "b.apk"))
            session.close_all()

    def test_the_same_text_later_is_shown(self):
        session = self.session()
        self.notify(session, "Message")
        self.assertTrue(self.notify(session, "Message"))  # twice in one session
        session.close_all()
        session = self.session()
        self.now = self.module.REPEATS
        self.assertTrue(self.notify(session, "Message"))

    def test_an_update_of_a_notification_is_shown(self):
        session = self.session()
        self.notify(session, "50 %")
        session.close_all()
        session = self.session()
        number = self.notify(session, "10 %")
        self.assertEqual(self.notify(session, "50 %", replaces=number), number)
        self.assertEqual(self.desktop.shown, {number: "50 %"})

    def test_empty_ones_are_not_shown(self):
        self.assertEqual(self.notify(self.session(), ""), 0)

    def test_the_file_is_short_and_has_no_texts(self):
        session = self.session()
        for number in range(self.module.REMEMBERED + 5):
            self.notify(session, f"secret {number}")
        session.save()
        lines = self.path.read_text().splitlines()
        self.assertEqual(len(lines), self.module.REMEMBERED)
        self.assertRegex(lines[0], "^[0-9a-f]{64}$")

    def test_a_damaged_file_and_a_closed_desktop(self):
        self.path.parent.mkdir()
        self.path.write_bytes(b"\xff\x00")
        session = self.session()
        self.assertTrue(self.notify(session, "one"))
        self.desktop.CloseNotification = mock.Mock(side_effect=OSError)
        session.close_all()
        self.assertTrue(self.path.read_text())


class ScriptTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "notification_manager.py"

    def run_script(self):
        return subprocess.run([sys.executable, SCRIPT, self.file], capture_output=True,
                              text=True, check=False)

    def test_waydroid_uses_the_class(self):
        self.file.write_text(WAYDROID)
        self.assertEqual(self.run_script().returncode, 0)
        waydroid, args = load(self.file), mock.Mock(desktop=Desktop())
        module = load(MODULE)
        with mock.patch.dict(sys.modules, waydroid_notifications=module), \
                mock.patch.object(sys, "path", list(sys.path)), \
                mock.patch.object(module, "save_later"), \
                mock.patch.dict("os.environ", XDG_STATE_HOME=str(self.file.parent)):
            waydroid.start(args, None)
            args.notify("one")
            self.assertEqual(args.desktop.shown, {1: "one"})
            waydroid.stop(args)
        self.assertEqual(args.desktop.shown, {})

    def test_stops_if_waydroid_changes(self):
        self.file.write_text(WAYDROID.replace("pending_tokens", "tokens"))
        result = self.run_script()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("has changed", result.stderr)
        self.assertNotIn("MedleyOS", self.file.read_text())


if __name__ == "__main__":
    unittest.main()
