"""The launcher (medleyos-open and /usr/lib/medleyos/launcher), without Wine,
Waydroid or containers. Every file is made here: nothing is downloaded.

Some tests use the real tools that make installers, and are skipped if they
are not installed: makensis, wixl, dpkg-deb and rpmbuild. checks.yml has all.
"""

import base64
import io
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from helpers import BIN, ROOT, load

sys.path.insert(0, str(ROOT / "files/system/usr/lib/medleyos"))
opener = load(BIN / "medleyos-open")
from launcher import android, containers, desktop, formats, others, windows  # noqa: E402

SHARE = ROOT / "files/system/usr/share"
FREEDESKTOP = Path("/usr/share/mime/packages/freedesktop.org.xml")


def needs(*programs):
    missing = [program for program in programs if not shutil.which(program)]
    return unittest.skipIf(missing, f"not installed: {', '.join(missing)}")


def pe(machine=0x8664, manifest=b"", version=b"", icon=None, sections=(b".rsrc",), overlay=b""):
    """A Windows program with no code: only headers and resources."""
    kinds = {}
    if icon:
        kinds[formats.RT_ICON] = icon
        kinds[formats.RT_GROUP_ICON] = struct.pack(
            "<HHHBBBBHHIH", 0, 1, 1, 0, 0, 0, 0, 1, 32, len(icon), 1)
    if version:
        kinds[formats.RT_VERSION] = version
    if manifest:
        kinds[formats.RT_MANIFEST] = manifest
    start = 0x1000
    # Three levels of folders (type, name, language), then the data.
    count = len(kinds)
    size = 16 + 8 * count + count * (2 * 24 + 16)
    tree, data = struct.pack("<IIHHHH", 0, 0, 0, 0, 0, count), b""
    below = b""
    for index, kind in enumerate(sorted(kinds)):
        first = 16 + 8 * count + index * 64
        tree += struct.pack("<II", kind, 0x80000000 | first)
        below += struct.pack("<IIHHHHII", 0, 0, 0, 0, 0, 1, 1, 0x80000000 | first + 24)
        below += struct.pack("<IIHHHHII", 0, 0, 0, 0, 0, 1, 1033, first + 48)
        below += struct.pack("<IIII", start + size + len(data), len(kinds[kind]), 0, 0)
        data += kinds[kind]
    resources = tree + below + data
    optional = bytearray(240)
    struct.pack_into("<H", optional, 0, 0x20B)
    struct.pack_into("<II", optional, 112 + 16, start, len(resources))
    head = b"MZ".ljust(0x3C, b"\0") + struct.pack("<I", 0x40) + b"PE\0\0"
    head += struct.pack("<HHIIIHH", machine, len(sections), 0, 0, 0, 240, 0) + optional
    for name in sections:
        head += struct.pack("<8sIIIIIIHHI", name, len(resources), start, len(resources),
                            0x400, 0, 0, 0, 0, 0)
    return head.ljust(0x400, b"\0") + resources + overlay


def lnk(target, arguments="", folder=""):
    """A Windows shortcut, as installers make them."""
    flags = 2 | 0x80 | (0x10 if folder else 0) | (0x20 if arguments else 0)
    info = target.encode("cp1252") + b"\0"
    data = struct.pack("<I16xI", 0x4C, flags).ljust(0x4C, b"\0")
    data += struct.pack("<7I", 28 + len(info) + 1, 28, 1, 0, 28, 0, 28 + len(info)) + info + b"\0"
    for text in (folder, arguments):
        if text:
            data += struct.pack("<H", len(text)) + text.encode("utf-16-le")
    return data


def apk(package, abis=()):
    """An Android package with only its manifest and empty libraries."""
    texts = ["manifest", "package", package]
    pool = b"".join(struct.pack("<H", len(t)) + t.encode("utf-16-le") + b"\0\0" for t in texts)
    pool += b"\0" * (-len(pool) % 4)
    offsets, position = [], 0
    for text in texts:
        offsets.append(position)
        position += 4 + 2 * len(text)
    start = 28 + 4 * len(texts)
    strings = struct.pack("<HHIIIIII", 1, 28, start + len(pool), len(texts), 0, 0, start, 0)
    strings += struct.pack(f"<{len(texts)}I", *offsets) + pool
    none = 0xFFFFFFFF
    element = struct.pack("<HHIII", 0x102, 16, 56, 1, none)
    element += struct.pack("<IIHHHHHH", none, 0, 20, 20, 1, 0, 0, 0)
    element += struct.pack("<IIIHBBI", none, 1, 2, 8, 0, 3, 2)
    manifest = struct.pack("<HHI", 3, 8, 8 + len(strings) + len(element)) + strings + element
    content = io.BytesIO()
    with zipfile.ZipFile(content, "w") as archive:
        archive.writestr("AndroidManifest.xml", manifest)
        for abi in abis:
            archive.writestr(f"lib/{abi}/libapp.so", b"")
    return content.getvalue()


class HomeTest(unittest.TestCase):
    """Runs each test with an empty home folder and no real programs."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        data = self.home / ".local/share"
        for module, name, value in (
                (desktop, "DATA", data), (desktop, "MENU", data / "applications"),
                (desktop, "CONFIG", self.home / ".config"),
                (desktop, "APPS", data / "medleyos/apps"),
                (desktop, "ICONS", data / "medleyos/icons"),
                (desktop, "STATE", self.home / "state"),
                (desktop, "LOG", self.home / "state/open.log"),
                (desktop, "_", str), (containers, "BIN", self.home / ".local/bin"),
                (windows, "PREFIX", self.home / "bottle"),
                (windows, "EXCHANGE", self.home / "Windows"),
                (windows, "ISOLATED", self.home / ".config/medleyos/isolate-windows")):
            self.patch(module, name, value)
        self.notices = []
        self.patch(desktop, "notify", lambda *a, **k: self.notices.append(a))
        self.patch(desktop, "refresh_menu", lambda: None)
        self.patch(Path, "home", lambda: self.home)

    def patch(self, target, name, value):
        patcher = mock.patch.object(target, name, value)
        patcher.start()
        self.addCleanup(patcher.stop)

    def file(self, name, content=b""):
        path = self.home / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path


class DetectTest(HomeTest):
    def test_each_kind(self):
        ole = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
        for name, content, kind in (
                ("a.exe", pe(), "exe"), ("A.EXE", pe(), "exe"), ("a.msi", ole, "msi"),
                ("a.doc", ole, None), ("a.apk", apk("org.example.app"), "apk"),
                ("a.zip", apk("org.example.app"), None),
                ("a.deb", b"!<arch>\ndebian-binary   ", "deb"),
                ("a.rpm", b"\xed\xab\xee\xdb\x03", "rpm"),
                ("a.AppImage", b"\x7fELF\x02\x01\x01\0AI\x02", "appimage"),
                ("a", b"\x7fELF\x02\x01\x01\0AI\x02", "appimage"),
                ("program", b"\x7fELF\x02\x01\x01\0\0\0\0", None),
                ("a.flatpak", b"flatpak\0\x01", "flatpak"),
                ("a.flatpakref", b"[Flatpak Ref]\nName=org.example.App\n", "flatpakref"),
                # The name lies or the download is not complete.
                ("b.exe", b"<!DOCTYPE html>", None), ("b.deb", b"", None),
                ("b.rpm", b"PK\x03\x04", None)):
            with self.subTest(name=name):
                self.assertEqual(formats.detect(self.file(name, content)), kind)
        self.assertIsNone(formats.detect(self.home / "missing.exe"))

    def test_programs_that_pretend_to_be_documents(self):
        for name in ("invoice.pdf.exe", "photo.jpg .exe", "annex\u202efdp.exe"):
            self.assertTrue(formats.looks_like_document(name), name)
        for name in ("setup.exe", "app-1.2.exe", "my.program.exe", "node-v22.txz.msi"):
            self.assertFalse(formats.looks_like_document(name), name)

    def test_damaged_files_never_raise(self):
        whole = {"exe": pe(icon=b"\x89PNG"), "apk": apk("org.example.app", ["x86"])}
        shortcut = lnk(r"C:\a.exe", "-x", "C:\\")
        for length in range(0, len(shortcut), 3):
            formats.read_link(shortcut[:length])
        for kind, content in whole.items():
            for length in range(0, len(content), 41):
                path = self.file(f"cut.{kind}", content[:length])
                program = formats.Program(path)
                program.installer()
                program.icon()
                formats.read_apk(path)


class ProgramTest(HomeTest):
    def program(self, **values):
        return formats.Program(self.file("a.exe", pe(**values)))

    def test_processors(self):
        for machine, name in ((0x14C, "x86"), (0x8664, "x64"), (0xAA64, "arm64")):
            self.assertEqual(self.program(machine=machine).machine, name)
        old = self.file("old.exe", b"MZ".ljust(0x3C, b"\0") + struct.pack("<I", 0x40) + b"NE")
        self.assertEqual(formats.Program(old).machine, "16-bit")

    def test_installer_formats(self):
        for values, name in (
                ({}, None), ({"manifest": b"<assembly name='Example'/>"}, None),
                ({"overlay": b"\0\0\0\0\xef\xbe\xad\xdeNullsoftInst"}, "NSIS"),
                ({"manifest": b"<assemblyIdentity name='Nullsoft.NSIS.exehead'/>"}, "NSIS"),
                ({"manifest": b"<assemblyIdentity name='JR.Inno.Setup'/>"}, "Inno Setup"),
                ({"sections": (b".wixburn", b".rsrc")}, "WiX"),
                ({"version": "InstallShield Setup".encode("utf-16-le")}, "InstallShield"),
                ({"version": "Squirrel Setup".encode("utf-16-le"), "overlay": b"PK"}, "Squirrel"),
                ({"manifest": b"<requestedExecutionLevel level='requireAdministrator'/>",
                  "version": "Example Setup".encode("utf-16-le")}, "unknown")):
            with self.subTest(values=values):
                self.assertEqual(self.program(**values).installer(), name)

    def test_icon(self):
        self.assertEqual(self.program(icon=b"\x89PNG....").icon(), (".png", b"\x89PNG...."))
        extension, content = self.program(icon=b"BITMAP").icon()
        self.assertEqual(extension, ".ico")
        self.assertEqual(content[:6], struct.pack("<HHH", 0, 1, 1))
        self.assertTrue(content.endswith(b"BITMAP"))
        self.assertIsNone(self.program().icon())

    @needs("makensis")
    def test_real_nsis_installer(self):
        self.file("hello.txt", b"hello")
        self.file("a.nsi", b"""Name "Example"\nOutFile "setup.exe"\nInstallDir "$TEMP\\Example"
Section\nSetOutPath $INSTDIR\nFile hello.txt\nSectionEnd\n""")
        subprocess.run(["makensis", "-V1", "a.nsi"], cwd=self.home, check=True)
        self.assertEqual(formats.detect(self.home / "setup.exe"), "exe")
        self.assertEqual(formats.Program(self.home / "setup.exe").installer(), "NSIS")

    @needs("wixl")
    def test_real_msi(self):
        self.file("hello.txt", b"hello")
        self.file("a.wxs", b"""<?xml version="1.0"?>
<Wix xmlns="http://schemas.microsoft.com/wix/2006/wi">
 <Product Id="*" Name="Example" Language="1033" Version="1.0.0" Manufacturer="MedleyOS"
          UpgradeCode="7d6a5b1c-7a3e-4f57-9d3f-0f5d5a1b2c3d">
  <Package InstallerVersion="200" Compressed="yes"/><Media Id="1" Cabinet="a.cab" EmbedCab="yes"/>
  <Directory Id="TARGETDIR" Name="SourceDir"><Directory Id="ProgramFilesFolder">
   <Directory Id="INSTALLDIR" Name="Example"><Component Id="Main" Guid="*">
    <File Id="Hello" Source="hello.txt" KeyPath="yes"/></Component></Directory></Directory>
  </Directory><Feature Id="All"><ComponentRef Id="Main"/></Feature></Product></Wix>""")
        subprocess.run(["wixl", "-o", "a.msi", "a.wxs"], cwd=self.home, check=True)
        self.assertEqual(formats.detect(self.home / "a.msi"), "msi")


class PackagesTest(HomeTest):
    @needs("dpkg-deb")
    def test_real_deb(self):
        self.file("p/DEBIAN/control", b"Package: example\nVersion: 1\nArchitecture: all\n"
                                      b"Maintainer: MedleyOS <x@example.org>\nDescription: x\n")
        subprocess.run(["dpkg-deb", "--build", "--root-owner-group", "p", "a.deb"],
                       cwd=self.home, check=True, stdout=subprocess.DEVNULL)
        self.assertEqual(formats.detect(self.home / "a.deb"), "deb")

    @needs("rpmbuild", "rpm")
    def test_real_rpm(self):
        for name, file in (("example", "/usr/share/example/a"),
                           ("kmod-example", "/lib/modules/7/a.ko")):
            self.file("a.spec", f"""Name: {name}\nVersion: 1\nRelease: 1\nSummary: x\nLicense: MIT
BuildArch: noarch\n%description\nx\n%install\nmkdir -p %{{buildroot}}{os.path.dirname(file)}
touch %{{buildroot}}{file}\n%files\n{file}\n""".encode())
            subprocess.run(["rpmbuild", "-bb", "--quiet", "--define", f"_topdir {self.home}/rpm",
                            "a.spec"], cwd=self.home, check=True, stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
            path = next((self.home / "rpm/RPMS").rglob(f"{name}-1*.rpm"))
            self.assertEqual(formats.detect(path), "rpm")
            module = name.startswith("kmod")
            self.assertEqual(containers.has_kernel_module(path), module)
            text = containers.warning(path)
            for part in ("restarted", "updates stop", "Easy Anti-Cheat"):
                self.assertIn(part, text)
            self.assertEqual("HAS a kernel module" in text, module)

    def test_apk(self):
        path = self.file("a.apk", apk("org.example.app", ["arm64-v8a", "x86_64"]))
        self.assertEqual(formats.read_apk(path),
                         {"package": "org.example.app", "abis": {"arm64-v8a", "x86_64"}})
        self.assertIsNone(formats.read_apk(self.file("b.apk", apk("--bad; name"))))

    def test_apk_for_other_processors(self):
        def check(abis, arm):
            android.check({"abis": set(abis)}, {"arm": arm}, "a.apk")

        check([], "no")
        check(["x86", "armeabi-v7a"], "no")
        check(["arm64-v8a"], "yes")
        with self.assertRaises(desktop.Failure) as failure:
            check(["arm64-v8a"], "no")
        self.assertIn("kcm_medleyos_android", failure.exception.button[1])
        with self.assertRaises(desktop.Failure):
            check(["armeabi-v7a"], "yes")


REGISTRY = r'''WINE REGISTRY Version 2

[Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\Example] 1766000000
#time=1dc7
"DisplayIcon"="C:\\Program Files\\Example\\example.exe"
"DisplayName"="Example \x00e1 1.0"
"NoModify"=dword:00000001
"UninstallString"="\"C:\\Program Files\\Example\\uninstall.exe\""

[Software\\Example] 1766000000
"DisplayName"="not a program"
'''


class WindowsTest(HomeTest):
    MENU = "drive_c/ProgramData/Microsoft/Windows/Start Menu/Programs"

    def install(self, files=("example",)):
        """What an installer does in the bottle."""
        for name in files:
            self.file(f"bottle/drive_c/Program Files/Example/{name}.exe", pe(icon=b"\x89PNG."))
            link = lnk(rf"C:\Program Files\Example\{name}.exe")
            self.file(f"bottle/{self.MENU}/Example/{name.title()}.lnk", link)
            self.file(f"bottle/drive_c/users/steamuser/Desktop/{name.title()}.lnk", link)
        self.file("bottle/drive_c/Program Files/Example/uninstall.exe",
                  pe(overlay=b"\xef\xbe\xad\xdeNullsoftInst"))
        self.file(f"bottle/{self.MENU}/Example/Uninstall Example.lnk",
                  lnk(r"C:\Program Files\Example\uninstall.exe"))
        self.file(f"bottle/{self.MENU}/Example/Website.lnk", lnk(r"C:\Example\site.url"))
        self.file("bottle/system.reg", REGISTRY.encode())
        self.file("bottle/bottle.yml")

    def test_links(self):
        link = formats.read_link(lnk(r"C:\a.exe", "\0", "C:\\a\0"))
        self.assertEqual((link["arguments"], link["folder"]), ("", "C:\\a"))
        link = formats.read_link(lnk(r"C:\a b\c.exe", "--x 1", "C:\\a b"))
        self.assertEqual(link, {"target": r"C:\a b\c.exe", "arguments": "--x 1",
                                "folder": "C:\\a b", "icon": ""})

    def test_installer_leaves_a_menu_entry(self):
        before = windows.shortcuts()
        self.install()
        [app] = windows.register(before, {}, "setup.exe", "abc")
        self.assertEqual(app["name"], "Example")
        self.assertEqual(app["registry"], "Example")
        # The desktop and the Start menu have the same program: one entry. The
        # uninstaller and the web site are not programs.
        [file] = desktop.MENU.iterdir()
        content = file.read_text(encoding="utf-8")
        self.assertIn(f"Exec=/usr/bin/medleyos-open run {app['id']} 0\n", content)
        self.assertNotIn("setup.exe", content)
        self.assertIn(f"remove --ask {app['id']}\n", content)
        self.assertIn("StartupWMClass=example.exe\n", content)
        [icon] = desktop.ICONS.iterdir()
        self.assertIn(f"Icon={icon}\n", content)
        self.assertEqual([a["id"] for a in desktop.apps()], [app["id"]])
        # The same again, when Wine closes, does not repeat it.
        self.assertEqual(windows.register(before, {}, "setup.exe", "abc"), [])
        self.assertEqual(len(list(desktop.MENU.iterdir())), 1)

    def test_portable_program_leaves_nothing(self):
        self.install()
        before = windows.shortcuts()
        self.assertEqual(windows.register(before, windows.installed_programs(), "a.exe", "x"), [])
        self.assertEqual(desktop.apps(), [])

    def test_update_keeps_one_app(self):
        self.install()
        [app] = windows.register({}, {}, "setup-1.exe", "one")
        before = windows.shortcuts()
        self.install(("example", "helper"))
        for path in (windows.PREFIX / "drive_c").rglob("*.lnk"):
            os.utime(path, (1, 1))
        self.assertEqual(windows.register(before, {}, "setup-2.exe", "two"), [])
        [updated] = desktop.apps()
        self.assertEqual(updated["id"], app["id"])
        self.assertEqual(updated["checksum"], "two")
        self.assertEqual({p["name"] for p in updated["programs"]}, {"Example", "Helper"})
        self.assertEqual(len(list(desktop.MENU.iterdir())), 2)

    def test_uninstall_removes_everything(self):
        self.install()
        [app] = windows.register({}, {}, "setup.exe", "abc")
        calls = []

        def start(target, arguments="", folder=None, on_start=None):
            calls.append((target, arguments))
            shutil.rmtree(windows.PREFIX / "drive_c/Program Files/Example")

        self.patch(windows, "start", start)
        windows.remove(app)
        self.assertEqual(calls, [(r"C:\Program Files\Example\uninstall.exe", "/S")])
        self.assertEqual(list(desktop.MENU.iterdir()), [])
        self.assertEqual(list(desktop.ICONS.iterdir()), [])
        self.assertEqual(desktop.apps(), [])
        self.assertFalse(list(windows.PREFIX.rglob("Example.lnk")))

    def test_uninstall_that_the_user_cancels(self):
        self.install()
        [app] = windows.register({}, {}, "setup.exe", "abc")
        self.patch(windows, "start", lambda *a, **k: "")
        self.patch(windows.time, "sleep", lambda _: None)
        with self.assertRaises(desktop.Failure):
            windows.remove(app)
        self.assertEqual(len(desktop.apps()), 1)

    def test_uninstall_commands(self):
        self.install()
        path = r"C:\Program Files\Example\uninstall.exe"
        for values, expected in (
                ({"UninstallString": path + " /x"}, (path, "/x /S")),
                ({"UninstallString": "x", "QuietUninstallString": f'"{path}" /SILENT'},
                 (path, "/SILENT")),
                ({"UninstallString": "MsiExec.exe /I{AB-12}"},
                 (r"C:\windows\system32\msiexec.exe", "/x {AB-12} /qn")),
                ({"UninstallString": r"C:\missing.exe"}, None), ({}, None)):
            self.assertEqual(windows.uninstaller(values), expected)

    def test_registry(self):
        self.assertEqual(list(windows.read_registry(REGISTRY)), ["Example"])
        self.assertEqual(windows.read_registry(REGISTRY)["Example"]["DisplayName"], "Example á 1.0")

    def test_arguments(self):
        self.assertEqual(windows.split(r'--a "b c" --d="e f" C:\x\y'),
                         ["--a", "b c", "--d=e f", r"C:\x\y"])

    def test_paths_ignore_case_and_stay_inside(self):
        self.install()
        self.assertIsNotNone(windows.to_unix(r"c:\PROGRAM FILES\example\Example.EXE"))
        self.assertIsNone(windows.to_unix(r"C:\..\..\etc"))
        self.assertIsNone(windows.to_unix(r"D:\a"))

    def test_programs_that_cannot_work(self):
        for machine in (0xAA64, 0x1C4):
            path = self.file("a.exe", pe(machine=machine))
            with self.assertRaises(desktop.Failure):
                windows.open_file(path, "x")

    def test_failure_offers_winboat_only_if_it_is_ready(self):
        self.install()
        path = self.file("a.exe", pe())
        self.patch(windows, "start", lambda *a, **k: "wine: Unhandled page fault on read\n")
        for ready in (False, True):
            self.patch(windows, "winboat_ready", lambda ready=ready: ready)
            with self.assertRaises(desktop.Failure) as failure:
                windows.execute(path, "", self.home, "a.exe")
            self.assertEqual(bool(failure.exception.button), ready)

    def test_folders_that_a_program_can_use(self):
        usual = [f"--filesystem={name}" for name in windows.FOLDERS]
        downloads, file = self.home / "Downloads", self.home / "a.exe"
        self.assertEqual(windows.permissions(), usual)
        self.assertEqual(windows.permissions(downloads, downloads / "a.exe"),
                         [*usual, f"--filesystem={downloads}"])
        # Never the home folder, nor one that contains it, also through a link.
        link = self.home / "link"
        link.symlink_to(self.home)
        for folder in (self.home, self.home.parent, Path("/"), link):
            self.assertEqual(windows.permissions(folder, file), [*usual, f"--filesystem={file}"])
            self.assertEqual(windows.permissions(folder), usual)
        self.assertEqual(windows.permissions(Path("/mnt/a:ro"))[-1], "--filesystem=/mnt/a\\:ro")

    def test_isolated_programs(self):
        self.patch(windows, "PREFIX", self.home / "data/bottles/MedleyOS")
        (windows.PREFIX / "dosdevices").mkdir(parents=True)
        windows.isolate(True)
        exchange = f"--filesystem={windows.EXCHANGE}"
        downloads, file = self.home / "Downloads", self.home / "a.exe"
        # Neither the other bottles nor Wine, which later run with more access.
        (windows.PREFIX.parent.parent / "runners").mkdir()
        others = [f"--filesystem={windows.PREFIX}", f"--filesystem={windows.PREFIX.parent}:ro",
                  f"--filesystem={windows.PREFIX.parent.parent / 'runners'}:ro"]
        self.assertEqual(windows.permissions(), [exchange, *others])
        self.assertEqual(windows.permissions(downloads, downloads / "a.exe"),
                         [exchange, f"--filesystem={downloads}:ro", *others])
        self.assertEqual(windows.permissions(self.home, file),
                         [exchange, f"--filesystem={file}:ro", *others])
        # A read-only folder inside the exchange folder would win over it.
        self.assertEqual(windows.permissions(windows.EXCHANGE / "a"), [exchange, *others])
        self.assertEqual((windows.PREFIX / "dosdevices/w:").resolve(), windows.EXCHANGE.resolve())
        self.file("Windows/Tool/a.exe")
        self.assertIsNotNone(windows.to_unix(r"W:\tool\A.exe"))
        windows.isolate(False)
        self.assertEqual(len(windows.permissions()), len(windows.FOLDERS) + 1)

    def test_several_programs_of_one_installer(self):
        self.install(("alpha", "beta"))
        # Wine writes its registry later, so the first call has no name.
        registry = (windows.PREFIX / "system.reg").read_text()
        self.file("bottle/system.reg", b"")
        [app] = windows.register({}, {}, "setup.msi", "abc")
        self.assertEqual(app["name"], "Alpha")
        # Those that were installed with another version kept that name.
        self.file("bottle/system.reg", registry.encode())
        old = dict(app, registry="Example")
        self.assertEqual(windows.title(old), "Example á 1.0")
        self.assertEqual(windows.register({}, {}, "setup.msi", "abc"), [])
        self.assertEqual(desktop.apps()[0]["name"], "Example á 1.0")

    def test_programs_installed_from_bottles(self):
        self.patch(windows, "in_use", lambda: False)
        self.install()
        self.file("bottle/user.reg")
        bottles = windows.PREFIX.parent
        mine = "My-things/drive_c/Tools"
        program = self.file(f"{mine}/my tool.exe", pe())
        self.file(f"{mine}/hidden.exe", pe())
        self.file("My-things/system.reg")
        self.file(f"My-things/{self.MENU}/Other.lnk", lnk(r"C:\Tools\other.exe"))
        self.file(f"{mine}/other.exe", pe())
        self.file("My-things/bottle.yml", f"""Name: My things
Path: My-things
External_Programs:
    a:
        name: My tool
        executable: my tool.exe
        path: {program}
    b:
        name: Hidden
        path: C:\\Tools\\hidden.exe
        removed: true
    c:
        name: Gone
        path: C:\\Tools\\gone.exe
""".encode())
        self.file("Broken/bottle.yml", b"[")
        self.assertEqual([(app["name"], [p["name"] for p in app["programs"]])
                          for app in windows.all_programs()],
                         [("Example", ["Example"]), ("My things", ["My tool", "Other"])])
        self.assertEqual(desktop.apps(), [])  # looking does not change the menu
        example, app = windows.all_programs()
        self.assertEqual(app["programs"][0]["target"], r"C:\Tools\my tool.exe")

        # Taken out, it opens with the documents, and the entry of Bottles,
        # which does not, is hidden until it is isolated again.
        entry = "[Desktop Entry]\nName=My tool\nExec=flatpak run --command=bottles-cli " \
                "com.usebottles.bottles run -p 'My tool' -b 'My things' -- %u\n"
        desktop.write(desktop.MENU / "bottles.desktop", entry)
        desktop.write(desktop.MENU / "another.desktop", entry.replace("My things", "Another"))
        windows.isolate(True)
        windows.set_free(app, True)
        self.assertIn("NoDisplay=true", (desktop.MENU / "bottles.desktop").read_text())
        self.assertNotIn("NoDisplay", (desktop.MENU / "another.desktop").read_text())
        self.assertEqual(len(windows.all_programs()), 2)
        [app] = desktop.apps()
        content = (desktop.MENU / app["menu"][0]).read_text()
        self.assertNotIn("Uninstall", content)
        runs = []
        self.patch(desktop, "run", lambda command, *_a, **_k: runs.append(command) or (0, ""))
        windows.run_app(app)
        self.assertIn("My things", runs[0])
        self.assertIn("--filesystem=xdg-documents", runs[0])
        with self.assertRaises(desktop.Failure):
            windows.remove(app)
        windows.set_free(app, False)
        self.assertEqual(desktop.apps(), [])
        self.assertEqual((desktop.MENU / "bottles.desktop").read_text(), entry)
        self.assertTrue((bottles / "My-things").is_dir())

        # One of the shared bottle becomes like those that MedleyOS installs.
        windows.set_free(example, True)
        [app] = desktop.apps()
        self.assertEqual(app["bottle"], f"{windows.BOTTLE}-{app['id'].removeprefix('windows-')}")
        self.assertTrue(app["menu"])
        self.assertEqual(len(windows.all_programs()), 2)

    def test_drive_of_the_home_folder(self):
        drives = windows.PREFIX / "dosdevices"
        drives.mkdir(parents=True)
        windows.permissions()
        self.assertEqual((drives / "h:").readlink(), self.home)
        windows.isolate(True)
        windows.permissions()
        self.assertFalse((drives / "h:").is_symlink())
        (drives / "h:").symlink_to("/mnt")  # one that the user made
        windows.permissions()
        self.assertEqual((drives / "h:").readlink(), Path("/mnt"))

    def test_program_out_of_the_isolation(self):
        self.install()
        self.patch(windows, "in_use", lambda: False)
        run = r"[Software\\Microsoft\\Windows\\CurrentVersion\\Run] 1"
        self.file("bottle/user.reg", f'{run}\n"virus"="a.exe"\n\n[Software\\\\Other] 1\n"a"="b"\n'.encode())
        self.file("bottle/bottle.yml", b"Name: MedleyOS\nPath: MedleyOS\n")
        [app] = windows.register({}, {}, "setup.exe", "abc")
        windows.isolate(True)
        windows.set_free(app, True)
        [app] = desktop.apps()
        own = windows.prefix(app["bottle"])
        self.assertEqual((own / "bottle.yml").read_text(), "Name: {0}\nPath: {0}\n".format(own.name))
        registry = (own / "user.reg").read_text()
        self.assertNotIn("virus", registry)
        self.assertIn('"a"="b"', registry)
        self.assertIn("virus", (windows.PREFIX / "user.reg").read_text())
        self.assertIn("--filesystem=xdg-documents", windows.permissions(app=app))
        self.assertNotIn(":ro", "".join(windows.permissions(app=app)))
        # The others cannot write in its bottle.
        self.assertEqual(windows.permissions()[1:], [
            f"--filesystem={windows.PREFIX}", f"--filesystem={windows.PREFIX.parent}:ro"])
        # It runs in its own bottle.
        runs = []
        self.patch(desktop, "run", lambda command, *_a, **_k: runs.append(command) or (0, ""))
        windows.run_app(app)
        self.assertIn(app["bottle"], runs[0])
        # Isolated again, it keeps its bottle and loses the documents.
        windows.set_free(app, False)
        self.assertEqual(windows.permissions(app=app)[1], f"--filesystem={own}")
        self.assertNotIn("--filesystem=xdg-documents", windows.permissions(app=app))

    def test_isolated_program_cannot_take_the_place_of_a_free_one(self):
        self.install()
        self.file("bottle/user.reg")
        self.patch(windows, "in_use", lambda: False)
        [app] = windows.register({}, {}, "setup.exe", "abc")
        windows.set_free(app, True)
        [other] = windows.register({}, {}, "virus.exe", "def")
        self.assertNotEqual(other["id"], app["id"])
        self.assertEqual(desktop.load(app["id"])["checksum"], "abc")
        self.assertEqual(len(list(desktop.MENU.iterdir())), 2)
        # Removing the free one deletes its bottle, not the other program.
        windows.remove(desktop.load(app["id"]))
        self.assertEqual([a["id"] for a in desktop.apps()], [other["id"]])
        self.assertFalse(windows.prefix(app["bottle"]).exists())
        self.assertTrue(windows.is_installed(other))

    def test_opened_file_reaches_flatpak(self):
        self.install()
        runs = []
        self.patch(windows, "ensure_bottle", lambda: None)
        self.patch(desktop, "run", lambda command, *a, **k: runs.append(command) or (0, ""))
        path = self.file("a.exe", pe())
        windows.open_file(path, "x")
        self.assertIn(f"--filesystem={path}", runs[0])
        self.assertNotIn(f"--filesystem={self.home}", runs[0])

    def test_what_winboat_is_missing(self):
        app = self.home / "WinBoat.AppImage"
        self.patch(windows, "WINBOAT_APP", app)
        answers = {}
        self.patch(desktop, "run", lambda *a, **k: answers["docker"])
        self.patch(windows.subprocess, "run", lambda *a, **k: mock.Mock(returncode=answers["off"]))

        def problem(code, output, off=0):
            answers.update(docker=(code, output), off=off)
            return windows.winboat_problem()

        missing = "Error response from daemon: No such container: WinBoat"
        self.assertIsNone(problem(0, "abc"))
        self.assertIn("not installed", str(problem(1, missing)))
        app.touch()
        failure = problem(1, missing)
        self.assertIn("does not have a Windows", str(failure))
        self.assertEqual(failure.button[1][0], str(app))
        self.assertIn("Restart", str(problem(1, "permission denied while trying to connect")))
        self.assertIn("Docker is off", str(problem(1, "Cannot connect to the Docker daemon", off=1)))
        self.assertIn("does not work", str(problem(1, "Cannot connect to the Docker daemon")))

    def test_stopped_windows_of_winboat_is_not_online(self):
        self.patch(windows, "docker", lambda *a: "")
        self.assertFalse(windows.is_online())

    def test_winboat_gets_only_the_folder_of_the_file(self):
        runs = []
        self.patch(windows, "winboat_problem", lambda: None)
        self.patch(windows, "is_online", lambda: True)
        self.patch(windows, "host_port", lambda port: 47300)
        self.patch(windows, "docker", lambda *a: '["USERNAME=me", "PASSWORD=a=b"]')
        self.patch(desktop, "run", lambda command, on_line, stdin: runs.append((command, stdin)) or (0, ""))
        self.patch(windows, "close_connections", lambda port: None)
        windows.open_with_winboat(self.file("a, b's.exe", pe()))
        command, arguments = runs[0]
        self.assertNotIn("a=b", " ".join(command))
        self.assertIn("/p:a=b\n", arguments)
        self.assertIn(f'/drive:MedleyOS,"{self.home.resolve()}"\n', arguments)
        script = base64.b64decode(arguments.rpartition("-EncodedCommand ")[2]).decode("utf-16-le")
        self.assertIn(r"'\\tsclient\MedleyOS\a, b''s.exe'", script)

    def test_winboat_connects_again_until_the_program_starts(self):
        closed, runs = threading.Event(), []

        def run(_command, _on_line, stdin):
            runs.append(stdin)
            if len(runs) == 1:  # a connection that shows nothing
                closed.wait(5)
                return 1, "Signal Terminated"
            folder = stdin.partition("/drive:Started,")[2].splitlines()[0]
            Path(folder, "started").touch()
            return 0, "second"

        self.patch(windows, "CONNECTION_WAITS", (0.1, 5))
        self.patch(windows, "close_connections", lambda port: runs and closed.set())
        self.patch(desktop, "run", run)
        self.assertEqual(windows.connect(["/u:me"], 47300), (0, "second"))
        self.assertEqual(len(runs), 2)

    def test_winboat_waits_for_the_previous_connection_to_end(self):
        runs = []

        def run(_command, on_line, stdin):
            runs.append(stdin)
            if len(runs) == 1:
                return 1, "RAIL exec error: execResult=0x0007"
            if len(runs) == 2:
                on_line("Logon Error Info LOGON_FAILED_OTHER [STATUS_WAIT_0]")
                return 2, "ERRINFO_LOGOFF_BY_USER"
            folder = stdin.partition("/drive:Started,")[2].splitlines()[0]
            Path(folder, "started").touch()
            return 0, "second"

        self.patch(windows.time, "sleep", lambda seconds: None)
        self.patch(windows, "close_connections", lambda port: None)
        self.patch(desktop, "run", run)
        self.assertEqual(windows.connect(["/u:me"], 47300), (0, "second"))

    def test_winboat_closes_both_programs_of_freerdp(self):
        output = ('0 0 127.0.0.1:50000 127.0.0.1:47300 users:(("sdl-freerdp",pid=11,fd=9))\n'
                  '0 0 127.0.0.1:50001 127.0.0.1:47300 users:(("xfreerdp",pid=12,fd=9))\n'
                  '0 0 127.0.0.1:50002 127.0.0.1:47300 users:(("firefox",pid=13,fd=9))\n')
        killed = []
        self.patch(windows.subprocess, "run",
                   lambda *a, **k: subprocess.CompletedProcess(a, 0, output, ""))
        self.patch(windows.os, "kill", lambda pid, number: killed.append(pid))
        self.patch(windows.time, "sleep", lambda seconds: None)
        windows.close_connections(47300)
        self.assertEqual(sorted(killed), [11, 12])

    def test_containers_get_new_libraries_once(self):
        runs = []
        self.patch(desktop, "run", lambda command, *a, **k: runs.append(command) or (0, ""))
        containers.update_base("medleyos-ubuntu", "deb")
        self.assertTrue(runs)
        done = len(runs)
        containers.update_base("medleyos-ubuntu", "deb")
        self.assertEqual(len(runs), done)
        self.assertIn("libpulse0", containers.UPDATE["deb"])
        self.assertIn("pulseaudio-libs", containers.UPDATE["rpm"])

    def test_winboat_in_the_session_of_its_installation(self):
        self.patch(windows, "winboat_problem", lambda: None)
        self.patch(windows, "is_online", lambda: True)
        self.patch(windows, "docker", lambda *a: "")
        self.patch(windows, "close_connections", lambda port: None)
        self.patch(desktop, "run", lambda *a, **k: (12, "LOGON_MSG_BUMP_OPTIONS\nERRINFO_LOGOFF_BY_USER"))
        with self.assertRaises(desktop.Failure) as failure:
            windows.open_with_winboat(self.file("a.exe", pe()))
        self.assertIn("restart-winboat", failure.exception.button[1])

    def test_clean_only_without_apps(self):
        self.install()
        [app] = windows.register({}, {}, "setup.exe", "abc")
        with self.assertRaises(desktop.Failure):
            windows.clean()
        desktop.forget(app)
        self.patch(windows, "in_use", lambda: True)
        with self.assertRaises(desktop.Failure):
            windows.clean()
        self.patch(windows, "in_use", lambda: False)
        windows.clean()
        self.assertFalse(windows.PREFIX.exists())

    def test_msi_runs_with_the_installer_of_windows(self):
        self.install()
        runs = []
        self.patch(windows, "ensure_bottle", lambda: None)
        self.patch(windows, "start", lambda *a, **k: runs.append(a) or "")
        path = self.file("my app.msi", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1")
        windows.open_file(path, "x")
        self.assertEqual(runs[0][0], windows.MSIEXEC)
        self.assertEqual(windows.split(runs[0][1]),
                         ["/i", "Z:" + str(path).replace("/", "\\")])


ENTRY = """[Desktop Entry]
Name=Example
Name[es]=Ejemplo
Exec=env A=1 /opt/example/run "--title=a b" %U
TryExec=/opt/example/run
Icon=example
Terminal=false
Type=Application
DBusActivatable=true
MimeType=text/plain;
Actions=new;

[Desktop Action new]
Name=New
Exec=/opt/example/run --new
"""


class ContainersTest(HomeTest):
    def add(self, output, files, kind="deb"):
        self.patch(desktop, "run", lambda *a, **k: (0, output))
        return containers.add_package(kind, "medleyos-ubuntu", "example", files, "a.deb", "abc")

    def test_app_in_the_menu(self):
        output = ("medleyos-desktop=/usr/share/applications/org.example.App.desktop\n"
                  + ENTRY + "\nmedleyos-icon=example-0.svg\n")
        app = self.add(output, ["/usr/share/applications/org.example.App.desktop"])
        self.assertEqual(app["name"], "Example")
        [file] = desktop.MENU.iterdir()
        content = file.read_text(encoding="utf-8")
        self.assertIn(f"Exec=/usr/bin/medleyos-open run {app['id']} 0 %U\n", content)
        self.assertIn("Name[es]=Ejemplo\n", content)
        self.assertIn("StartupWMClass=org.example.App\n", content)
        for gone in ("TryExec", "DBusActivatable", "--new", "Actions=new"):
            self.assertNotIn(gone, content)
        if shutil.which("desktop-file-validate"):
            subprocess.run(["desktop-file-validate", str(file)], check=True)
        # A newer version replaces it.
        self.add(output, ["/usr/share/applications/org.example.App.desktop"])
        self.assertEqual(len(list(desktop.MENU.iterdir())), 1)

        self.patch(containers, "exists", lambda name: True)
        self.patch(containers, "stop_if_unused", lambda name: None)
        containers.remove(desktop.load(app["id"]))
        self.assertEqual(list(desktop.MENU.iterdir()), [])
        self.assertEqual(desktop.apps(), [])

    def test_opened_files(self):
        command = containers.split_exec(dict(containers.parse_entry(ENTRY))["Exec"])
        self.assertEqual(containers.fill_exec(command, ["/a b"]),
                         ["env", "A=1", "/opt/example/run", "--title=a b", "/a b"])
        self.assertEqual(containers.fill_exec(["a", "%i", "100%%"], []), ["a", "100%"])
        self.assertEqual(containers.container_path(self.home / "a"), str(self.home / "a"))
        self.assertEqual(containers.container_path("/media/usb/a"), "/run/host/media/usb/a")

    def test_command_without_a_window(self):
        app = self.add("", ["/usr/bin/example-tool", "/usr/bin/sh", "/usr/share/doc/x"])
        self.assertEqual(app["commands"], ["example-tool"])  # never in front of sh
        tool = containers.BIN / "example-tool"
        self.assertTrue(os.access(tool, os.X_OK))
        subprocess.run(["sh", "-n", str(tool)], check=True)
        containers.remove_commands(app)
        self.assertFalse(tool.exists())

    def test_scripts_are_valid(self):
        for script in (*containers.INSTALL.values(), *containers.REMOVE.values(),
                       containers.EXPORT, windows.KEEP_OPEN):
            subprocess.run(["sh", "-n", "-c", script], check=True)

    def test_package_with_thousands_of_files(self):
        """The name was lost among the files, and the package seemed not installed."""
        for kind, script in containers.INSTALL.items():
            files = [f"/usr/share/example/{number}" for number in range(3000)]
            wanted = ["/usr/bin/example", "/usr/share/applications/example.desktop"]
            listing = self.file(f"{kind}.txt", "\n".join(wanted + files).encode())
            tail = script[script.index("dpkg -L" if kind == "deb" else "rpm -ql"):]
            tail = tail.replace('dpkg -L "$name"', f"cat {listing}").replace(
                'rpm -ql "$name"', f"cat {listing}")
            code, output = desktop.run(["sh", "-ec", "name=example\n" + tail])
            self.assertEqual(code, 0)
            self.assertEqual(output.splitlines(), [*(f"medleyos-file={file}" for file in wanted),
                                                   "medleyos-package=example"])

    def test_progress_of_an_installation(self):
        for kind, lines, expected in (
                ("deb", ["Reading package lists...", "dlstatus:1:50.0:Retrieving file 1 of 2",
                         "dlstatus:2:100:x", "pmstatus:zenity:0:Preparing",
                         "pmstatus:libc6:amd64:50.0:Unpacking", "pmstatus:zenity:100:Done"],
                 [20, 40, 70, 99]),
                ("rpm", ["Total size", "[1/2] zenity 100% | 1 MiB/s", "[2/2] a 100%",
                         "[1/4] Verify package files", "[ 2/4] Prepare", "[4/4] Installing"],
                 [20, 40, 55, 70, 99])):
            shown = []
            on_line = containers.progress_of(kind, shown.append)
            for line in lines:
                on_line(line)
            self.assertEqual(shown, expected)

    def test_export_script(self):
        icons = self.home / "icons"
        entry = self.file("a.desktop", ENTRY.replace(
            "Icon=example", f"Icon={self.file('x.png', b'PNG')}").encode())
        output = subprocess.run(["sh", "-c", containers.EXPORT, "sh", str(icons), "deb-a",
                                 str(entry)], capture_output=True, text=True, check=True).stdout
        [found] = containers.read_export(output)
        self.assertEqual(found["icon"], "deb-a-0.png")
        self.assertTrue((icons / "deb-a-0.png").is_file())
        self.assertEqual(dict(containers.parse_entry(found["text"]))["Name"], "Example")

    def test_packages_on_the_system(self):
        text = json.dumps({"deployments": [
            {"requested-local-packages": ["example-1-1.x86_64"], "requested-packages": ["htop"]},
            {"requested-packages": ["old"]}]})
        found = containers.system_packages(text)
        self.assertEqual([app["package"] for app in found], ["example-1-1.x86_64", "htop"])
        self.assertEqual(containers.system_packages("error"), [])


class OthersTest(HomeTest):
    def test_appimage_gets_permission_to_run(self):
        path = self.file("a.AppImage", b"\x7fELF\x02\x01\x01\0AI\x02".ljust(18, b"\0")
                         + struct.pack("<H", 62))
        path.chmod(0o644)
        calls = []
        self.patch(desktop, "run", lambda command: calls.append(command) or (0, ""))
        opener.open_file(path)
        self.assertTrue(os.access(path, os.X_OK))
        self.assertEqual(calls, [[str(path)]])
        path.write_bytes(path.read_bytes()[:18] + struct.pack("<H", 183))  # ARM
        with self.assertRaises(desktop.Failure):
            others.open_appimage(path)

    def test_flatpakref(self):
        good = self.file("a.flatpakref", b"[Flatpak Ref]\nName=org.example.App\nUrl=x\n")
        self.assertEqual(others.ref_name(good), "org.example.App")
        for name in (b"--help", b"../x", b""):
            bad = self.file("b.flatpakref", b"[Flatpak Ref]\nName=" + name + b"\n")
            self.assertIsNone(others.ref_name(bad))


class CommandTest(HomeTest):
    def run_command(self, *arguments):
        self.patch(os, "geteuid", lambda: 1000)
        self.patch(containers, "system_packages", list)
        output = io.StringIO()
        with mock.patch("sys.stdout", output):
            code = opener.main(list(arguments))
        return code, output.getvalue()

    def test_false_document_asks_first(self):
        path = self.file("invoice.pdf.exe", pe())
        self.patch(desktop, "ask", lambda *a: False)
        self.patch(windows, "open_file", lambda *a: self.fail("it was run"))
        self.assertEqual(self.run_command(str(path))[0], 0)

    def test_unknown_and_damaged_files(self):
        for name in ("a.txt", "a.exe", "missing.exe"):
            if name != "missing.exe":
                self.file(name, b"text")
            code, output = self.run_command(str(self.home / name))
            self.assertEqual(code, 1)
            self.assertIn(name, output)
        self.assertEqual(self.run_command()[0], 2)
        self.assertEqual(self.run_command("--bad")[0], 2)

    def test_list_for_the_page(self):
        desktop.save({"id": "android-a", "kind": "android", "name": "A|B", "icon": "/i.png"})
        self.file("bottle/bottle.yml")
        code, output = self.run_command("list", "--machine")
        self.assertEqual(code, 0)
        self.assertIn("app=android-a|android|A B|/i.png\n", output)
        self.assertRegex(output, r"(?m)^place=windows\|\d+\|no$")

    def test_ids_cannot_leave_the_folder(self):
        self.assertIsNone(desktop.load("../../x"))
        self.assertRegex(desktop.new_id("deb", "Ñandú / ../x"), r"^deb-[a-z0-9-]+$")

    def test_menu_entries_cannot_be_injected(self):
        content = desktop.entry("a", "Bad\nExec=evil", "run", "icon")
        self.assertEqual(content.count("\nExec="), 2)  # the app and "Uninstall"

    def test_sections_of_the_menu(self):
        # Installed before there were sections: Windows had no category.
        old = desktop.entry("windows-a", "A", "run", "i").replace(
            "Categories=X-MedleyOS-Windows;\n", "")
        linux = "[Desktop Entry]\nName=B\nCategories=Office;Qt\n"
        desktop.write(desktop.MENU / "a.desktop", old)
        desktop.write(desktop.MENU / "b.desktop", linux)
        for app in (("windows-a", "windows", "a.desktop"), ("deb-b", "deb", "b.desktop"),
                    ("rpm-c", "rpm", "gone.desktop")):
            desktop.save({"id": app[0], "kind": app[1], "name": app[0], "menu": [app[2]]})
        desktop.save({"id": "flatpak-d", "kind": "flatpak", "name": "D", "package": "org.x.D"})
        for _time in range(2):
            self.assertEqual(self.run_command("sort-menu")[0], 0)
            content = (desktop.MENU / "a.desktop").read_text(encoding="utf-8")
            self.assertEqual(content.count("Categories=X-MedleyOS-Windows;\n"), 1)
            self.assertLess(content.index("Categories="), content.index("[Desktop Action"))
            self.assertIn("Categories=Office;Qt;X-MedleyOS-Linux;\n",
                          (desktop.MENU / "b.desktop").read_text(encoding="utf-8"))
        menu = desktop.CONFIG / "menus/applications-merged/medleyos-flatpaks.menu"
        self.assertIn("<Filename>org.x.D.desktop</Filename>", menu.read_text(encoding="utf-8"))
        # Both files name the same section, or there would be two.
        system = (ROOT / "files/system/etc/xdg/menus/applications-merged/medleyos.menu").read_text(
            encoding="utf-8")
        for text in ("<Name>MedleyOS Linux</Name>", *desktop.SECTIONS.values()):
            self.assertIn(text, system + menu.read_text(encoding="utf-8"))
        self.assertIn("<Name>MedleyOS Linux</Name>", system)
        self.assertIn("<Name>MedleyOS Linux</Name>", menu.read_text(encoding="utf-8"))
        desktop.forget(desktop.load("flatpak-d"))
        self.assertFalse(menu.exists())

    def test_uninstall_in_the_entry_of_waydroid(self):
        original = ("[Desktop Entry]\nType=Application\nName=A\nExec=waydroid app launch a\n"
                    "Actions=app-settings;\n\n[Desktop Action app-settings]\nName=S\nExec=x\n")
        once = desktop.add_uninstall(original, "android-a")
        self.assertIn("Actions=app-settings;medleyos-uninstall;\n", once)
        self.assertEqual(desktop.add_uninstall(once, "android-a"), once)
        path = self.file("a.desktop", once.encode())
        if shutil.which("desktop-file-validate"):
            subprocess.run(["desktop-file-validate", str(path)], check=True)


class AssociationsTest(HomeTest):
    associations = load(ROOT / "files/scripts/set-file-associations.py")

    def test_default_application(self):
        names = self.associations.types(SHARE / "applications/org.medleyos.open.desktop")
        path = self.file("kde-mimeapps.list",
                         b"[Default Applications]\napplication/x-rpm=old.desktop;\ntext/plain=k;\n")
        self.associations.associate(path, "org.medleyos.open.desktop", names)
        content = path.read_text(encoding="utf-8")
        self.assertIn("application/x-rpm=org.medleyos.open.desktop;old.desktop;\n", content)
        self.assertIn("text/plain=k;\n", content)
        for name in names:
            self.assertIn(f"\n{name}=org.medleyos.open.desktop;", content)

    @needs("update-mime-database", "gio")
    @unittest.skipUnless(FREEDESKTOP.is_file(), "shared-mime-info is not installed")
    def test_types_of_the_files(self):
        """With the list of freedesktop.org, each file gets one of our types."""
        packages = self.home / "share/mime/packages"
        packages.mkdir(parents=True)
        shutil.copy(FREEDESKTOP, packages)
        shutil.copy(SHARE / "mime/packages/medleyos.xml", packages)
        subprocess.run(["update-mime-database", str(packages.parent)], check=True)
        names = self.associations.types(SHARE / "applications/org.medleyos.open.desktop")
        runs = (packages.parent / "subclasses").read_text(encoding="utf-8")
        for name, content in (
                ("a.exe", pe()), ("B.EXE", pe()), ("a.msi", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"),
                ("a.apk", apk("org.example.app")), ("a.deb", b"!<arch>\ndebian-binary"),
                ("a.rpm", b"\xed\xab\xee\xdb"), ("a.flatpakref", b"[Flatpak Ref]\n"),
                ("a.flatpak", b"flatpak\0"), ("a.AppImage", b"\x7fELF\x02\x01\x01\0AI\x02"),
                ("without-extension", b"\x7fELF\x02\x01\x01\0AI\x02")):
            with self.subTest(name=name):
                path = self.file(name, content)
                environment = {**os.environ, "XDG_DATA_HOME": str(self.home / "none"),
                               "XDG_DATA_DIRS": str(self.home / "share"), "LC_ALL": "C"}
                output = subprocess.run(["gio", "info", "-a", "standard::content-type", str(path)],
                                        env=environment, capture_output=True, text=True,
                                        check=True).stdout
                found = output.rsplit("content-type: ", 1)[1].strip()
                self.assertIn(found, names)
                # Dolphin asks before opening the types derived from this one.
                self.assertNotIn(f"{found} application/x-executable", runs)


if __name__ == "__main__":
    unittest.main()
