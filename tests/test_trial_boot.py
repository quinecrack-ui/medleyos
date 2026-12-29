import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from helpers import ROOT, load

trial = load(ROOT / "files/system/usr/libexec/medleyos-trial-boot")

OLD, NEW = "a" * 64 + ".0", "b" * 64 + ".0"


class TrialTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.env = {}
        self.menu = {0: NEW, 1: OLD}
        self.commands = []
        for name, value in {
                "ENV": self.root / "medleyos.env", "CUSTOM": self.root / "custom.cfg",
                "GRUB": self.root, "RUN": self.root / "run", "BOOTED": self.root / "booted",
                "WAIT": 0, "read_env": lambda: dict(self.env), "write_env": self.env.update,
                "menu": lambda: self.menu, "boot_labels": mock.MagicMock()}.items():
            patch = mock.patch.object(trial, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        patch = mock.patch.object(trial.subprocess, "run",
                                  lambda command, **_: self.commands.append(command))
        patch.start()
        self.addCleanup(patch.stop)
        trial.ENV.touch()

    def booted(self, version):
        trial.BOOTED.write_text(version, encoding="utf-8")
        patch = mock.patch.object(trial, "booted_version", lambda: version)
        patch.start()
        self.addCleanup(patch.stop)

    def test_a_new_version_is_tried_with_the_one_in_use_as_fallback(self):
        self.booted(OLD)
        trial.arm()
        self.assertEqual(self.env, {"trial": "new", "fallback": 1})

    def test_a_restart_without_changes_is_not_a_trial(self):
        self.menu = {0: OLD, 1: NEW}
        self.booted(OLD)
        trial.arm()
        self.assertEqual(self.env, {})

    def test_no_trial_without_a_version_to_go_back_to(self):
        self.menu = {0: NEW}
        self.booted(OLD)
        trial.arm()
        self.assertEqual(self.env, {})

    def test_a_restart_during_the_trial_still_goes_back(self):
        self.env.update(trial="started", fallback="1")
        self.booted(NEW)
        trial.arm()
        self.assertEqual(self.env, {"trial": "started", "fallback": "1"})

    def test_going_back_makes_the_old_version_the_default(self):
        self.env.update(trial="started", fallback="1")
        self.booted(OLD)
        trial.check()
        self.assertEqual(self.commands, [["ostree", "admin", "set-default", "1"]])
        self.assertEqual(self.env["trial"], "")

    def test_without_an_answer_it_restarts(self):
        self.env.update(trial="started", fallback="1")
        self.booted(NEW)
        trial.check()
        self.assertEqual(self.commands, [["systemctl", "reboot"]])
        self.assertEqual(self.env["trial"], "started")

    def test_keep_ends_the_trial(self):
        self.env.update(trial="started", fallback="1")
        self.booted(NEW)
        trial.RUN.mkdir()
        (trial.RUN / "keep").touch()
        with mock.patch.object(trial, "WAIT", 60):
            trial.check()
        self.assertEqual(self.env["trial"], "")
        self.assertNotIn(["systemctl", "reboot"], self.commands)

    def test_answering_from_a_terminal_closes_the_question(self):
        trial.RUN.mkdir()
        window = mock.Mock()

        def wait(_seconds):
            trial.RUN.rmdir()
            raise subprocess.TimeoutExpired("kdialog", 2)

        window.wait.side_effect = wait
        with mock.patch.object(trial.subprocess, "Popen", return_value=window):
            trial.ask()
        window.terminate.assert_called_once()

    def test_the_buttons_answer(self):
        for code, name in ((0, "keep"), (1, "back")):
            trial.RUN.mkdir()
            with mock.patch.object(trial.subprocess, "Popen") as window:
                window.return_value.wait.return_value = code
                trial.ask()
            self.assertEqual([p.name for p in trial.RUN.iterdir()], [name])
            shutil.rmtree(trial.RUN)

    def test_positions_come_from_the_title(self):
        entries = [f"title MedleyOS v2.1 (Versión anterior) (ostree:1)\noptions ostree={OLD}\n",
                   f"title MedleyOS (ostree:0)\noptions ostree={NEW}\n", "title Other\n"]
        with mock.patch.object(trial, "deployment", lambda text: text.split("ostree=")[1].strip()):
            self.assertEqual(trial.positions(entries), {0: NEW, 1: OLD})


class StepTest(unittest.TestCase):
    def test_removing_the_step_keeps_the_rest(self):
        self.assertEqual(trial.without_step("set a=1\n" + trial.STEP + "set b=1\n"),
                         "set a=1\nset b=1\n")

    @unittest.skipUnless(shutil.which("grub-script-check"), "needs grub-script-check")
    def test_the_step_is_valid(self):
        subprocess.run(["grub-script-check"], input=trial.STEP, text=True, check=True)


if __name__ == "__main__":
    unittest.main()
