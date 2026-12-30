"""Version numbers: the next one, and those of the versions on a computer."""

import datetime
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from helpers import BIN, ROOT, load

tool = load(ROOT / "tools/next_version.py")
update = load(BIN / "medleyos-update")
numbers = update.version_numbers


class NextVersionTest(unittest.TestCase):
    def test_no_limit_until_phase_4(self):
        self.assertEqual(tool.next_version([(2, 9), (1, 14)], 2), (2, 10))
        self.assertEqual(tool.next_version([(2, 25)], 3), (3, 0))
        self.assertEqual(tool.next_version([(3, 0)], 3), (3, 1))

    def test_ten_updates_from_phase_4(self):
        self.assertEqual(tool.next_version([(3, 31)], 4), (4, 0))
        self.assertEqual(tool.next_version([(4, 8)], 4), (4, 9))
        self.assertEqual(tool.next_version([(4, 9)], 4), (5, 0))
        self.assertEqual(tool.next_version([(7, 3)], 5), (7, 4))


class OldVersionsTest(unittest.TestCase):
    def test_list_is_in_order_without_gaps(self):
        listed = json.loads(numbers.OLD_VERSIONS.read_text(encoding="utf-8"))["versions"]
        previous = None
        for number, start, end in listed:
            self.assertLess(start, end)
            first, second = map(int, number.split("."))
            if previous:
                self.assertIn((first, second), ((previous[0], previous[1] + 1), (previous[0] + 1, 0)))
            previous = first, second

    def test_by_build_time(self):
        def at(text):
            return numbers.built_at(datetime.datetime.fromisoformat(text).timestamp())
        self.assertEqual(at("2026-12-26T18:50:00+00:00"), "2.4")
        self.assertEqual(at("2026-12-26T19:30:00+00:00"), "")
        # The last image with the number badly written, and the next one.
        self.assertEqual(at("2026-12-29T23:35:00+00:00"), "3.1")
        self.assertEqual(at("2026-12-30T00:00:00+00:00"), "")
        self.assertEqual(at("2030-01-01T00:00:00+00:00"), "")


class NumberOfDeploymentTest(unittest.TestCase):
    def test_from_the_files_of_the_version(self):
        with tempfile.TemporaryDirectory() as folder:
            files = Path(folder) / "default/deploy/abc.1/usr/lib"
            files.mkdir(parents=True)
            (files / "os-release").write_text('ID=fedora\nMEDLEYOS_VERSION="2.21"\n', encoding="utf-8")
            deployment = {"osname": "default", "checksum": "abc", "serial": 1, "timestamp": 5}
            with mock.patch.object(update, "DEPLOYMENTS", Path(folder)):
                self.assertEqual(update.version_number(deployment), "2.21")
                self.assertEqual(update.version_number({**deployment, "serial": 0}), "")

    def test_versions_without_the_line_break(self):
        with tempfile.TemporaryDirectory() as folder:
            files = Path(folder) / "usr/lib"
            files.mkdir(parents=True)
            (files / "os-release").write_text(
                'PRETTY_NAME="MedleyOS v3.0"\nOSTREE_VERSION="45.20261222.0"MEDLEYOS_VERSION="3.0"\n',
                encoding="utf-8")
            self.assertEqual(numbers.installed_in(Path(folder)), "3.0")

    def test_without_permission_to_read_the_other_versions(self):
        with tempfile.TemporaryDirectory() as folder:
            files = Path(folder) / "usr/lib"
            files.mkdir(parents=True)
            (files / "os-release").write_text('MEDLEYOS_VERSION="3.0"\n', encoding="utf-8")
            record = Path(folder) / "versions.json"
            record.write_text(json.dumps({"versions": [
                {"digest": "sha256:new", "time": 5, "number": "3.1"}]}), encoding="utf-8")
            deployment = {"osname": "default", "checksum": "abc", "serial": 1, "timestamp": 5,
                          "container-image-reference-digest": "sha256:new"}
            with mock.patch.object(update, "DEPLOYMENTS", Path(folder) / "private"), \
                    mock.patch.object(update, "RUNNING", Path(folder)), \
                    mock.patch.object(update, "RECORD", record):
                self.assertEqual(update.version_number({**deployment, "booted": True}), "3.0")
                self.assertEqual(update.version_number(deployment), "3.1")


if __name__ == "__main__":
    unittest.main()
