"""Android apps (.apk), in Waydroid."""

import re
import subprocess
import time

from . import desktop, formats
from .desktop import Failure, _

ANDROID = "/usr/bin/medleyos-android"
FIRST_SETUP = "/usr/libexec/medleyos-android-first-setup"
STARTING = 180   # seconds that Android can take to start
INSTALLING = 180  # ... and to install a large app


def status():
    """The key=value lines of `medleyos-android status --machine`."""
    code, output = desktop.run([ANDROID, "status", "--machine"])
    if code != 0:
        raise Failure(_("Waydroid, which runs Android apps, is not working."))
    return dict(line.split("=", 1) for line in output.splitlines() if "=" in line)


def ensure_android():
    """Sets up Android the first time. Returns its status."""
    state = status()
    if state.get("android") == "yes":
        return state
    with desktop.lock("android"):
        state = status()
        if state.get("android") == "yes":
            return state
        with desktop.Progress(_("Preparing Android")) as progress:
            text = _("Only the first time. It downloads more than 1 GB.")
            progress.update(text)
            # Two downloads. The first one is most of the total.
            parts = {"system": (0, 80), "vendor": (80, 15), "configure": (95, 0)}
            step = ["system"]

            def on_line(line):
                key, _sign, value = line.partition("=")
                if key == "step" and value in parts:
                    step[0] = value
                elif key == "progress" and value.isdigit():
                    start, size = parts[step[0]]
                    progress.update(text, start + size * int(value) // 100)

            code, output = desktop.run(["pkexec", FIRST_SETUP], on_line)
        if code != 0:
            lines = output.strip().splitlines()
            # The last line of medleyos-android explains why.
            raise Failure(_("Could not prepare Android.") + (" " + lines[-1] if lines else ""),
                          (_("Open the Settings"), ["systemsettings", "kcm_medleyos_android"]))
        return status()


def packages():
    """The installed packages, or None if Android is not running."""
    try:
        output = subprocess.run(["waydroid", "app", "list"], capture_output=True, text=True,
                                errors="replace", timeout=30, check=False).stdout
    except (OSError, subprocess.TimeoutExpired):
        return None
    return set(re.findall(r"^packageName: (\S+)", output, re.MULTILINE)) or None


def start_session():
    """Starts Android if it is not running. Returns its packages."""
    found = packages()
    if found:
        return found
    with desktop.Progress(_("Starting Android")):
        subprocess.Popen(["waydroid", "session", "start"], stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
        limit = time.monotonic() + STARTING
        while time.monotonic() < limit:
            time.sleep(2)
            found = packages()
            if found:
                return found
    raise Failure(_("Android did not start. Restart the computer and open the file again."))


def menu_file(package):
    """The menu entry that Waydroid makes for each app."""
    return desktop.MENU / f"waydroid.{package}.desktop"


def check(apk, state, name):
    """Stops if the app cannot work on this computer."""
    works = {"x86_64", "x86"} | ({"arm64-v8a"} if state.get("arm") == "yes" else set())
    if not apk["abis"] or apk["abis"] & works:
        return
    if "arm64-v8a" in apk["abis"]:
        raise Failure(_("%s is only for ARM processors. Turn on the translator of ARM apps in "
                        "System Settings and open it again.") % name,
                      (_("Open the Settings"), ["systemsettings", "kcm_medleyos_android"]))
    raise Failure(_("%s is only for 32-bit ARM processors, and it cannot work on this computer.")
                  % name)


def open_file(path, checksum):
    apk = formats.read_apk(path)
    if not apk:
        raise Failure(_("%s is damaged or is not an Android app. Download it again.") % path.name)
    package = apk["package"]
    app_id = desktop.new_id("android", package)
    known = desktop.load(app_id)
    state = ensure_android()
    check(apk, state, path.name)
    installed = start_session()
    if not (known and known.get("checksum") == checksum and package in installed):
        with desktop.Progress(_("Installing %s") % path.name):
            # Waydroid does not say if it failed: it only asks Android.
            entry = menu_file(package)
            before = entry.stat().st_mtime_ns if entry.exists() else 0
            desktop.run(["waydroid", "app", "install", str(path)])
            limit = time.monotonic() + INSTALLING
            while package not in (packages() or ()):
                if time.monotonic() > limit:
                    raise Failure(_("Android did not accept %s. It may need a newer version of "
                                    "Android.") % path.name)
                time.sleep(2)
            for _attempt in range(10):  # Waydroid makes the entry a moment later
                if entry.exists() and entry.stat().st_mtime_ns != before:
                    break
                time.sleep(1)
        name = package
        if entry.exists():
            content = entry.read_text(encoding="utf-8")
            found = re.search(r"^Name=(.+)", content, re.MULTILINE)
            name = found[1] if found else package
            # Waydroid keeps what others add to its entries.
            desktop.write(entry, desktop.add_uninstall(content, app_id))
        desktop.save({"id": app_id, "kind": "android", "name": name, "package": package,
                      "checksum": checksum, "source": path.name,
                      "icon": str(desktop.DATA / f"waydroid/data/icons/{package}.png")})
        desktop.refresh_menu()
    run_app({"package": package})


def run_app(app):
    subprocess.run(["waydroid", "app", "launch", app["package"]], stdin=subprocess.DEVNULL,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)


def remove(app):
    if status().get("android") == "yes" and app["package"] in start_session():
        desktop.run(["waydroid", "app", "remove", app["package"]])
        limit = time.monotonic() + 30
        while app["package"] in (packages() or ()):
            if time.monotonic() > limit:
                raise Failure(_("Android did not remove %s.") % app["name"])
            time.sleep(1)
    menu_file(app["package"]).unlink(missing_ok=True)
    desktop.forget(app)
