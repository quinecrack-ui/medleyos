"""What the Remote Access page needs from medleyos-remote, and the groups of
the pages in System Settings."""

import contextlib
import io
import json
import os
import re
import subprocess
import sys
import unittest
from unittest import mock

from helpers import BIN, ROOT, load

remote = load(BIN / "medleyos-remote")
SYSTEM = ROOT / "files/system/usr/share"


def output(function, *arguments, **options):
    text = io.StringIO()
    with contextlib.redirect_stdout(text):
        function(*arguments, **options)
    return text.getvalue().splitlines()


class RemoteTest(unittest.TestCase):
    def test_status_for_the_page(self):
        done = subprocess.CompletedProcess([], 0, "100.64.0.7\n", "")
        with mock.patch.object(remote, "run", return_value=done):
            with mock.patch.object(remote, "read_state", return_value=None):
                self.assertEqual(output(remote.show_status, machine=True), ["enabled=no", "user=", "address="])
            with mock.patch.object(remote, "read_state", return_value={"user": "ana"}):
                self.assertEqual(output(remote.show_status, machine=True),
                                 ["enabled=yes", "user=ana", "address=100.64.0.7"])

    def tailscale(self, code):
        script = ("import sys; print('To authenticate, visit:\\n\\n\\thttps://login.tailscale.com/a/1f', "
                  f"file=sys.stderr); sys.exit({code})")
        start = subprocess.Popen
        return mock.patch.object(remote.subprocess, "Popen",
                                 lambda command, **options: start([sys.executable, "-c", script], **options))

    def test_link_to_sign_in(self):
        with self.tailscale(0):
            self.assertIn("link=https://login.tailscale.com/a/1f", output(remote.connect, True))
            self.assertIn("\thttps://login.tailscale.com/a/1f", output(remote.connect, False))
        with self.tailscale(1), self.assertRaises(SystemExit), contextlib.redirect_stdout(io.StringIO()):
            remote.connect(True)

    def test_user_who_asks(self):
        user = mock.Mock(pw_uid=1000)
        user.pw_name = "ana"
        with (mock.patch.object(remote.pwd, "getpwuid", return_value=user),
              mock.patch.object(remote.pwd, "getpwnam", return_value=user),
              mock.patch.object(remote.Path, "exists", return_value=True)):
            for variables in ({"PKEXEC_UID": "1000"}, {"SUDO_USER": "ana"}):
                with mock.patch.dict(os.environ, variables, clear=True):
                    self.assertEqual(remote.caller(), "ana")


class SettingsGroupsTest(unittest.TestCase):
    def test_every_page_is_in_a_group(self):
        groups = {re.search(r"^X-KDE-System-Settings-Category=(.+)$", path.read_text(encoding="utf-8"), re.M)[1]
                  for path in (SYSTEM / "systemsettings/categories").glob("*.desktop")}
        used = {}
        for path in (ROOT / "files/src").glob("kcm_medleyos_*/kcm_medleyos_*.json"):
            page = json.loads(path.read_text(encoding="utf-8"))
            used.setdefault(page["X-KDE-System-Settings-Parent-Category"], []).append(page["X-KDE-Weight"])
        self.assertEqual(set(used), groups)
        for weights in used.values():
            self.assertEqual(len(weights), len(set(weights)))

    def test_pages_of_the_summary_exist(self):
        text = (ROOT / "files/src/kcm_medleyos_summary/ui/main.qml").read_text(encoding="utf-8")
        for name in set(re.findall(r'"(kcm_medleyos_\w+)"', text)):
            self.assertTrue((ROOT / "files/src" / name).is_dir(), name)
        for name in set(re.findall(r'iconName: "([^"]+)"', text)):
            self.assertTrue((SYSTEM / f"icons/hicolor/scalable/apps/{name}.svg").is_file(), name)


class OriginTest(unittest.TestCase):
    def test_menu_and_dock_use_the_same_names(self):
        # The names that medleyos-open and Waydroid give to their menu entries.
        menu = (ROOT / "files/src/plasmoid_medleyos_menu/package/contents/code/origin.js").read_text(encoding="utf-8")
        dock = (ROOT / "files/scripts/mosaic/dock-marks.patch").read_text(encoding="utf-8")
        for text in (menu, dock):
            self.assertIn("medleyos-windows-", text)
            self.assertIn(r"waydroid\.", text)
            for color in ("#3b82c4", "#e5a83b"):
                self.assertIn(color, text)


if __name__ == "__main__":
    unittest.main()
