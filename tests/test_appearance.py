"""Changing to the Mosaic desktop and back, and the icon themes."""

import configparser
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ElementTree
from pathlib import Path
from unittest import mock

from helpers import BIN, ROOT, load

appearance = load(BIN / "medleyos-appearance")

ICONS = ROOT / "files/system/usr/share/icons"
LAYOUT = ROOT / "files/system" / str(appearance.LAYOUT).lstrip("/")


def panel(number, *applets, extra=""):
    text = f"[Containments][{number}]\nformfactor=2\nplugin=org.kde.panel\n\n"
    for applet, plugin in applets:
        text += f"[Containments][{number}][Applets][{applet}]\nplugin={plugin}\n\n"
    return text + extra


def desktop(number, image):
    return (f"[Containments][{number}]\nformfactor=0\nplugin=org.kde.plasma.folder\n\n"
            f"[Containments][{number}][Wallpaper][org.kde.image][General]\nImage={image}\n\n")


MOSAIC_PANELS = panel(2, (3, appearance.MOSAIC_WIDGET), (4, "org.kde.plasma.systemtray"), extra=(
    "[Containments][2][Applets][3][Configuration][General]\nbackground=translucent\n\n"))


class DesktopTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.config = Path(folder.name) / "config"
        self.saved = Path(folder.name) / "state/medleyos/desktop-before-mosaic"
        self.config.mkdir()
        self.write("old panels")
        self.desktop = "other"
        self.icons = "breeze-dark"
        self.decoration = {}
        self.menu = "org.kde.plasma.kickoff"
        self.closing = "written when Plasma closes"
        self.commands = []
        for name, value in (("CONFIG", self.config), ("SAVED", self.saved), ("LAYOUT", LAYOUT),
                            ("SAVED_MOSAIC", self.saved.with_name("desktop-mosaic")),
                            ("run", self.run_command), ("plasma_script", self.plasma)):
            patch = mock.patch.object(appearance, name, value)
            patch.start()
            self.addCleanup(patch.stop)

    @property
    def panels(self):
        return self.config / appearance.PLASMA_FILES[0]

    def write(self, text):
        self.panels.write_text(text, encoding="utf-8")

    def run_command(self, command):
        self.commands.append(command)
        if command[:3] == ["systemctl", "--user", "stop"]:
            self.write(self.closing)
        if command[0] == "kreadconfig6" and command[-1] == "Theme":
            return self.icons + "\n"
        if command[0] == "kreadconfig6":
            return self.decoration.get(command[-1], "") + "\n"
        return ""

    def plasma(self, script):
        if script.endswith("print(foundMenu);"):
            return self.menu
        if "new Panel" in script:
            self.assertLess(script.index("var before = panels()"), script.index("new Panel"))
            self.write("mosaic panels")
            self.desktop = "mosaic"
            return ""
        return self.desktop

    def buttons(self):
        return [command[-1] for command in self.commands if command[0] == "kwriteconfig6"]

    def test_there_and_back(self):
        appearance.set_mosaic()
        self.assertEqual(self.panels.read_text(encoding="utf-8"), "mosaic panels")
        self.assertEqual(self.buttons(), ["XIA", "", "org.medleyos.decoration", "MedleyOS"])
        self.assertIn(["systemctl", "--user", "restart", appearance.SHELL_SERVICE], self.commands)
        # Without it, the third change in a minute leaves the screen black.
        self.assertIn(["systemctl", "--user", "reset-failed", appearance.SHELL_SERVICE], self.commands)
        self.commands.clear()
        appearance.set_previous()
        self.assertEqual(self.panels.read_text(encoding="utf-8"), "old panels")
        self.assertEqual(self.buttons(), ["MS", "HIAX", "org.kde.breeze", "Breeze"])
        self.assertIn(["systemctl", "--user", "start", appearance.SHELL_SERVICE], self.commands)

    def test_icons_chosen_by_the_user_are_kept(self):
        self.icons = "medleyos-apps"
        appearance.set_mosaic()
        appearance.set_previous()
        self.assertEqual([command for command in self.commands if "icons" in command[0]],
                         [["medleyos-icons", "base", "MedleyOS"],
                          ["medleyos-icons", "base", "breeze-dark"]])

    def test_mosaic_again_keeps_the_first_copy(self):
        appearance.set_mosaic()
        appearance.set_mosaic()
        self.assertEqual((self.saved / self.panels.name).read_text(encoding="utf-8"), "old panels")

    def test_nothing_changes_if_plasma_does_not_answer(self):
        self.desktop = None
        with self.assertRaises(SystemExit), mock.patch("builtins.print"):
            appearance.set_mosaic()
        self.assertEqual(self.panels.read_text(encoding="utf-8"), "old panels")
        self.assertFalse(self.saved.exists())

    def views(self, text=None):
        path = self.config / appearance.PLASMA_FILES[1]
        if text is not None:
            path.write_text(text, encoding="utf-8")
        return path.read_text(encoding="utf-8")

    def go_back_from_mosaic(self, closing):
        """From a Mosaic with settings of the user to the desktop before it."""
        appearance.set_mosaic()
        self.views("[PlasmaViews][Panel 2]\npanelVisibility=1\n\n[Updates]\nperformed=a\n")
        self.closing = desktop(1, "first") + MOSAIC_PANELS
        appearance.set_previous()
        self.desktop = "other"
        self.closing = closing
        self.views("[PlasmaViews][Panel 30]\npanelVisibility=2\n\n[Updates]\nperformed=a,b\n")
        self.commands.clear()

    def test_mosaic_remembers_its_bar_and_its_dock(self):
        other = desktop(1, "second") + panel(30, (31, "org.kde.plasma.kickoff"))
        self.go_back_from_mosaic(other)
        appearance.set_mosaic()
        result = self.panels.read_text(encoding="utf-8")
        self.assertEqual(result.split("\n\n"), (desktop(1, "second") + MOSAIC_PANELS).strip().split("\n\n")
                         [:-1] + [MOSAIC_PANELS.strip().split("\n\n")[-1] + "\n"])
        self.assertEqual(self.views(), "[Updates]\nperformed=a,b\n\n[PlasmaViews][Panel 2]\npanelVisibility=1\n")
        self.assertEqual(self.buttons(), ["XIA", "", "org.medleyos.decoration", "MedleyOS"])
        # And the other desktop keeps its last state.
        self.assertEqual((self.saved / self.panels.name).read_text(encoding="utf-8"), other)

    def test_a_number_in_use_gives_the_first_mosaic(self):
        self.go_back_from_mosaic(desktop(1, "x") + desktop(3, "second screen") + panel(30))
        appearance.set_mosaic()
        self.assertEqual(self.panels.read_text(encoding="utf-8"), "mosaic panels")

    def test_state_of_the_bar_and_the_dock(self):
        answer = ('{"bar":["dodgewindows"],"dock":["adaptive","autohide",true],"height":62,"sizes":[48,62,80]}')
        with mock.patch.object(appearance, "plasma_script", return_value=answer):
            self.assertEqual(appearance.current_panels(), {
                "barhiding": "dodge", "dock": "yes", "dockbackground": "adaptive", "dockhiding": "auto",
                "docksize": "medium", "dockfloating": "on"})
        for answer in (None, "", '{"bar":null,"dock":null,"height":0,"sizes":[1,2,3]}'):
            with mock.patch.object(appearance, "plasma_script", return_value=answer):
                self.assertEqual(appearance.current_panels()["dock"], "no")

    def test_options_of_the_dock(self):
        scripts = []
        for arguments, expected in ((["dock", "hiding", "dodge"], "dockPanel.hiding = 'dodgewindows'"),
                                    (["bar", "hiding", "always"], "barPanel.hiding = 'none'"),
                                    (["dock", "size", "large"], "dockPanel.height = thickness(4.4)"),
                                    (["dock", "background", "translucent"], "dockPanel.opacity = 'translucent'"),
                                    (["dock", "floating", "off"], "dockPanel.floating = false")):
            with (mock.patch.object(appearance, "plasma_script", lambda script: scripts.append(script) or "done"),
                  mock.patch.object(appearance.os, "geteuid", return_value=1000),
                  mock.patch.object(sys, "argv", ["medleyos-appearance", *arguments])):
                appearance.main()
            self.assertIn(expected, scripts[-1])
        for arguments in (["dock", "size", "huge"], ["bar", "size", "small"], ["dock", "hiding"]):
            with (mock.patch.object(appearance.os, "geteuid", return_value=1000), mock.patch("builtins.print"),
                  mock.patch.object(sys, "argv", ["medleyos-appearance", *arguments]),
                  self.assertRaises(SystemExit)):
                appearance.main()

    def test_menu_changes_in_its_place(self):
        self.closing = ("[Applets][3]\nimmutability=1\nplugin=org.kde.plasma.kickoff\n\n"
                        "[Applets][3][Configuration]\npopupWidth=640\nother=1\n\n"
                        "[Applets][4]\nplugin=org.kde.plasma.kickoffother\n\n"
                        "[Applets][4][Configuration]\npopupWidth=500\n")
        appearance.set_menu("medleyos")
        self.assertEqual(self.panels.read_text(encoding="utf-8"),
                         self.closing.replace("kde.plasma.kickoff\n", "medleyos.menu\n")
                         .replace("popupWidth=640\n", ""))
        self.assertEqual([command[2] for command in self.commands], ["stop", "reset-failed", "start"])

    def test_the_menu_brings_the_buttons_to_the_first_mosaic(self):
        self.closing = "[Applets][3]\nplugin=org.kde.plasma.kickoff\n"
        for desktop, library, left, expected in (
                ("mosaic", "org.kde.breeze", "XIA",
                 ["XIA", "", "org.medleyos.decoration", "MedleyOS"]),
                ("mosaic", "org.medleyos.decoration", "XIA", []),
                ("mosaic", "org.kde.oxygen", "XIA", []),
                ("mosaic", "org.kde.breeze", "MS", []),
                ("other", "org.kde.breeze", "XIA", [])):
            with self.subTest(desktop=desktop, library=library, left=left):
                self.commands.clear()
                self.desktop = desktop
                self.decoration = {"library": library, "ButtonsOnLeft": left}
                appearance.set_menu("medleyos")
                self.assertEqual(self.buttons(), expected)

    def test_menu_already_chosen(self):
        appearance.set_menu("plasma")
        self.assertEqual(self.commands, [])

    def test_there_is_no_menu(self):
        self.menu = ""
        with self.assertRaises(SystemExit), mock.patch("builtins.print"):
            appearance.set_menu("medleyos")
        self.assertEqual(self.commands, [])

    def test_the_menu_of_the_layout(self):
        name = appearance.MENUS["medleyos"]
        self.assertIn(f'addWidget("{name}")', LAYOUT.read_text(encoding="utf-8"))
        metadata = ROOT / "files/src/plasmoid_medleyos_menu/package/metadata.json"
        self.assertIn(f'"{name}"', metadata.read_text(encoding="utf-8"))

    def test_mosaic_keeps_the_wallpaper_that_the_user_chose(self):
        scripts = []
        with mock.patch.object(appearance, "plasma_script",
                               lambda script: scripts.append(script) or self.plasma(script)):
            appearance.set_mosaic()
        script = next(script for script in scripts if "new Panel" in script)
        self.assertLess(script.index("function keepsWallpaper"), script.index("&& keepsWallpaper("))

    def test_previous_desktop_keeps_the_last_wallpaper_engine_choice(self):
        self.write("[Wallpaper]\nImage=engine\nMedleyosLive={\"a\":\"1\\\\n\"}\n")
        appearance.set_mosaic()
        self.closing = "[Wallpaper]\nMedleyosLive={\"a\":\"2\\\\n\"}\nImage=engine\n"
        appearance.set_previous()
        self.assertEqual(self.panels.read_text(encoding="utf-8"),
                         "[Wallpaper]\nImage=engine\nMedleyosLive={\"a\":\"2\\\\n\"}\n")

    def test_bar(self):
        for answer, expected in (("translucent", "translucent"), ("none", "none"), (None, "none")):
            with mock.patch.object(appearance, "plasma_script", return_value=answer):
                self.assertEqual(appearance.current_bar(), expected)
        for answer in (None, ""):
            with (mock.patch.object(appearance, "plasma_script", return_value=answer),
                  mock.patch("builtins.print"), self.assertRaises(SystemExit)):
                appearance.set_bar("transparent")

    def test_nothing_to_go_back_to(self):
        with self.assertRaises(SystemExit), mock.patch("builtins.print"):
            appearance.set_previous()
        self.assertEqual(self.commands, [])

    def test_the_layout_has_the_widget_that_identifies_mosaic(self):
        self.assertIn(f'addWidget("{appearance.MOSAIC_WIDGET}")', LAYOUT.read_text(encoding="utf-8"))
        metadata = ROOT / "files/src/plasmoid_medleyos_activeapp/package/metadata.json"
        self.assertIn(f'"{appearance.MOSAIC_WIDGET}"', metadata.read_text(encoding="utf-8"))


class IconsTest(unittest.TestCase):
    def test_files(self):
        for theme in ("MedleyOS", "MedleyOS-Light"):
            index = configparser.ConfigParser(interpolation=None)
            index.optionxform = str
            index.read(ICONS / theme / "index.theme", encoding="utf-8")
            for folder in index["Icon Theme"]["Directories"].split(","):
                self.assertIn(folder, index)
                icons = list((ICONS / theme / folder).iterdir())
                self.assertTrue(icons)
                for icon in icons:
                    text = icon.read_text(encoding="utf-8")  # fails on a broken link
                    ElementTree.fromstring(text)
                    # Qt ignores these, so the icon would look different.
                    self.assertNotRegex(text, r"<(clipPath|mask|filter|image)\b", icon)
                    self.assertLessEqual(set(re.findall(r"url\(#([^)]+)\)", text)),
                                         set(re.findall(r'id="([^"]+)"', text)), icon)

    def test_every_page_has_its_icon(self):
        for page in (ROOT / "files/src").glob("kcm_medleyos_*/kcm_medleyos_*.json"):
            name = re.search(r'"Icon": "([^"]+)"', page.read_text(encoding="utf-8"))[1]
            self.assertTrue((ICONS / f"hicolor/scalable/apps/{name}.svg").is_file(), name)

    def test_committed_icons_are_those_of_the_script(self):
        # The script writes over the repository, so it runs on a copy.
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder)
            subprocess.run(["cp", "-r", "--parents", "tools/generate_icons.py",
                            "files/system/usr/share/icons", copy], cwd=ROOT, check=True)
            subprocess.run([sys.executable, copy / "tools/generate_icons.py"], check=True,
                           stdout=subprocess.DEVNULL)
            subprocess.run(["diff", "-r", "--no-dereference", ICONS,
                            copy / "files/system/usr/share/icons"], check=True)


if __name__ == "__main__":
    unittest.main()
