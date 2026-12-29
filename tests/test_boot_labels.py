import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from helpers import BIN, load

labels = load(BIN / "medleyos-boot-labels")

OLD, NEW, LAYERED = "a" * 64, "b" * 64, "c" * 64
DATES = {OLD: "2026-12-26 10:00:00 +0000", NEW: "2026-12-28 10:00:00 +0000",
         LAYERED: "2026-12-30 10:00:00 +0000"}
ENTRY = ("title MedleyOS 45.1 (ostree:{number})\nversion {version}\n"
         "options quiet ostree=/ostree/boot.1/medley/{kernel}/0 rw\n"
         "linux /ostree/medley-{kernel}/vmlinuz\ninitrd /ostree/medley-{kernel}/initramfs.img\n")


def ostree_show(_root, *arguments):
    commit = arguments[-1]
    if len(arguments) == 2:  # --print-metadata-key
        layered = commit == LAYERED
        return subprocess.CompletedProcess([], 0 if layered else 1, "true\n" if layered else "", "")
    parent = f"Parent:  {OLD}\n" if commit == LAYERED else ""
    date = f"Date:  {DATES[commit]}\n" if commit in DATES else ""
    return subprocess.CompletedProcess([], 0, f"commit {commit}\n{parent}{date}\n    v45.1\n", "")


class BootLabelsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.entries = self.root / "boot/loader.1/entries"
        self.entries.mkdir(parents=True)
        (self.root / "boot/loader").symlink_to("loader.1")
        (self.root / "etc").mkdir()
        self.language("es_ES.UTF-8")
        patch = mock.patch.object(labels, "ostree_show", ostree_show)
        patch.start()
        self.addCleanup(patch.stop)

    def language(self, value):
        (self.root / "etc/locale.conf").write_text(f'LANG="{value}"\n', encoding="utf-8")

    def menu(self, *commits):
        """Writes the menu as OSTree does, with the first commit as ostree:0."""
        for number, commit in enumerate(commits):
            kernel = str(number) * 64
            deployment = self.root / f"ostree/deploy/medley/deploy/{commit}.0"
            deployment.mkdir(parents=True, exist_ok=True)
            link = self.root / f"ostree/boot.1/medley/{kernel}/0"
            link.parent.mkdir(parents=True, exist_ok=True)
            link.unlink(missing_ok=True)
            link.symlink_to(f"../../../deploy/medley/deploy/{commit}.0")
            version = len(commits) - number
            (self.entries / f"ostree-{version}-medley.conf").write_text(
                ENTRY.format(number=number, version=version, kernel=kernel), encoding="utf-8")

    def titles(self):
        files = sorted(self.entries.iterdir(), reverse=True)
        return [f.read_text(encoding="utf-8").splitlines()[0] for f in files]

    def test_marks_the_older_version(self):
        self.menu(NEW, OLD)
        labels.update(self.root)
        self.assertEqual(self.titles(), ["title MedleyOS 45.1 (ostree:0)",
                                         "title MedleyOS 45.1 (Versión anterior) (ostree:1)"])

    def test_follows_the_older_version_after_going_back(self):
        self.menu(OLD, NEW)
        labels.update(self.root)
        self.assertEqual(self.titles(), ["title MedleyOS 45.1 (Versión anterior) (ostree:0)",
                                         "title MedleyOS 45.1 (ostree:1)"])

    def test_corrects_a_label_when_only_the_links_change(self):
        self.menu(NEW, OLD)
        labels.update(self.root)
        written = [f.read_bytes() for f in sorted(self.entries.iterdir())]
        self.menu(OLD, NEW)
        for file, content in zip(sorted(self.entries.iterdir()), written):
            file.write_bytes(content)
        labels.update(self.root)
        self.assertEqual(self.titles(), ["title MedleyOS 45.1 (Versión anterior) (ostree:0)",
                                         "title MedleyOS 45.1 (ostree:1)"])

    def test_adds_the_number_of_the_versions_published_without_it(self):
        self.menu(NEW, OLD)
        for path in self.entries.iterdir():
            path.write_text(path.read_text(encoding="utf-8").replace("MedleyOS 45.1", "MedleyOS"),
                            encoding="utf-8")
        with mock.patch.dict(DATES, {OLD: "2026-12-26 18:50:00 +0000"}):
            labels.update(self.root)
            labels.update(self.root)
        self.assertEqual(self.titles(), ["title MedleyOS (ostree:0)",
                                         "title MedleyOS v2.4 (Versión anterior) (ostree:1)"])

    def test_language_of_the_system(self):
        self.menu(NEW, OLD)
        labels.update(self.root)
        for language in ("en_US.UTF-8", "fr_FR.UTF-8", "C.UTF-8"):
            self.language(language)
            labels.update(self.root)
            self.assertEqual(self.titles()[1], "title MedleyOS 45.1 (Previous version) (ostree:1)")
        (self.root / "etc/locale.conf").unlink()
        labels.update(self.root)
        self.assertEqual(self.titles()[1], "title MedleyOS 45.1 (Previous version) (ostree:1)")

    def test_same_image_or_only_one_version_has_no_label(self):
        # The same image twice (kernel arguments), and with added packages.
        for commits in ((NEW,), (NEW, NEW), (LAYERED, OLD)):
            self.menu(*commits)
            labels.update(self.root)
            self.assertNotIn("Versión", "".join(self.titles()))

    def test_changes_only_the_title(self):
        self.menu(NEW, OLD)
        file = self.entries / "ostree-1-medley.conf"
        before = file.read_text(encoding="utf-8").splitlines()[1:]
        labels.update(self.root)
        self.assertEqual(file.read_text(encoding="utf-8").splitlines()[1:], before)

    def test_leaves_the_menu_alone_if_something_is_unknown(self):
        self.menu(NEW, "d" * 64)  # its date is unknown
        before = self.titles()
        with self.assertRaises(ValueError):
            labels.update(self.root)
        self.assertEqual(self.titles(), before)

    def test_makes_boot_writable_only_to_change_something(self):
        self.menu(NEW, OLD)
        with mock.patch.object(labels, "make_writable") as make_writable:
            labels.update(self.root)
            labels.update(self.root)
        make_writable.assert_called_once_with(self.root / "boot")

    def test_a_failed_write_keeps_the_entry(self):
        self.menu(NEW, OLD)
        before = self.titles()
        for function in ("fsync", "replace"):
            with mock.patch.object(labels.os, function, side_effect=OSError("disk full")):
                with self.assertRaises(OSError):
                    labels.update(self.root)
            self.assertEqual(self.titles(), before)


if __name__ == "__main__":
    unittest.main()
