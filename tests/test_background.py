"""Tests of the commands that keep services from doing the same work on every boot."""

import subprocess
import tempfile
import unittest
from pathlib import Path

from helpers import ROOT

LIBEXEC = ROOT / "files/system/usr/libexec"

# What BlueBuild's default-flatpaks module writes.
CONFIG = """\
- notify: true
  scope: system
  repo:
    url: https://dl.flathub.org/repo/flathub.flatpakrepo
    name: flathub
    title: Flathub
  install:
  - org.mozilla.firefox
  - com.valvesoftware.Steam
"""


class FolderTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)


class FlatpaksMissingTest(FolderTest):
    def run_command(self, config=CONFIG):
        path = self.folder / "configuration.yaml"
        path.write_text(config)
        return subprocess.run(
            [LIBEXEC / "medleyos-flatpaks-missing", path, self.folder / "app"],
            capture_output=True, text=True, check=False)

    def install(self, app):
        (self.folder / "app" / app / "current/active").mkdir(parents=True)

    def test_new_system(self):
        result = self.run_command()
        self.assertEqual((result.returncode, result.stdout),
                         (0, "org.mozilla.firefox is not installed\n"))

    def test_one_removed(self):
        self.install("org.mozilla.firefox")
        result = self.run_command()
        self.assertEqual((result.returncode, result.stdout),
                         (0, "com.valvesoftware.Steam is not installed\n"))

    def test_all_installed(self):
        self.install("org.mozilla.firefox")
        self.install("com.valvesoftware.Steam")
        self.assertEqual(self.run_command().returncode, 1)

    def test_second_list(self):
        self.install("org.mozilla.firefox")
        self.install("com.valvesoftware.Steam")
        more = "- install:\n  - org.example.Other\n  scope: system\n"
        self.assertIn("org.example.Other", self.run_command(CONFIG + more).stdout)

    def test_unknown_file_runs_the_service(self):
        self.assertEqual(self.run_command("something: else\n").returncode, 0)
        result = subprocess.run([LIBEXEC / "medleyos-flatpaks-missing", self.folder / "none"],
                                capture_output=True, check=False)
        self.assertEqual(result.returncode, 0)


class OncePerVersionTest(FolderTest):
    def setUp(self):
        super().setUp()
        self.link = self.folder / "sysroot/ostree/boot.1/default/kernel/0"
        self.link.parent.mkdir(parents=True)
        self.boot("aaa.0")

    def boot(self, version):
        deployment = self.folder / "sysroot/ostree/deploy" / version
        deployment.mkdir(parents=True, exist_ok=True)
        self.link.unlink(missing_ok=True)
        self.link.symlink_to(deployment)
        (self.folder / "cmdline").write_text("rw ostree=/ostree/boot.1/default/kernel/0 quiet\n")

    def run_command(self, *arguments):
        return subprocess.run(
            [LIBEXEC / "medleyos-once-per-version", *arguments],
            env={"PATH": "/usr/bin:/bin", "MEDLEYOS_CMDLINE": str(self.folder / "cmdline"),
                 "MEDLEYOS_SYSROOT": str(self.folder / "sysroot"),
                 "MEDLEYOS_STATE": str(self.folder / "state")},
            capture_output=True, check=False).returncode

    def test_runs_once_in_each_version(self):
        self.assertEqual(self.run_command("check", "man"), 0)
        self.assertEqual(self.run_command("done", "man"), 0)
        self.assertEqual(self.run_command("check", "man"), 1)
        self.assertEqual(self.run_command("check", "other"), 0)
        self.boot("bbb.0")
        self.assertEqual(self.run_command("check", "man"), 0)

    def test_unknown_version_always_runs(self):
        (self.folder / "cmdline").write_text("quiet\n")
        self.assertEqual(self.run_command("done", "man"), 0)
        self.assertEqual(self.run_command("check", "man"), 0)

    def test_wrong_arguments(self):
        self.assertEqual(self.run_command("check"), 2)
        self.assertEqual(self.run_command("other", "man"), 2)


if __name__ == "__main__":
    unittest.main()
