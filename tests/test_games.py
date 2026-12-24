import json
import tempfile
import unittest
from pathlib import Path

from helpers import BIN, ROOT, load

games = load(BIN / "medleyos-games")
update_list = load(ROOT / "files/scripts/update-anticheat-list.py")

MANIFEST = '"AppState"\n{\n\t"appid"\t\t"%s"\n\t"name"\t\t"%s"\n\t"UserConfig"\n\t{\n\t\t"language"\t\t"english"\n\t}\n}\n'

LISTED = [
    {"name": "Destiny 2", "status": "denied", "anticheats": ["BattlEye"], "steam": "1085660"},
    {"name": "Halo", "status": "supported", "anticheats": ["Easy Anti-Cheat"], "steam": "976730"},
    {"name": "Some Pokémon: Game", "status": "broken", "anticheats": [], "steam": ""},
    {"name": "Same Name", "status": "denied", "anticheats": [], "steam": "42"},
]


class SteamTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()
        self.flatpak = self.home / games.STEAM_FOLDERS[0] / "steamapps"
        self.flatpak.mkdir(parents=True)

    def add(self, library, appid, name):
        library.mkdir(parents=True, exist_ok=True)
        (library / f"appmanifest_{appid}.acf").write_text(MANIFEST % (appid, name),
                                                          encoding="utf-8")

    def test_reads_libraries_on_other_disks(self):
        other = self.home / "Games disk"
        self.add(self.flatpak, "1085660", "Destiny 2")
        self.add(other / "steamapps", "976730", "Halo")
        (self.flatpak / "libraryfolders.vdf").write_text(
            '"libraryfolders"\n{\n\t"0"\n\t{\n\t\t"path"\t\t"%s"\n\t\t"apps"\n\t\t{\n'
            '\t\t\t"1085660"\t\t"1"\n\t\t}\n\t}\n\t"1"\n\t{\n\t\t"path"\t\t"%s"\n\t}\n'
            '\t"2"\n\t{\n\t\t"path"\t\t"/does/not/exist"\n\t}\n}\n'
            % (self.flatpak.parent, other), encoding="utf-8")
        libraries = games.steam_libraries(self.home)
        self.assertEqual(libraries, [self.flatpak, other / "steamapps"])
        self.assertEqual(games.installed_games(libraries),
                         {"1085660": "Destiny 2", "976730": "Halo"})

    def test_no_steam(self):
        with tempfile.TemporaryDirectory() as empty:
            self.assertEqual(games.steam_libraries(Path(empty)), [])

    def test_damaged_files_do_not_stop_it(self):
        (self.flatpak / "libraryfolders.vdf").write_bytes(b'"libraryfolders" { "0" "\xff')
        (self.flatpak / "appmanifest_1.acf").write_text('} } "AppState" { "appid"')
        (self.flatpak / "appmanifest_2.acf").write_text("")
        self.add(self.flatpak, "976730", "Halo")
        self.assertEqual(games.installed_games(games.steam_libraries(self.home)),
                         {"976730": "Halo"})


class VdfTest(unittest.TestCase):
    def test_nesting_and_escapes(self):
        tree = games.parse_vdf(r'"A" { "Name" "Say \"hi\"" "b" { "c" "C:\\x" } "d" "" }')
        self.assertEqual(tree, {"a": {"name": 'Say "hi"', "b": {"c": "C:\\x"}, "d": ""}})


class MatchTest(unittest.TestCase):
    def test_what_does_not_work_goes_first(self):
        found = games.match({"976730": "Halo: MCC", "1085660": "Destiny 2", "7": "Other"}, LISTED)
        self.assertEqual([g[0] for g in found], ["denied", "supported"])

    def test_by_name_only_if_the_list_has_no_id(self):
        found = games.match({"9": "Some Pokemon™ - Game", "10": "Same Name"}, LISTED)
        self.assertEqual([(g[0], g[1]) for g in found], [("broken", "Some Pokemon™ - Game")])


class ListTest(unittest.TestCase):
    def test_committed_list(self):
        path = ROOT / "files/system" / games.LIST.relative_to("/")
        data = json.loads(path.read_text(encoding="utf-8"))
        self.assertRegex(data["date"], r"^\d{4}-\d{2}-\d{2}$")
        self.assertGreater(len(data["games"]), update_list.MINIMUM)
        self.assertLessEqual({g["status"] for g in data["games"]}, set(games.STATUSES))
        destiny = games.match({"1085660": "Destiny 2"}, data["games"])
        self.assertEqual(destiny[0][0], "denied")

    def test_reduce_skips_unusable_games(self):
        good = {"name": "A", "status": "Denied", "anticheats": ["X"], "storeIds": {"steam": 5}}
        bad = [{"name": "B"}, "text", None, {**good, "status": "Unknown"},
               {**good, "anticheats": "X"}]
        reduced = update_list.reduce([good] * update_list.MINIMUM + bad)
        self.assertEqual(len(reduced), update_list.MINIMUM)
        self.assertEqual(reduced[0], {"name": "A", "status": "denied",
                                      "anticheats": ["X"], "steam": "5"})

    def test_reduce_rejects_a_changed_format(self):
        with self.assertRaises(ValueError):
            update_list.reduce([{"title": "A"}] * 2000)


if __name__ == "__main__":
    unittest.main()
