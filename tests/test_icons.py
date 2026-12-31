"""medleyos-icons: the apps it finds, the icons it draws and what it changes."""

import contextlib
import io
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from helpers import BIN, load

command = load(BIN / "medleyos-icons")
draw, search, theme = command.draw, command.search, command.theme
Image = draw.Image

SVG = (b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
       b'<circle cx="32" cy="32" r="20" fill="#e02020"/></svg>')


def picture(color, size=(96, 96), shape=None):
    image = Image.new("RGBA", size)
    draw.ImageDraw.Draw(image).polygon(
        shape or [(0, 0), (size[0], 0), size, (0, size[1])], fill=color)
    return image


def png(image):
    data = io.BytesIO()
    image.save(data, "PNG")
    return data.getvalue()


TRIANGLE = [(48, 0), (96, 96), (0, 96)]


class DrawTest(unittest.TestCase):
    def test_three_icons_of_any_logo(self):
        for color in ("black", "white", "red", "yellow", "#22a596", "#808080"):
            for shape in (None, TRIANGLE):
                logo = picture(color, shape=shape)
                names = [name for name, _function in draw.variants(logo)]
                self.assertEqual(len(set(names)), 3, color)
                self.assertEqual(names[0] == "whole", shape is None)

    def test_the_logo_keeps_its_color(self):
        for name, function in draw.variants(picture("#d02040", shape=TRIANGLE)):
            self.assertEqual(function().getpixel((256, 300)), (0xd0, 0x20, 0x40, 255), name)

    def test_the_first_icon_is_always_clear(self):
        for color in ("black", "white", "red", "yellow", "blue", "#c0d0d4", "#303a44"):
            logo = picture(color, shape=TRIANGLE)
            tiles = {"light": draw.LIGHT, "dark": draw.DARK, **draw.MORE,
                     "color": draw.color_tile(logo, draw.border(logo))}
            first = draw.variants(logo)[0][0]
            self.assertGreater(draw.contrast(draw.border(logo), tiles[first]), draw.ENOUGH, color)

    def test_a_background_reaches_the_corners_of_the_tile(self):
        circle = Image.new("RGBA", (200, 200))
        draw.ImageDraw.Draw(circle).ellipse((0, 0, 199, 199), fill="#2090d0")
        icon = draw.variants(circle)[0][1]()
        for place in ((256, 256), (90, 90), (420, 90), (90, 420), (420, 420)):
            self.assertEqual(icon.getpixel(place), (0x20, 0x90, 0xd0, 255))
        self.assertEqual(icon.getpixel((0, 0))[3], 0)

    def test_more_icons(self):
        for shape in (None, TRIANGLE):
            for color in ("black", "red", "#22a596"):
                logo = picture(color, shape=shape)
                names = [name for name, _function in draw.variants(logo, draw.MOST)]
                self.assertEqual(len(set(names)), draw.MOST)
                self.assertEqual(names[:3], [name for name, _function in draw.variants(logo)])

    def test_the_color_that_the_user_chooses(self):
        logo = picture("#d02040", shape=TRIANGLE)
        chosen, function = draw.custom(logo, (10, 200, 90), relief=False, shadow=False)
        self.assertEqual(chosen, (10, 200, 90))
        self.assertEqual(function().getpixel((256, 40)), (10, 200, 90, 255))
        self.assertEqual(function().getpixel((256, 300)), (0xd0, 0x20, 0x40, 255))
        # Without a color, one that shows the logo well.
        chosen, _function = draw.custom(logo)
        self.assertGreater(draw.contrast(draw.border(logo), (chosen, chosen)), draw.ENOUGH)

    def test_the_tile_does_not_cut_a_large_logo(self):
        logo = picture("#d02040", shape=TRIANGLE)
        for zoom in (1.0, 1.18):
            icon = draw.custom(logo, (0, 0, 0), size=draw.SIZES[1], relief=False)[1](zoom)
            red = icon.getchannel("R").point(lambda v: 255 if v > 150 else 0).getbbox()
            self.assertLessEqual(red[2] - red[0], 54 * draw.UNIT + 2)

    def test_formats(self):
        ico = io.BytesIO()
        picture("red").save(ico, "ICO", sizes=[(16, 16), (64, 64)])
        self.assertEqual(draw.read(ico.getvalue()).size, (64, 64))
        self.assertEqual(draw.read(png(picture("red"))).size, (96, 96))

    def test_bad_files(self):
        for data in (b"", b"text", b"<svg", png(Image.new("RGBA", (9, 9))), png(picture("red"))[:60]):
            with self.assertRaises(draw.BadImage):
                draw.read(data)


@unittest.skipUnless(subprocess.run(["which", "rsvg-convert"], capture_output=True,
                                    check=False).returncode == 0, "no rsvg-convert")
class SvgTest(unittest.TestCase):
    def test_svg_without_margins(self):
        width, height = draw.read(SVG).size
        self.assertAlmostEqual(width, 320, delta=4)
        self.assertEqual(width, height)

    def test_letters(self):
        for name in ("No Icon", "<&>", "a"):
            self.assertGreater(draw.letters(name).size[0], 10)


class SearchTest(unittest.TestCase):
    def test_versions_are_not_words(self):
        self.assertEqual(search.words("Notepad++ (64-bit x64) 8.6.1"), ["notepad"])
        self.assertEqual(search.words("Película 7-Zip"), ["pelicula", "7", "zip"])

    def test_rank(self):
        self.assertEqual(search.rank("Visual Studio Code", "visual-studio-code"), 0)
        self.assertLess(search.rank("steam", "steam-dark"), search.rank("Steam Deck", "steam"))
        self.assertIsNone(search.rank("steam", "steampunk"))
        self.assertIsNone(search.rank("日本", "steam"))

    def answers(self, url, data=None):
        if url == search.FLATHUB:
            self.assertEqual(data, {"query": "Fire Fox"})
            return b'{"hits": [{"name": "Other", "icon": "https://x/o"}, {"name": "Firefox", "icon": "https://x/f", "project_license": "MPL-2.0"}]}'
        if url.startswith(search.ICONIFY + "/search"):
            return (b'{"icons": ["logos:fire-fox", "logos:fire-fox-wordmark", "mdi:fire-fox"], "collections":'
                    b' {"logos": {"name": "SVG Logos", "license": {"title": "CC0"}}}}')
        if url == search.PAPIRUS + "firefox.svg":
            return b"real.svg"
        if url.endswith("/f"):
            return png(picture("red"))
        if url.endswith("logos/fire-fox.svg"):
            return png(picture("red", (80, 80)))  # the same logo
        if url == search.PAPIRUS + "real.svg":
            return png(picture("blue"))
        raise OSError(404)

    def test_search(self):
        with mock.patch.object(search, "fetch", self.answers):
            found, answered = search.search("Fire Fox")
        self.assertTrue(answered)
        self.assertEqual([credit for credit, _logo in found],
                         ["Flathub (MPL-2.0)", "Papirus (GPL-3.0)"])

    def test_without_a_connection(self):
        with mock.patch.object(search, "fetch", side_effect=OSError), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(search.search("steam"), ([], False))

    def test_only_https(self):
        with self.assertRaises(ValueError):
            search.fetch("file:///etc/passwd")


INDEX = """[Icon Theme]
Name=Test
Inherits={}
Directories=64/apps,16/apps,32/status

[64/apps]
Size=64
Context=Applications
[16/apps]
Size=16
Context=Applications
[32/status]
Size=32
Context=Status
"""


class AppsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.data, self.system = self.root / "home", self.root / "usr"
        paths = {"DATA": self.data, "SYSTEM": [self.system], "MENU": self.data / "applications",
                 "FOLDER": self.data / "icons" / theme.THEME, "CACHE": self.root / "cache",
                 "ORIGINALS": self.data / "icons/hicolor", "CHOICES": self.data / "medleyos/app-icons.json"}
        for name, value in paths.items():
            self.enterContext(mock.patch.object(theme, name, value))
        # A desktop that has a theme and changes it when asked.
        self.theme = "breeze-dark"
        self.enterContext(mock.patch.object(theme, "run", self.run_command))
        self.enterContext(mock.patch.dict(os.environ, {"LANG": "es_ES.UTF-8", "LC_ALL": "", "LC_MESSAGES": ""}))
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))
        self.write(self.system / "icons/breeze-dark/index.theme", INDEX.format("hicolor"))
        self.write(self.system / "icons/hicolor/index.theme", INDEX.format(""))
        self.write(self.system / "icons/MedleyOS/index.theme", INDEX.format("breeze-dark"))
        self.icon(self.system / "icons/hicolor/16/apps/one.png", "blue")
        self.icon(self.system / "icons/hicolor/64/apps/one.png", "red")
        self.icon(self.system / "icons/breeze-dark/32/status/warning.png", "yellow")
        self.icon(self.data / "waydroid/two.png", "green")
        self.entry(self.system, "one", "one")
        self.entry(self.data, "waydroid.two", self.data / "waydroid/two.png")
        self.entry(self.system, "three", "warning")

    def run_command(self, arguments):
        if arguments[0].endswith("plasma-changeicons"):
            # As Plasma does: its default theme is deleted instead of written.
            self.theme = arguments[1] if arguments[1] != "breeze" else ""
        if arguments[0] == "kwriteconfig6":
            self.theme = arguments[-1]
        return self.theme if arguments[0] == "kreadconfig6" else ""

    def write(self, path, content):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def icon(self, path, color):
        path.parent.mkdir(parents=True, exist_ok=True)
        picture(color).save(path)

    def entry(self, root, name, icon, more=""):
        self.write(root / f"applications/{name}.desktop",
                   f"[Desktop Entry]\nType=Application\nName={name}\nIcon={icon}\n{more}"
                   "\n[Desktop Action a]\nIcon=action\n")

    def key(self, name):
        return next(key for key, app in theme.apps().items() if app["name"] == name)

    def menu(self, name):
        return (self.data / f"applications/{name}.desktop").read_text(encoding="utf-8")

    def test_apps(self):
        self.entry(self.system, "hidden", "one", "NoDisplay=true\n")
        self.entry(self.system, "gnome", "one", "OnlyShowIn=GNOME;\n")
        self.entry(self.system, "translated", "none", "Name[es]=traducida\n")
        found = {app["name"]: app for app in theme.apps().values()}
        self.assertEqual(list(found), ["one", "three", "traducida", "waydroid.two"])
        self.assertEqual(found["one"]["file"], self.system / "icons/hicolor/64/apps/one.png")
        self.assertIsNone(found["one"]["entry"])
        self.assertEqual(found["three"]["entry"], "three.desktop")
        self.assertIsNone(found["traducida"]["file"])

    def test_icons_of_the_mosaic_theme_are_left_alone(self):
        self.theme = "MedleyOS"
        self.icon(self.system / "icons/MedleyOS/64/apps/one.png", "red")
        self.assertEqual(len(theme.apps()), 2)

    def test_choose_and_go_back(self):
        before = {name: self.menu(name) for name in ("waydroid.two",)}
        command.change("all", [])
        self.assertEqual(self.theme, theme.THEME)
        self.assertEqual(theme.base(), "breeze-dark")
        self.assertEqual(len(theme.choices()), 3)
        self.assertTrue(theme.chosen_file("one").exists())
        # The general icon is not replaced, because others use it.
        self.assertFalse(theme.chosen_file("warning").exists())
        for name in ("waydroid.two", "three"):
            icon = theme.parse(self.menu(name))["Icon"]
            self.assertTrue(theme.chosen_file(icon).exists())
            self.assertTrue((self.data / f"icons/hicolor/256x256/apps/{icon}.png").exists())
            self.assertIn("Icon=action", self.menu(name))
        # The same apps with the same codes, from the original logos.
        self.assertEqual(set(theme.apps()), set(theme.choices()))
        self.assertEqual({app["icon"] for app in theme.apps().values()},
                         {"one", "warning", str(self.data / "waydroid/two.png")})
        self.assertFalse(theme.sync())

        command.change("off", [])
        self.assertEqual(self.theme, "breeze-dark")
        self.assertEqual(self.menu("waydroid.two"), before["waydroid.two"])
        self.assertFalse((self.data / "applications/three.desktop").exists())
        command.change("on", [])
        self.assertIn(theme.PREFIX, self.menu("three"))
        for key in list(theme.choices()):
            command.change("restore", [key])
        self.assertEqual(self.menu("waydroid.two"), before["waydroid.two"])
        self.assertEqual([p for p in self.data.rglob("*.png") if p.name != "two.png"], [])

    def test_entries_that_others_write_again(self):
        command.change("all", [])
        self.entry(self.data, "waydroid.two", self.data / "waydroid/two.png")
        self.entry(self.system, "three", "warning", "Exec=new\n")
        self.assertTrue(theme.sync())
        self.assertIn(theme.PREFIX, self.menu("waydroid.two"))
        self.assertIn("Exec=new", self.menu("three"))
        self.assertIn(theme.PREFIX, self.menu("three"))
        (self.system / "applications/three.desktop").unlink()
        self.assertTrue(theme.sync())
        self.assertFalse((self.data / "applications/three.desktop").exists())
        self.assertFalse(theme.sync())

    def test_generate_and_use(self):
        key = self.key("one")
        with self.assertRaises(SystemExit):
            command.change("use", [key, "1"])
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            command.generate(key, True)
        self.assertRegex(output.getvalue(), r"\Aoption=1\|/.*/1\.png\|whole\noption=2\|.*\noption=3\|.*\n\Z")
        command.change("use", [key, "2"])
        with Image.open(theme.chosen_file("one")) as icon:
            self.assertEqual(icon.size, (256, 256))
        self.assertEqual(list(theme.choices()), [key])
        for number in ("9", "../1", ""):
            with self.assertRaises(SystemExit):
                command.change("use", [key, number])

    def test_how_many(self):
        key, output = self.key("one"), io.StringIO()
        with contextlib.redirect_stdout(output):
            command.generate(key, True, "9")
        self.assertEqual(output.getvalue().count("option="), 9)
        for count in ("0", "13", "-1", "three"):
            with self.assertRaises(SystemExit):
                command.generate(key, True, count)

    def test_design_and_use(self):
        key, output = self.key("one"), io.StringIO()
        with contextlib.redirect_stdout(output):
            command.custom(key, ["#0AC85a", "size=80", "shadow=no", "relief=no"], True)
        self.assertRegex(output.getvalue(), r"\Acolor=#0ac85a\noption=1\|/.*/1\.png\|custom\n\Z")
        command.change("use", [key, "1"])
        with Image.open(theme.chosen_file("one")) as icon:
            self.assertEqual(icon.getpixel((128, 20)), (10, 200, 90, 255))
        with contextlib.redirect_stdout(output):
            command.custom(key, [], True)
        for wrong in ("blue", "#12345", "size=200", "size=", "shadow=maybe", "other=yes", "=#0ac85a1"):
            with self.assertRaises(SystemExit):
                command.custom(key, [wrong], True)

    def test_icons_of_one_color_follow_the_text(self):
        index = theme.FOLDER / "index.theme"
        command.change("all", [])
        self.assertIn("\nFollowsColorScheme=false\n", index.read_text())
        self.write(self.system / "icons/breeze-dark/index.theme",
                   INDEX.format("hicolor\nFollowsColorScheme=true"))
        self.assertTrue(theme.sync())  # also in themes from before
        self.assertIn("\nFollowsColorScheme=true\n", index.read_text())
        self.assertFalse(theme.sync())

    def test_another_theme_underneath(self):
        command.change("all", [])
        command.change("base", ["breeze"])
        self.assertEqual((self.theme, theme.base()), (theme.THEME, "breeze"))
        command.change("off", [])
        command.change("base", ["breeze-dark"])
        self.assertEqual(self.theme, "breeze")

    def test_damaged_choices(self):
        self.write(theme.CHOICES, '{"a": 1}')
        self.assertEqual(theme.choices(), {})


if __name__ == "__main__":
    unittest.main()
