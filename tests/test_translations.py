"""Every text of the programs in files/src has a Spanish translation, and so
do the messages of the commands that those programs show."""

import ast
import json
import re
import unittest

from helpers import BIN, ROOT

SRC = ROOT / "files/src"
# Texts that are the same in both languages.
SAME = {"Antivirus", "Easy Anti-Cheat", "SSH", "Bottles", "WinBoat", "Wallpaper Engine", "1. Docker", "2. WinBoat", "Panel", "Android", "Dock", "Flatpak", "Windows", "Linux"}
# Files that several programs compile. Their texts are in each catalog.
COMMON = SRC / "common"
LAUNCHER = ROOT / "files/system/usr/lib/medleyos/launcher"

# Commands whose messages each program shows (their fail() calls).
MESSAGES = {
    "medleyos_welcome": ["medleyos-android", "medleyos-antivirus", "medleyos-appearance", "medleyos-protection",
                         "medleyos-winboat", "medleyos-windows"],
    "kcm_medleyos_android": ["medleyos-android"],
    "kcm_medleyos_appearance": ["medleyos-appearance", "medleyos-window-buttons"],
    "kcm_medleyos_games": ["medleyos-windows"],
    "kcm_medleyos_icons": ["medleyos-icons"],
    "kcm_medleyos_protection": ["medleyos-antivirus", "medleyos-protection"],
    "kcm_medleyos_remote": ["medleyos-remote"],
    "kcm_medleyos_summary": ["medleyos-android", "medleyos-antivirus", "medleyos-appearance", "medleyos-protection",
                             "medleyos-remote", "medleyos-update", "medleyos-wallpaper-engine", "medleyos-winboat"],
    "kcm_medleyos_wallpaper": ["medleyos-wallpaper-engine"],
    "kcm_medleyos_windows": ["medleyos-winboat"],
    "kcm_medleyos_updates": ["medleyos-update"],
}


def unquote(literal):
    return ast.literal_eval(literal)


def catalog(path):
    """{msgid: [translations]} of a .po file."""
    entries, field, current = {}, None, {}

    def store():
        if current.get("msgid"):
            entries[current["msgid"]] = [v for k, v in current.items() if k.startswith("msgstr")]

    for line in path.read_text(encoding="utf-8").splitlines() + ["msgid \"\""]:
        match = re.match(r'(msgid_plural|msgid|msgstr(?:\[\d\])?) (".*")$', line)
        if match:
            if match[1] == "msgid":
                store()
                current = {}
            field = match[1]
            current[field] = unquote(match[2])
        elif line.startswith('"'):
            current[field] += unquote(line)
    return entries


def source_texts(folder):
    texts = set()
    for path in [*folder.rglob("*.qml"), *folder.rglob("*.cpp")]:
        content = path.read_text(encoding="utf-8")
        for match in re.finditer(r'\bi18n[p]?\(\s*("(?:\\.|[^"\\])*")', content):
            texts.add(unquote(match[1]))
    return texts


def command_messages(name):
    """Fixed texts passed to fail() in a command."""
    tree = ast.parse((BIN / name).read_text(encoding="utf-8"))
    return {node.args[0].value for node in ast.walk(tree)
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "fail"
            and node.args and isinstance(node.args[0], ast.Constant)}


def launcher_texts():
    """Texts that medleyos-open translates with _()."""
    return marked_texts(BIN / "medleyos-open", *LAUNCHER.glob("*.py"))


def marked_texts(*paths):
    texts = set()
    for path in paths:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if (isinstance(node, ast.Call) and getattr(node.func, "id", "") == "_"
                    and node.args and isinstance(node.args[0], ast.Constant)):
                texts.add(node.args[0].value)
    return texts


class TranslationsTest(unittest.TestCase):
    def test_spanish(self):
        for folder in sorted(p for p in SRC.iterdir() if p.is_dir()):
            if folder in (COMMON, SRC / "medleyos_bridge"):  # the bridge shows no text
                continue
            [path] = folder.glob("po/es/*.po")
            translated = catalog(path)
            texts = source_texts(folder)
            build = (folder / "CMakeLists.txt").read_text(encoding="utf-8")
            if "../common/" in build:
                texts |= source_texts(COMMON)
            if folder.name == "kcm_medleyos_apps":
                texts |= launcher_texts()
            if folder.name == "kcm_medleyos_protection":
                texts |= marked_texts(BIN / "medleyos-antivirus")
            for command in MESSAGES.get(folder.name, []):
                texts |= command_messages(command)
            for text in sorted(texts):
                with self.subTest(program=folder.name, text=text):
                    self.assertTrue(all(translated.get(text, [""])), "not translated")
                    if text not in SAME:
                        self.assertNotIn(text, translated[text])
                    for argument in re.findall(r"%[\ds]", text):
                        self.assertIn(argument, translated[text][-1])

    def test_name_of_the_widget_catalog(self):
        # Plasma looks for plasma_applet_ID, whatever the folder is called.
        folder = SRC / "plasmoid_medleyos_version"
        name = json.loads((folder / "package/metadata.json").read_text(encoding="utf-8"))["KPlugin"]["Id"]
        self.assertTrue((folder / f"po/es/plasma_applet_{name}.po").exists())

    def test_texts_of_the_notifications(self):
        for command, po in (
            ("medleyos-update-notify", "kcm_medleyos_updates/po/es/kcm_medleyos_updates.po"),
        ):
            content = (BIN / command).read_text(encoding="utf-8")
            translated = catalog(SRC / po)
            texts = re.findall(r'_\("([^"]+)"\)', content)
            self.assertTrue(texts)
            for text in texts:
                self.assertTrue(all(translated.get(text, [""])), text)


class CatalogOfCommandsTest(unittest.TestCase):
    def test_anticheat_check_ids_have_a_plain_explanation(self):
        script = (BIN / "medleyos-check-anticheat").read_text(encoding="utf-8")
        page = (SRC / "medleyos_welcome/ui/AntiCheatStep.qml").read_text(encoding="utf-8")
        ids = set(re.findall(r'^\s*(?:pass|fail) ([a-z-]+) "', script, re.MULTILINE))
        self.assertEqual(len(ids), 11)
        for name in ids:
            self.assertGreaterEqual(page.count(f'case "{name}":'), 2, name)


if __name__ == "__main__":
    unittest.main()
