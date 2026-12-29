"""Logic of medleyos-android, medleyos-winboat and medleyos-update-notify."""

import contextlib
import hashlib
import io
import os
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from helpers import BIN, load

android = load(BIN / "medleyos-android")
winboat = load(BIN / "medleyos-winboat")
notify = load(BIN / "medleyos-update-notify")


class AndroidTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def graphics(self, *drivers):
        drm = self.folder / "drm"
        for number, driver in enumerate(drivers):
            target = self.folder / "drivers" / driver
            target.mkdir(parents=True, exist_ok=True)
            device = drm / f"renderD{128 + number}" / "device"
            device.mkdir(parents=True)
            (device / "driver").symlink_to(target)
        return drm

    def test_rendering(self):
        self.assertEqual(android.rendering(self.graphics("nvidia")), "software")
        self.assertEqual(android.rendering(self.folder / "missing"), "software")

    def test_rendering_in_a_virtual_machine(self):
        # What a QEMU virtual machine shows: the driver of the PCI device.
        self.assertEqual(android.rendering(self.graphics("virtio-pci")), "software")

    def test_rendering_with_two_cards(self):
        self.assertEqual(android.rendering(self.graphics("nvidia", "amdgpu")), "hardware")

    def test_software_rendering_is_added_and_removed(self):
        path = self.folder / "waydroid.cfg"
        path.write_text("[waydroid]\nsystem_ota = https://x/GAPPS.json\n\n"
                        "[properties]\npersist.waydroid.width = 50%\n")
        self.assertTrue(android.set_properties("software", path))
        self.assertFalse(android.set_properties("software", path))
        config = android.read_config(path)
        self.assertEqual(config["properties"]["ro.hardware.egl"], "swiftshader")
        self.assertEqual(config["properties"]["ro.hardware.gralloc"], "default")
        self.assertTrue(android.has_google(config))
        self.assertTrue(android.set_properties("hardware", path))
        self.assertEqual(dict(android.read_config(path)["properties"]),
                         {"persist.waydroid.width": "50%", "persist.waydroid.multi_windows": "true"})

    def test_a_choice_about_windows_is_kept(self):
        path = self.folder / "waydroid.cfg"
        path.write_text("[properties]\npersist.waydroid.multi_windows = false\n")
        self.assertFalse(android.set_properties("hardware", path))

    def test_a_repeated_line_does_not_lose_the_configuration(self):
        path = self.folder / "waydroid.cfg"
        path.write_text("[waydroid]\narch = x86_64\n\n[properties]\n"
                        + "ro.hardware.egl = swiftshader\n" * 2)
        self.assertTrue(android.set_properties("software", path))
        self.assertEqual(android.read_config(path)["waydroid"]["arch"], "x86_64")
        self.assertEqual(path.read_text().count("ro.hardware.egl"), 1)

    def test_progress(self):
        lines = [
            "[12:00:00] Downloading https://example.org/images/system/lineage/a-GAPPS.zip",
            "[Downloading]   0.0 MB/800.0 MB       0 kB/s(approx.) ",
            "[Downloading] 200.0 MB/800.0 MB     9.5 MB/s(approx.) ",
            "[Downloading] 201.0 MB/800.0 MB     9.5 MB/s(approx.) ",
            "[12:01:00] Validating system image",
            "[12:02:00] Downloading https://example.org/images/vendor/waydroid/b.zip",
            "[Downloading] 190.0 MB/190.0 MB     9.5 MB/s(approx.) ",
        ]
        output = io.StringIO()
        progress = android.Progress(machine=True)
        with contextlib.redirect_stdout(output):
            for line in lines:
                progress.feed(line)
        self.assertEqual(output.getvalue().split(), [
            "step=system", "progress=0", "progress=25", "step=vendor", "progress=100"])

    def run_setup(self, waydroid):
        """Runs setup with a stand-in for waydroid. Returns (exit code, output)."""
        programs = self.folder / "bin"
        programs.mkdir()
        for name, body in {"waydroid": waydroid, "systemctl": "", "restorecon": ""}.items():
            (programs / name).write_text(f"#!/bin/sh\n{body}\n")
            (programs / name).chmod(0o755)
        work = self.folder / "work"
        output, code = io.StringIO(), 0
        with mock.patch.multiple(android, WORK=work, CONFIG=work / "waydroid.cfg", FREE_SPACE=0,
                                 rendering=lambda: "hardware"), \
                mock.patch.object(android.pwd, "getpwall", return_value=[]), \
                mock.patch.dict(os.environ, PATH=f"{programs}:{os.environ['PATH']}",
                                WORK=str(work)), \
                contextlib.redirect_stdout(output):
            try:
                android.setup(google=False, machine=True)
            except SystemExit as stop:
                code = stop.code
        return code, output.getvalue().splitlines()

    def test_setup_gives_the_download_channels(self):
        # Fedora's package has no default channels. Without them, waydroid
        # shows this error, creates nothing and ends with exit code 0.
        code, lines = self.run_setup("""
case "$*" in
*"--system_channel https://"*"--vendor_channel https://"*)
    mkdir "$WORK/rootfs"; echo "[waydroid]" > "$WORK/waydroid.cfg" ;;
*) echo "[12:00:00] ERROR: You must provide 'System OTA' and 'Vendor OTA' URLs." ;;
esac""")
        self.assertEqual((code, lines), (0, ["step=configure"]))

    def test_removes_what_google_apps_leave(self):
        # Updates of Google Apps make Android without them restart forever.
        home = self.folder.resolve() / "home"
        data = home / ".local/share/waydroid/data"
        gone = ["app/~~a==/com.google.android.gms-x==", "app/~~b==/com.android.vending-x==",
                "data/com.google.android.gms", "user_de/0/com.android.vending"]
        kept = ["app/~~c==/org.example.game-x==", "data/org.example.game",
                "app/~~d==/com.google.android.youtube-x==", "data/com.android.providers.contacts"]
        for name in gone + kept:
            (data / name).mkdir(parents=True)
        android.remove_google_parts(home)
        self.assertEqual([name for name in gone + kept if (data / name).exists()], kept)

    def test_removes_google_parts_only_inside_the_home_folder(self):
        home = self.folder.resolve() / "home"
        (home / ".local/share/waydroid").mkdir(parents=True)
        other = self.folder / "other"
        (other / "data/com.google.android.gms").mkdir(parents=True)
        (home / ".local/share/waydroid/data").symlink_to(other)
        android.remove_google_parts(home)
        self.assertTrue((other / "data/com.google.android.gms").exists())

    def test_setup_that_fails_keeps_the_version(self):
        # Waydroid writes the address of the new version before it downloads.
        work = self.folder / "work"
        (work / "rootfs").mkdir(parents=True)
        old = "system_ota = https://x/GAPPS.json\nsystem_datetime = 5\nvendor_datetime = 7\n"
        (work / "waydroid.cfg").write_text("[waydroid]\n" + old)
        code, _lines = self.run_setup("""
printf '[waydroid]\\nsystem_ota = https://x/VANILLA.json\\nsystem_datetime = 0\\n' > "$WORK/waydroid.cfg"
echo "[12:00:00] ERROR: Command failed"; exit 1""")
        self.assertEqual(code, 1)
        config = android.read_config(work / "waydroid.cfg")
        self.assertTrue(android.has_google(config))
        self.assertEqual(config["waydroid"]["system_datetime"], "5")

    def test_setup_downloads_the_same_version_again(self):
        work = self.folder / "work"
        (work / "rootfs").mkdir(parents=True)
        (work / "waydroid.cfg").write_text(
            "[waydroid]\nsystem_ota = https://x/VANILLA.json\nsystem_datetime = 5\n")
        code, _lines = self.run_setup(
            'case "$1" in init) cp "$WORK/waydroid.cfg" "$WORK/seen" ;; esac')
        self.assertEqual(code, 0)
        self.assertIn("system_datetime = 0", (work / "seen").read_text())

    def test_setup_without_a_connection(self):
        code, lines = self.run_setup(
            'echo "[12:00:00] ERROR: Failed to get system OTA channel: https://x, error: -2"; exit 1')
        self.assertEqual(code, 1)
        self.assertIn("internet connection and try again", lines[-1])

    def test_setup_does_not_blame_the_connection_for_other_errors(self):
        for error in ['Binder node "binder" for waydroid not found',
                      "Failed to get system OTA channel: https://x, error: 522"]:
            self.assertFalse(android.is_connection_error(error))
        code, lines = self.run_setup("echo '[12:00:00] ERROR: Binder node not found'; exit 1")
        self.assertEqual(code, 1)
        self.assertEqual(lines[0], "detail=Binder node not found")
        self.assertIn("could not set up Android", lines[-1])

    ARCHIVE = {"teto-a13/system/lib64/libberberis_arm64.so": b"bridge",
               "teto-a13/system/lib64/arm64/libc.so": b"libc",
               "teto-a13/system/bin/arm64/linker64": b"linker",
               "teto-a13/LICENSE.teto": b"license", "teto-a13/NOTICE": b"notice",
               "teto-a13/README.md": b"not installed"}

    def run_arm(self, on, version="13", data=None, config=None):
        """Runs "arm on" or "arm off" with stand-ins. Returns (exit code, output)."""
        file = io.BytesIO()
        with zipfile.ZipFile(file, "w") as archive:
            for name, content in self.ARCHIVE.items():
                archive.writestr(name, content)
        programs, work = self.folder / "bin", self.folder / "work"
        programs.mkdir(exist_ok=True)
        (work / "rootfs").mkdir(parents=True, exist_ok=True)
        if config or not (work / "waydroid.cfg").exists():
            (work / "waydroid.cfg").write_text(
                config or "[waydroid]\nmount_overlays = True\n\n[properties]\nmine = 1\n")
        for name in ("waydroid", "systemctl", "restorecon", "debugfs"):
            body = f"echo ro.build.version.release={version}" if name == "debugfs" else ""
            (programs / name).write_text(f"#!/bin/sh\n{body}\n")
            (programs / name).chmod(0o755)
        output, code = io.StringIO(), 0
        with mock.patch.multiple(android, WORK=work, CONFIG=work / "waydroid.cfg",
                                 ARM_SHA256=hashlib.sha256(file.getvalue()).hexdigest()), \
                mock.patch.object(android.urllib.request, "urlopen",
                                  return_value=io.BytesIO(data or file.getvalue())), \
                mock.patch.dict(os.environ, PATH=f"{programs}:{os.environ['PATH']}"), \
                contextlib.redirect_stdout(output):
            try:
                android.arm(on)
            except SystemExit as stop:
                code = stop.code
        return code, output.getvalue()

    def test_arm_on_and_off(self):
        overlay = self.folder / "work" / "overlay" / "system"
        overlay.mkdir(parents=True)
        (overlay / "other").write_text("of the user")
        path = self.folder / "work" / "waydroid.cfg"
        self.assertEqual(self.run_arm(True)[0], 0)
        self.assertTrue(android.has_arm(android.read_config(path)))
        self.assertEqual((overlay / "lib64/arm64/libc.so").read_bytes(), b"libc")
        self.assertEqual((overlay / "bin/arm64/linker64").stat().st_mode & 0o777, 0o755)
        self.assertFalse((self.folder / "work/overlay/README.md").exists())
        self.assertEqual(self.run_arm(False)[0], 0)
        self.assertEqual(dict(android.read_config(path)["properties"]), {"mine": "1"})
        self.assertEqual([f.name for f in overlay.rglob("*") if f.is_file()], ["other"])
        self.assertFalse((overlay / "bin/arm64").exists())

    def test_arm_changes_nothing_when_it_cannot_work(self):
        other = "[properties]\nro.dalvik.vm.native.bridge = libhoudini.so\n"
        for options in ({"version": "16"}, {"data": b"damaged"}, {"config": other},
                        {"config": "[waydroid]\nmount_overlays = False\n"}):
            with self.subTest(options):
                self.assertEqual(self.run_arm(True, **options)[0], 1)
                self.assertFalse((self.folder / "work" / "overlay").exists())
                (self.folder / "work" / "waydroid.cfg").unlink()

    def test_setup_turns_arm_off_with_another_android(self):
        self.assertEqual(self.run_arm(True)[0], 0)
        shutil.rmtree(self.folder / "bin")
        with mock.patch.object(android, "android_version", return_value="16"):
            self.assertEqual(self.run_setup("")[0], 0)
        work = self.folder / "work"
        self.assertFalse(android.has_arm(android.read_config(work / "waydroid.cfg")))
        self.assertFalse((work / "medleyos-arm").exists())


class WinboatTest(unittest.TestCase):
    def test_memory(self):
        self.assertAlmostEqual(winboat.memory_gb("MemTotal:       16777216 kB\nMemFree: 1 kB\n"), 16)
        self.assertEqual(winboat.memory_gb(""), 0)

    def test_download_gives_the_checksum_and_the_progress(self):
        content = b"x" * (3 * 1024 * 1024)
        response = io.BytesIO(content)
        response.headers = {"Content-Length": str(len(content))}
        target, seen = io.BytesIO(), []
        with mock.patch.object(winboat.urllib.request, "urlopen", return_value=response):
            checksum = winboat.download("https://example.org", target, seen.append)
        self.assertEqual(target.getvalue(), content)
        self.assertEqual(checksum, hashlib.sha256(content).hexdigest())
        self.assertEqual(seen, [33, 66, 100])

    def test_a_wrong_download_is_not_installed(self):
        with tempfile.TemporaryDirectory() as folder:
            appimage = Path(folder) / "Applications/WinBoat.AppImage"
            with mock.patch.object(winboat, "APPIMAGE", appimage), \
                    mock.patch.object(winboat, "download", return_value="0" * 64), \
                    contextlib.redirect_stdout(io.StringIO()), \
                    self.assertRaises(SystemExit):
                winboat.install(machine=True)
            self.assertEqual(list(appimage.parent.iterdir()), [])


class UpdateNotifyTest(unittest.TestCase):
    def test_only_when_there_is_an_update(self):
        now = 1_800_000_000
        for state in ("current", "ready", "installing", "unknown"):
            self.assertFalse(notify.should_notify({"state": state}, 0, now))
        self.assertFalse(notify.should_notify({}, 0, now))
        self.assertTrue(notify.should_notify({"state": "available"}, 0, now))
        self.assertTrue(notify.should_notify({"state": "available", "kept": "no"}, 0, now))
        # The user went back from that version.
        self.assertFalse(notify.should_notify({"state": "available", "kept": "yes"}, 0, now))

    def test_not_every_day(self):
        now, day = 1_800_000_000, 24 * 3600
        answer = {"state": "available"}
        self.assertFalse(notify.should_notify(answer, now - day, now))
        self.assertTrue(notify.should_notify(answer, now - 3 * day, now))
        # A clock that was wrong does not silence the notices for ever.
        self.assertTrue(notify.should_notify(answer, now + 365 * day, now))


if __name__ == "__main__":
    unittest.main()
