"""Tests of the scripts that put Wallpaper Engine in the "Image" type of Plasma."""

import tempfile
import unittest
from pathlib import Path
from unittest import mock

from helpers import ROOT, load

view = load(ROOT / "files/scripts/make-wallpaper-engine-view.py")
live = load(ROOT / "files/scripts/add-live-wallpapers.py")

MAIN = """\
import QtQuick

WallpaperItem {
Rectangle {
    id: background
    property int fps: wallpaper.configuration.Fps
    property string source: globalCfg.enabled ? "" : wallpaper.configuration.WallpaperSource
    Connections {
        target: wallpaper.configuration
        function onFpsChanged() {}
    }
    Component.onCompleted: {
        // load first backend
        applySource();
    }
}
}
"""
XML = """<kcfg xmlns="http://www.kde.org/standards/kcfg/1.0"><group name="General">
<entry name="Fps" type="Int"><default>15</default></entry>
<entry name="WallpaperSource" type="Path"><default></default></entry>
</group></kcfg>"""


class LiveWallpapersTest(unittest.TestCase):
    def test_the_view_reads_its_own_settings(self):
        text = view.view(MAIN)
        self.assertNotIn("WallpaperItem", text)
        self.assertIn("property int fps: settings.fps", text)
        self.assertIn('false ? "" : settings.wallpaperSource', text)
        self.assertIn("target: background.settings", text)
        self.assertEqual(text.count("{"), text.count("}"))
        self.assertLess(text.index("settings.apply("), text.index("applySource"))

    def test_the_settings_keep_the_default_values(self):
        text = view.settings(XML)
        self.assertIn("property int fps: 15", text)
        self.assertIn('property string wallpaperSource: ""', text)

    def test_stops_if_the_plugin_changes(self):
        with self.assertRaises(SystemExit):
            view.view(MAIN.replace("id: background", "id: other"))

    def test_stops_if_plasma_changes(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in live.CHANGES:
                path = Path(folder, name)
                path.parent.mkdir(parents=True)
                path.write_text("changed")
            with mock_arguments(folder), self.assertRaises(SystemExit):
                live.main()


def mock_arguments(folder):
    return mock.patch.object(live.sys, "argv", ["", folder])


if __name__ == "__main__":
    unittest.main()
