"""The list of installed apps, their menu entries, and what the user sees."""

import fcntl
import gettext
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from xml.sax.saxutils import escape as escape_xml

DATA = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
STATE = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state") / "medleyos"
MENU = DATA / "applications"
CONFIG = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
APPS = DATA / "medleyos/apps"    # one .json file for each installed app
ICONS = DATA / "medleyos/icons"
LOG = STATE / "open.log"         # what the programs printed the last time
COMMAND = "/usr/bin/medleyos-open"

# The texts are translated in the catalog of the "Installed Apps" page
# (files/src/kcm_medleyos_apps/po).
_ = gettext.translation("kcm_medleyos_apps", "/usr/share/locale", fallback=True).gettext


class Failure(Exception):
    """An error with a text for the user. button: (text, command) or None."""

    def __init__(self, text, button=None):
        super().__init__(text)
        self.button = button


# --- What the user sees ---

def notify(title, text="", icon="medleyos-logo", button=None):
    """Shows a notification. With a button, waits until it is closed."""
    print(f"{title}. {text}" if text else title, flush=True)
    command = ["notify-send", "--app-name=MedleyOS", f"--icon={icon}",
               "--hint=string:desktop-entry:org.medleyos.open"]
    if button:
        command += ["--expire-time=30000", f"--action=default={button[0]}",
                    f"--action=open={button[0]}"]
    try:
        # "--": a name can start with a dash.
        result = subprocess.run([*command, "--", title, text], stdout=subprocess.PIPE,
                                text=True, check=False)
    except OSError:
        return
    if button and result.stdout.strip() in ("default", "open"):
        subprocess.Popen(button[1], start_new_session=True)


def ask(title, text, button):
    """A question with a Cancel button. False if there is nobody to ask."""
    try:
        return subprocess.run(["kdialog", "--title", title, "--icon", "medleyos-logo",
                               "--continue-label", button,
                               "--warningcontinuecancel", text], check=False).returncode == 0
    except OSError:
        return False


class Progress:
    """A task in the notifications of Plasma, as when Dolphin copies a file.

    It asks nothing and disappears by itself. If this program stops, Plasma
    removes it. Without Plasma, it only prints.
    """

    def __init__(self, title):
        self.title = title
        self.view = None
        self.last = None
        print(title, flush=True)
        try:
            from gi.repository import Gio, GLib
            self.glib = GLib
            self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            hints = {"immediate": GLib.Variant("b", True),
                     "application-display-name": GLib.Variant("s", "MedleyOS"),
                     "application-icon-name": GLib.Variant("s", "medleyos-logo")}
            self.view = self.bus.call_sync(
                "org.kde.kuiserver", "/JobViewServer", "org.kde.JobViewServerV2", "requestView",
                GLib.Variant("(sia{sv})", ("org.medleyos.open", 0, hints)), None,
                Gio.DBusCallFlags.NONE, 5000, None).unpack()[0]
        except Exception as error:  # no GLib, no session bus or no Plasma
            print(f"No progress view: {error}", file=sys.stderr)
        self.update()

    def _call(self, method, value):
        if self.view:
            try:
                self.bus.call_sync("org.kde.kuiserver", self.view, "org.kde.JobViewV3", method,
                                   value, None, 0, 5000, None)
            except self.glib.Error as error:
                print(f"No progress view: {error}", file=sys.stderr)
                self.view = None

    def update(self, text="", percent=None):
        if (text, percent) == self.last:
            return
        self.last = (text, percent)
        if self.view:
            values = {"title": self.glib.Variant("s", self.title),
                      "infoMessage": self.glib.Variant("s", text)}
            if percent is not None:
                values["percent"] = self.glib.Variant("u", percent)
            self._call("update", self.glib.Variant("(a{sv})", (values,)))

    def close(self):
        # As if the user had cancelled it (KIO::ERR_USER_CANCELED): Plasma
        # removes it without a "finished" notification. The launcher shows its
        # own one if there is something to say.
        if self.view:
            self._call("terminate", self.glib.Variant("(usa{sv})", (1, "", {})))
            self.view = None

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


# --- Running other programs ---

def run(command, on_line=None, stdin=None):
    """Runs a command and returns (exit code, output). The output goes to LOG.

    on_line gets each line while the command works.
    """
    STATE.mkdir(parents=True, exist_ok=True)
    lines = []
    with open(LOG, "a", encoding="utf-8") as log:
        if log.tell() > 1024 * 1024:
            log.truncate(0)
        log.write(f"$ {' '.join(map(str, command))}\n")
        try:
            with subprocess.Popen(command, stdin=subprocess.PIPE if stdin else subprocess.DEVNULL,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  text=True, errors="replace") as process:
                if stdin:
                    process.stdin.write(stdin)
                    process.stdin.close()
                for line in process.stdout:
                    log.write(line)
                    log.flush()
                    lines.append(line)
                    del lines[:-2000]
                    if on_line:
                        on_line(line.rstrip("\n"))
        except OSError as error:
            log.write(f"{error}\n")
            return 127, str(error)
        log.write(f"[exit code {process.returncode}]\n")
    return process.returncode, "".join(lines)


@contextmanager
def lock(name):
    """Only one process at a time creates or changes the same thing."""
    STATE.mkdir(parents=True, exist_ok=True)
    with open(STATE / f"{name}.lock", "w", encoding="ascii") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


# --- The list of apps ---

def digest(path):
    checksum = hashlib.sha256()
    with open(path, "rb") as handle:
        while block := handle.read(1024 * 1024):
            checksum.update(block)
    return checksum.hexdigest()


def new_id(kind, name):
    """An id that is safe in file names and menu entries."""
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40] or "app"
    return f"{kind}-{slug}-{hashlib.sha256(name.encode()).hexdigest()[:6]}"


def write(path, content):
    """Replaces a file in one step."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, prefix=".", delete=False,
                                     encoding="utf-8") as handle:
        handle.write(content)
    os.chmod(handle.name, 0o644)
    os.replace(handle.name, path)


def save(app):
    write(APPS / f"{app['id']}.json", json.dumps(app, indent=1, ensure_ascii=False) + "\n")


def load(app_id):
    """An app of the list, or None."""
    if not re.fullmatch(r"[a-z0-9.-]+", app_id):
        return None
    try:
        app = json.loads((APPS / f"{app_id}.json").read_text(encoding="utf-8"))
        return app if app["id"] == app_id and app["kind"] and app["name"] else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def apps(kind=None):
    found = [load(path.stem) for path in sorted(APPS.glob("*.json"))]
    found = [app for app in found if app and kind in (None, app["kind"])]
    return sorted(found, key=lambda app: app["name"].casefold())


def forget(app):
    """Removes an app from the list, with its menu entries and icons."""
    for name in app.get("menu", []):
        (MENU / name).unlink(missing_ok=True)
    for name in app.get("icons", []):
        (ICONS / name).unlink(missing_ok=True)
    (APPS / f"{app['id']}.json").unlink(missing_ok=True)
    if app["kind"] == "flatpak":
        write_flatpak_section()
    refresh_menu()


def refresh_menu():
    try:
        subprocess.run(["update-desktop-database", "-q", str(MENU)], check=False)
    except OSError:
        pass


# --- Menu entries ---

def escape(text):
    """A text for a value of a .desktop file."""
    text = "".join(" " if ord(letter) < 32 else letter for letter in text)
    return text.replace("\\", "\\\\").strip()


def uninstall_action(app_id):
    return ("[Desktop Action medleyos-uninstall]\n"
            "Name=Uninstall\n"
            "Name[es]=Desinstalar\n"
            "Icon=edit-delete\n"
            f"Exec={COMMAND} remove --ask {app_id}\n")


# Categories of the Linux and Windows sections of the application menu
# (/etc/xdg/menus/applications-merged/medleyos.menu). The Android section uses
# the category that Waydroid gives to its entries.
SECTIONS = {"windows": "X-MedleyOS-Windows", "deb": "X-MedleyOS-Linux", "rpm": "X-MedleyOS-Linux"}


def add_section(content, kind):
    """Puts a menu entry in the section of its system. It keeps its other categories."""
    section = SECTIONS[kind]
    head, separator, rest = content.partition("\n[Desktop Action")
    if section in head:
        return content
    lines = head.rstrip("\n").split("\n")
    for index, line in enumerate(lines):
        if line.startswith("Categories="):
            lines[index] = line.rstrip(";") + f";{section};"
            break
    else:
        lines.append(f"Categories={section};")
    return "\n".join(lines) + "\n" + separator + rest


def write_flatpak_section():
    """The Flatpak apps that were opened from a file, in the Linux section.

    Their menu entries belong to Flatpak, so a menu file of the user names them.
    """
    path = CONFIG / "menus/applications-merged/medleyos-flatpaks.menu"
    names = [app["package"] for app in apps("flatpak")]
    if not names:
        path.unlink(missing_ok=True)
        return
    write(path, """<!DOCTYPE Menu PUBLIC "-//freedesktop//DTD Menu 1.0//EN"
"http://www.freedesktop.org/standards/menu-spec/1.0/menu.dtd">
<!-- Written by medleyos-open -->
<Menu>
  <Name>Applications</Name>
  <Menu>
    <Name>MedleyOS Linux</Name>
    <Include>
""" + "".join(f"      <Filename>{escape_xml(name)}.desktop</Filename>\n" for name in names)
          + """    </Include>
  </Menu>
</Menu>
""")


def sort_menu():
    """Puts in their section the apps installed before there were sections."""
    for app in apps():
        for name in app.get("menu", []) if app["kind"] in SECTIONS else []:
            path = MENU / name
            try:
                content = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            sorted_content = add_section(content, app["kind"])
            if sorted_content != content:
                write(path, sorted_content)
    write_flatpak_section()
    refresh_menu()


def entry(app_id, name, command, icon, wm_class="", uninstall=True):
    """The menu entry of a Windows program, which medleyos-open starts."""
    return ("[Desktop Entry]\n"
            "Type=Application\n"
            f"Name={escape(name)}\n"
            f"Exec={command}\n"
            f"Icon={escape(icon)}\n"
            "Terminal=false\n"
            f"Categories={SECTIONS['windows']};\n"
            + (f"StartupWMClass={escape(wm_class)}\n" if wm_class else "")
            + ("Actions=medleyos-uninstall;\n" if uninstall else "")
            + f"X-MedleyOS-App={app_id}\n"
            + (f"\n{uninstall_action(app_id)}" if uninstall else ""))


def add_uninstall(content, app_id):
    """Adds "Uninstall" to the right click menu of an entry made by others."""
    if "[Desktop Action medleyos-uninstall]" in content:
        return content
    head, separator, rest = content.partition("\n[Desktop Action")
    lines = head.rstrip("\n").split("\n")
    for index, line in enumerate(lines):
        if line.startswith("Actions="):
            lines[index] = line.rstrip(";") + ";medleyos-uninstall;"
            break
    else:
        lines.append("Actions=medleyos-uninstall;")
    lines.append(f"X-MedleyOS-App={app_id}")
    return ("\n".join(lines) + "\n" + (separator + rest).rstrip("\n") + "\n\n"
            + uninstall_action(app_id))
