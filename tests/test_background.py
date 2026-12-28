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



class LibraryCacheTest(FolderTest):
    def setUp(self):
        super().setUp()
        self.deployment = self.folder / "ostree/deploy/default/deploy/aaa.0"
        for etc in ("usr/etc", "etc"):
            (self.folder / etc / "ld.so.conf.d").mkdir(parents=True)
            (self.folder / etc / "ld.so.conf").write_text("include ld.so.conf.d/*.conf\n")
        (self.folder / "usr/etc/ld.so.cache").write_text("new")
        (self.folder / "etc/ld.so.cache").write_text("old")
        (self.folder / "proc").mkdir()
        (self.folder / "proc/cmdline").write_text("rw ostree=/ostree/boot.1/default/kernel/0\n")
        link = self.folder / "sysroot/ostree/boot.1/default/kernel/0"
        link.parent.mkdir(parents=True)
        self.deployment.mkdir(parents=True)
        link.symlink_to(self.deployment)
        self.origin = self.deployment.with_name("aaa.0.origin")
        self.origin.write_text("[origin]\ncontainer-image-reference=example\n")

    def run_command(self):
        """The list of libraries afterwards, and whether ldconfig ran."""
        ldconfig = self.folder / "ldconfig"
        ldconfig.write_text('#!/bin/sh\necho made >"$MEDLEYOS_ROOT/etc/ld.so.cache"\necho RAN "$@"\n')
        ldconfig.chmod(0o755)
        result = subprocess.run(
            [LIBEXEC / "medleyos-library-cache"],
            env={"PATH": "/usr/bin:/bin", "MEDLEYOS_ROOT": str(self.folder),
                 "MEDLEYOS_LDCONFIG": str(ldconfig)},
            capture_output=True, text=True, check=True)
        return (self.folder / "etc/ld.so.cache").read_text().strip(), "RAN -X\n" in result.stdout

    def add_extension(self, name="anticheat.raw", content="one"):
        path = self.folder / "var/lib/extensions" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)

    def test_copies_the_list_of_the_image(self):
        self.assertEqual(self.run_command(), ("new", False))
        self.assertEqual(self.run_command(), ("new", False))
        self.assertEqual(sorted(p.name for p in (self.folder / "etc").iterdir()),
                         ["ld.so.cache", "ld.so.conf", "ld.so.conf.d"])

    def test_missing_list(self):
        (self.folder / "etc/ld.so.cache").unlink()
        self.assertEqual(self.run_command(), ("new", False))

    def check_runs_once(self):
        self.assertEqual(self.run_command(), ("made", True))
        self.assertEqual(self.run_command(), ("made", False))

    def test_added_packages(self):
        self.origin.write_text("[origin]\n[packages]\nrequested=htop;\n")
        self.check_runs_once()

    def test_other_folders(self):
        (self.folder / "etc/ld.so.conf.d/own.conf").write_text("/opt/lib\n")
        self.check_runs_once()
        (self.folder / "etc/ld.so.conf.d/own.conf").write_text("/opt/lib2\n")
        self.check_runs_once()

    def test_extension(self):
        self.add_extension()
        self.check_runs_once()
        self.add_extension(content="other")
        self.check_runs_once()
        (self.folder / "var/lib/extensions/anticheat.raw").unlink()
        self.assertEqual(self.run_command(), ("new", False))

    def test_extension_that_starts_working(self):
        self.add_extension()
        self.check_runs_once()
        merged = self.folder / "usr/.systemd-sysext/extensions"
        merged.parent.mkdir()
        merged.write_text("anticheat\n")
        self.check_runs_once()

    def test_extension_in_another_version(self):
        self.add_extension()
        self.check_runs_once()
        link = self.folder / "sysroot/ostree/boot.1/default/kernel/0"
        link.unlink()
        other = self.deployment.with_name("bbb.0")
        other.mkdir()
        other.with_name("bbb.0.origin").write_text("[origin]\n")
        link.symlink_to(other)
        self.check_runs_once()

    def test_list_changed_by_something_else(self):
        self.add_extension()
        self.check_runs_once()
        (self.folder / "etc/ld.so.cache").write_text("damaged")
        self.check_runs_once()

    def check_always_runs(self):
        self.assertEqual(self.run_command(), ("made", True))
        self.assertEqual(self.run_command(), ("made", True))

    def test_extension_in_a_folder(self):
        (self.folder / "var/lib/extensions/one").mkdir(parents=True)
        self.check_always_runs()

    def test_unlocked_system(self):
        self.origin.write_text("[origin]\nunlocked=hotfix\n")
        self.check_always_runs()

    def test_unknown_system(self):
        (self.folder / "proc/cmdline").write_text("quiet\n")
        self.check_always_runs()

    def test_no_list_in_the_image(self):
        (self.folder / "usr/etc/ld.so.cache").unlink()
        self.check_runs_once()


if __name__ == "__main__":
    unittest.main()
