"""Tests of medleyos-controller-activity, with a pipe instead of a controller."""

import os
import threading
import time
import unittest
from unittest import mock

from helpers import ROOT, load

activity = load(ROOT / "files/system/usr/libexec/medleyos-controller-activity")
KEY, ABS, SYN = activity.EV_KEY, activity.EV_ABS, 0


class FakeRequest:
    def __init__(self):
        self.cookie = None
        self.calls = []

    def start(self):
        if self.cookie is None:
            self.cookie = 1
            self.calls.append("start")

    def stop(self):
        self.cookie = None
        self.calls.append("stop")


class ControllerTest(unittest.TestCase):
    def setUp(self):
        reader, self.writer = os.pipe()
        os.set_blocking(reader, False)
        self.addCleanup(os.close, reader)
        self.controller = activity.Controller(reader)
        self.controller.steps = {0: 32}  # a stick from 0 to 255

    def send(self, *events):
        os.write(self.writer, b"".join(activity.EVENT.pack(0, 0, *event) for event in events))

    def test_button(self):
        self.send((KEY, 304, 1), (SYN, 0, 0))
        self.assertTrue(self.controller.used())
        self.assertFalse(self.controller.used())
        os.close(self.writer)

    def test_stick_at_rest(self):
        self.send(*[(ABS, 0, 127 + i % 3) for i in range(200)])
        self.assertFalse(self.controller.used())
        os.close(self.writer)

    def test_stick_moved(self):
        self.send((ABS, 0, 127), (ABS, 0, 140), (ABS, 0, 170))
        self.assertTrue(self.controller.used())
        os.close(self.writer)

    def test_request_starts_and_ends(self):
        request = FakeRequest()

        def play():
            self.send((KEY, 304, 1))
            time.sleep(0.05)
            self.send((KEY, 304, 0))
            time.sleep(0.5)
            os.close(self.writer)  # disconnected

        with mock.patch.multiple(activity, HOLD=0.2, PAUSE=0.02, QUIET=0.01):
            player = threading.Thread(target=play)
            player.start()
            with self.assertRaises(OSError):
                activity.watch(self.controller, request)
            player.join()
        self.assertEqual(request.calls, ["start", "stop"])


if __name__ == "__main__":
    unittest.main()
