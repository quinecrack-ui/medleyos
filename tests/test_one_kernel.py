"""Tests of files/scripts/keep-one-kernel.sh."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parent.parent / "files/scripts/keep-one-kernel.sh"


class OneKernel(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.modules = Path(folder.name)

    def add(self, version, *files):
        (self.modules / version).mkdir()
        for name in files:
            (self.modules / version / name).touch()

    def run_script(self):
        return subprocess.run(
            ["bash", SCRIPT], env={**os.environ, "MODULES": str(self.modules)},
            capture_output=True, text=True)

    def test_removes_the_folder_of_a_replaced_kernel(self):
        self.add("7.3.10", "initramfs.img")
        self.add("7.3.11", "vmlinuz", "initramfs.img")
        self.assertEqual(self.run_script().returncode, 0)
        self.assertEqual(os.listdir(self.modules), ["7.3.11"])
        self.assertTrue((self.modules / "7.3.11/initramfs.img").exists())

    def test_stops_with_two_kernels(self):
        self.add("7.3.10", "vmlinuz")
        self.add("7.3.11", "vmlinuz")
        result = self.run_script()
        self.assertEqual(result.returncode, 1)
        self.assertIn("found 2", result.stderr)

    def test_stops_without_a_kernel(self):
        self.add("7.3.10", "initramfs.img")
        self.assertEqual(self.run_script().returncode, 1)


if __name__ == "__main__":
    unittest.main()
