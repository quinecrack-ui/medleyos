"""When medleyos-version-icon shows the icon next to the clock."""

import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from helpers import ROOT, load

icon = load(ROOT / "files/system/usr/libexec/medleyos-version-icon")


class VersionIconTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        patch = mock.patch.object(icon, "KEPT", Path(folder.name) / "medleyos/version-to-keep")
        patch.start()
        self.addCleanup(patch.stop)

    def keep(self, name):
        with mock.patch.object(icon.sys, "argv", ["medleyos-version-icon", "keep", name]), \
                mock.patch.object(icon, "set_icon") as set_icon:
            icon.main()
        set_icon.assert_called_once_with(False)

    def test_name_of_the_newer_version(self):
        for output, name in (("current=a.0|5\nnewer=b.0|9\ndefault=newer\n", "b.0"),
                             ("current=a.0|5\nnewer=\ndefault=current\n", "")):
            with mock.patch.object(icon.subprocess, "run", return_value=subprocess.CompletedProcess(
                    [], 0, output, "")):
                self.assertEqual(icon.newer(), name)

    def test_answer_is_remembered_until_the_newest_version_runs(self):
        self.assertTrue(icon.wanted("b.0"))
        self.keep("b.0")
        self.assertFalse(icon.wanted("b.0"))
        self.assertTrue(icon.wanted("c.0"))
        self.assertFalse(icon.wanted(""))
        self.assertTrue(icon.wanted("b.0"))


if __name__ == "__main__":
    unittest.main()
