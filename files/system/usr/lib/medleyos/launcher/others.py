"""AppImages, which are run as they are, and Flatpak files."""

import configparser
import os
import re
import stat
import subprocess
import time

from . import desktop
from .desktop import Failure, _

FLATHUB = "https://dl.flathub.org/repo/flathub.flatpakrepo"
X86 = {3, 62}  # ELF machines that this computer runs


# --- AppImage ---

def open_appimage(path):
    with open(path, "rb") as handle:
        head = handle.read(20)
    if int.from_bytes(head[18:20], "little") not in X86:
        raise Failure(_("%s is for another type of processor. Download the version for x86-64 "
                        "(also called amd64).") % path.name)
    # Browsers download it without permission to run. Opening it is the
    # decision to run it, as with the other files (see docs/decisions.md).
    mode = path.stat().st_mode
    if not mode & stat.S_IXUSR:
        try:
            path.chmod(mode | stat.S_IXUSR)
        except OSError:
            pass
    if not os.access(path, os.X_OK):
        raise Failure(_("%s cannot run from this folder. Copy it to your home folder.") % path.name)
    started = time.monotonic()
    code, _output = desktop.run([str(path)])
    # 127 means that AppImage could not be mounted or a library is missing.
    if code in (126, 127) and time.monotonic() - started < 20:
        code, _output = desktop.run([str(path), "--appimage-extract-and-run"])
        if code in (126, 127):
            raise Failure(_("%s does not work") % path.name + ".")


# --- Flatpak ---

def flatpaks():
    """{(app, installation): name} of the installed Flatpak apps."""
    output = subprocess.run(["flatpak", "list", "--app",
                             "--columns=application,installation,name"],
                            capture_output=True, text=True, check=False).stdout
    found = {}
    for line in output.splitlines():
        parts = line.split("\t")
        if len(parts) == 3 and re.fullmatch(r"[\w.-]+", parts[0]):
            found[parts[0], parts[1]] = parts[2]
    return found


def ref_name(path):
    """App of a .flatpakref file, or None."""
    config = configparser.ConfigParser(interpolation=None, strict=False)
    try:
        config.read(path, encoding="utf-8")
        name = config.get("Flatpak Ref", "Name", fallback="")
    except (configparser.Error, UnicodeDecodeError):
        return None
    return name if re.fullmatch(r"[A-Za-z_][\w-]*(\.[\w-]+)+", name) else None


def open_flatpak(path, checksum, kind):
    if kind == "flatpakref":
        name = ref_name(path)
        if not name:
            raise Failure(_("%s is damaged. Download it again.") % path.name)
        if any(app == name for app, _where in flatpaks()):
            return run_flatpak({"package": name})
    for app in desktop.apps("flatpak"):
        if app.get("checksum") == checksum and (app["package"], "user") in flatpaks():
            return run_flatpak(app)
    before = flatpaks()
    with desktop.lock("flatpak"), desktop.Progress(_("Installing %s") % path.name):
        # For this user only: it does not ask for a password. What the app
        # needs to run usually comes from Flathub.
        desktop.run(["flatpak", "remote-add", "--user", "--if-not-exists", "flathub", FLATHUB])
        code, output = desktop.run([
            "flatpak", "install", "--user", "--noninteractive", "--or-update",
            "--from" if kind == "flatpakref" else "--bundle", str(path)])
    if code != 0:
        reasons = [line for line in output.splitlines() if line.lower().startswith("error:")]
        raise Failure(_("%s could not be installed.") % path.name
                      + (" " + reasons[-1] if reasons else ""))
    after = flatpaks()
    news = [key for key in after if key not in before and key[1] == "user"]
    if kind == "flatpakref":
        news = [(name, "user")]
    if news:
        package = news[0][0]
        app = {"id": desktop.new_id("flatpak", package), "kind": "flatpak",
               "name": after.get(news[0]) or package, "package": package, "icon": package,
               "source": path.name, "checksum": checksum}
        desktop.save(app)
        desktop.write_flatpak_section()
        run_flatpak(app)
    else:
        desktop.notify(_("%s is installed") % path.name, _("It is in the application menu."))


def run_flatpak(app):
    desktop.run(["flatpak", "run", app["package"]])


def remove_flatpak(app):
    if (app["package"], "user") in flatpaks():
        code, _output = desktop.run(["flatpak", "uninstall", "--user", "--noninteractive",
                                     app["package"]])
        if code != 0:
            raise Failure(_("%s could not be uninstalled.") % app["name"])
    desktop.forget(app)
