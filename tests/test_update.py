"""Logic of medleyos-update: the state and going back to another version."""

import contextlib
import io
import subprocess
import unittest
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
                mock.patch.object(update, "build_date", return_value="2026-12-28"):
            return update.find_state(newest is not None, listed)

    def test_states(self):
        self.assertEqual(self.state([NEW, OLD])[0], "unknown")
        self.assertEqual(self.state([STAGED, NEW, OLD])[0], "ready")
        self.assertEqual(self.state([OLD, NEW])[0], "switched")
        self.assertEqual(self.state([OLD, NEW], "sha256:new")[0], "switched")
        self.assertEqual(self.state([NEW, OLD], "sha256:new")[0], "current")

    def test_new_kernel_arguments_are_not_another_version(self):
        self.assertEqual(self.state([{**NEW, "id": "new.1", "booted": False}, NEW])[0], "unknown")

    def test_update_that_the_user_went_back_from(self):
        listed = [{**OLD, "booted": True}, {**NEW, "booted": False}]
        self.assertEqual(self.state(listed, "sha256:new"), ("available", "2026-12-28", True))
        self.assertEqual(self.state(listed, "sha256:other"), ("available", "2026-12-28", False))


class VersionsTest(unittest.TestCase):
    def test_list(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            update.print_versions(update.kept_versions([STAGED, NEW, OLD]), machine=True)
        self.assertEqual(output.getvalue().splitlines(), [
            "version=staged.0|1800000000|next",
            "version=new.0|1800000000|booted",
            "version=old.0|1800000000|",
        ])

    def test_same_image_is_listed_once(self):
        listed = [{**NEW, "id": "new.1", "booted": False}, {**NEW, "base-timestamp": 5}]
        self.assertEqual(update.kept_versions(listed),
                         [{"name": "new.0", "time": 5, "booted": True, "next": True}])


class RollbackTest(unittest.TestCase):
    def rollback(self, listed, name, code=0):
        """Returns the command that was run, or None."""
        with mock.patch.object(update, "become_root"), \
                mock.patch.object(update, "installing", return_value=False), \
                mock.patch.object(update, "deployments", return_value=listed), \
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

    def test_errors(self):
        for listed, name, code in (([NEW, OLD], "gone.0", 0), ([NEW], "", 0),
                                   ([NEW, {**NEW, "id": "new.1", "booted": False}], "", 0),
                                   ([NEW, OLD], "old.0", 1)):
            with self.subTest(name=name, code=code), self.assertRaises(SystemExit):
                self.rollback(listed, name, code)


if __name__ == "__main__":
    unittest.main()
