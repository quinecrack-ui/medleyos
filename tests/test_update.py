"""Logic of medleyos-update: the state and going back to another version."""

import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from helpers import BIN, load

update = load(BIN / "medleyos-update")
IMAGE = "ostree-image-signed:docker://ghcr.io/x/medleyos:latest"


def deployment(name, digest, **more):
    return {"id": name, "container-image-reference-digest": digest, "timestamp": 1_800_000_000,
            "container-image-reference": IMAGE, "booted": False, "staged": False, **more}


NEW = deployment("new.0", "sha256:new", booted=True)
OLD = deployment("old.0", "sha256:old")
STAGED = deployment("staged.0", "sha256:staged", staged=True)


class StateTest(unittest.TestCase):
    def state(self, listed, newest=None):
        with mock.patch.object(update, "installing", return_value=False), \
                mock.patch.object(update, "newest_digests", return_value={newest}), \
                mock.patch.object(update, "newest_image", return_value=("2026-12-28", "2.9")):
            return update.find_state(newest is not None, listed)

    def test_states(self):
        self.assertEqual(self.state([NEW, OLD])[0], "unknown")
        self.assertEqual(self.state([STAGED, NEW, OLD])[0], "ready")
        self.assertEqual(self.state([OLD, NEW])[0], "switched")
        self.assertEqual(self.state([OLD, NEW], "sha256:new")[0], "switched")
        self.assertEqual(self.state([NEW, OLD], "sha256:new")[0], "current")

    def test_downloaded_old_version_is_not_an_update(self):
        self.assertEqual(self.state([{**STAGED, "timestamp": 5}, NEW, OLD])[0], "switched")

    def test_new_kernel_arguments_are_not_another_version(self):
        self.assertEqual(self.state([{**NEW, "id": "new.1", "booted": False}, NEW])[0], "unknown")

    def test_update_that_the_user_went_back_from(self):
        listed = [{**OLD, "booted": True}, {**NEW, "booted": False}]
        self.assertEqual(self.state(listed, "sha256:new"), ("available", "2026-12-28", True, "2.9"))
        self.assertEqual(self.state(listed, "sha256:other"), ("available", "2026-12-28", False, "2.9"))


class NewerTest(unittest.TestCase):
    RUNNING_OLD = {**OLD, "booted": True, "timestamp": 1_700_000_000}
    NEWER = {**NEW, "booted": False}

    def newer(self, *listed):
        _, newer, default = update.newer_version(list(listed))
        return newer and newer["name"], default

    def test_nothing_in_a_normal_system(self):
        self.assertEqual(self.newer(NEW, {**OLD, "timestamp": 5}), (None, "current"))
        self.assertEqual(self.newer(NEW), (None, "current"))

    def test_older_version_from_the_boot_menu_or_by_default(self):
        self.assertEqual(self.newer(self.NEWER, self.RUNNING_OLD), ("new.0", "newer"))
        self.assertEqual(self.newer(self.RUNNING_OLD, self.NEWER), ("new.0", "current"))

    def test_update_waiting_for_a_restart(self):
        self.assertEqual(self.newer({**STAGED, "timestamp": 1_900_000_000}, NEW, OLD)[0], None)
        self.assertEqual(self.newer({**STAGED, "timestamp": 1_900_000_000},
                                    self.RUNNING_OLD, self.NEWER)[0], None)

    def test_new_kernel_arguments_are_not_another_version(self):
        changed = {**NEW, "id": "new.1", "booted": False, "timestamp": 1_900_000_000}
        self.assertEqual(self.newer(changed, NEW), (None, "current"))


class InstallingTest(unittest.TestCase):
    def installing(self, unit, transaction):
        with mock.patch.object(update.subprocess, "run",
                               return_value=subprocess.CompletedProcess([], 0 if unit else 3)), \
                mock.patch.object(update, "rpm_ostree_status",
                                  return_value={"deployments": [], "transaction": transaction}):
            return update.installing()

    def test_unit_or_rpm_ostree(self):
        self.assertTrue(self.installing(True, None))
        self.assertTrue(self.installing(False, ["upgrade", ":1.5", "/a"]))
        for nothing in (None, [], ["", "", ""]):
            self.assertFalse(self.installing(False, nothing))

    def test_output_does_not_depend_on_the_page(self):
        for terminal in (True, False):
            with mock.patch.object(update, "record_versions"), \
                    mock.patch.object(update.sys, "stdout", mock.Mock(isatty=lambda: terminal)), \
                    mock.patch.object(update.subprocess, "run",
                                      return_value=subprocess.CompletedProcess([], 0)) as run:
                self.assertTrue(update.run_unit(["true"]))
            self.assertEqual("--pipe" in run.call_args[0][0], terminal)


class VersionsTest(unittest.TestCase):
    def test_list(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            update.print_versions(update.kept_versions([STAGED, NEW, OLD]), machine=True)
        self.assertEqual(output.getvalue().splitlines(), [
            "version=staged.0|1800000000|next|",
            "version=new.0|1800000000|booted|",
            "version=old.0|1800000000||",
        ])

    def test_same_image_is_listed_once(self):
        listed = [{**NEW, "id": "new.1", "booted": False}, {**NEW, "base-timestamp": 5}]
        self.assertEqual(update.kept_versions(listed),
                         [{"name": "new.0", "time": 5, "booted": True, "next": True, "number": ""}])


class PastVersionsTest(unittest.TestCase):
    GONE = "sha256:" + "a" * 64
    BOOTED = deployment("b.0", "sha256:" + "b" * 64, booted=True)

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        for name, value in (("RECORD", Path(folder.name) / "medleyos/versions.json"),
                            ("RPM_OSTREE_HISTORY", Path(folder.name) / "history")):
            patch = mock.patch.object(update, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    def record(self, *listed):
        with mock.patch.object(update, "deployments", return_value=list(listed)):
            update.record_versions()

    def test_version_that_left_the_disk(self):
        gone = deployment("a.0", self.GONE, timestamp=5)
        self.record(self.BOOTED, gone)
        self.record(self.BOOTED)
        versions = update.all_versions([self.BOOTED])
        self.assertEqual([v["name"] for v in versions], ["b.0", self.GONE])
        self.assertEqual(versions[1]["time"], 5)
        self.assertEqual(update.choose_version([self.BOOTED], self.GONE), self.GONE)
        # On the disk again: it is not downloaded nor listed twice.
        self.assertEqual(len(update.all_versions([self.BOOTED, gone])), 2)
        self.assertEqual(update.choose_version([self.BOOTED, gone], self.GONE), 1)

    def test_other_edition_is_not_offered(self):
        self.record(self.BOOTED, deployment("a.0", self.GONE, **{
            "container-image-reference": IMAGE.replace("medleyos", "medleyos-nvidia")}))
        self.assertEqual(len(update.all_versions([self.BOOTED])), 1)

    def test_broken_record(self):
        update.RECORD.parent.mkdir()
        update.RECORD.write_text("{", encoding="utf-8")
        self.assertEqual(len(update.all_versions([self.BOOTED])), 1)
        self.record(self.BOOTED)
        self.assertEqual(len(json.loads(update.RECORD.read_text())["versions"]), 1)

    def test_repository(self):
        for reference in (IMAGE, "ostree-unverified-registry:ghcr.io/x/medleyos@sha256:12",
                          "ostree-image-signed:docker://ghcr.io/x/medleyos"):
            self.assertEqual(update.repository({"container-image-reference": reference}),
                             "ghcr.io/x/medleyos")


class RollbackTest(unittest.TestCase):
    def rollback(self, listed, name, code=0):
        """Returns the command that was run, or None."""
        with mock.patch.object(update, "become_root"), \
                mock.patch.object(update, "installing", return_value=False), \
                mock.patch.object(update, "deployments", return_value=listed), \
                mock.patch.object(update, "record_versions"), \
                mock.patch.object(update.subprocess, "run",
                                  return_value=subprocess.CompletedProcess([], code)) as run, \
                contextlib.redirect_stdout(io.StringIO()):
            update.rollback(name)
        return run.call_args[0][0] if run.called else None

    def test_position_of_the_version(self):
        command = ["ostree", "admin", "set-default"]
        self.assertEqual(self.rollback([STAGED, NEW, OLD], "old.0"), command + ["2"])
        self.assertEqual(self.rollback([STAGED, NEW, OLD], "new.0"), command + ["1"])
        self.assertEqual(self.rollback([NEW, OLD], ""), command + ["1"])
        self.assertIsNone(self.rollback([NEW, OLD], "new.0"))

    def test_download(self):
        gone = "sha256:" + "a" * 64
        past = [{"digest": gone, "time": 5, "repository": "ghcr.io/x/medleyos"}]
        with mock.patch.object(update, "past_versions", return_value=past):
            command = self.rollback([NEW, OLD], gone)
            self.assertEqual(command[-3:], ["rpm-ostree", "deploy", gone])
            with self.assertRaises(SystemExit):
                self.rollback([NEW, OLD], gone, code=1)

    def test_errors(self):
        for listed, name, code in (([NEW, OLD], "gone.0", 0), ([NEW], "", 0),
                                   ([NEW, {**NEW, "id": "new.1", "booted": False}], "", 0),
                                   ([NEW, OLD], "old.0", 1)):
            with self.subTest(name=name, code=code), self.assertRaises(SystemExit):
                self.rollback(listed, name, code)


if __name__ == "__main__":
    unittest.main()
