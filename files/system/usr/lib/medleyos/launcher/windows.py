"""Windows programs: in a bottle of Bottles, or in the Windows of WinBoat.

All programs share one bottle, called MedleyOS, which is created the first
time. Bottles shows it too, so its settings can be changed there.

How an installer is recognized: by what it does. The launcher looks at the
Start menu and the desktop of the bottle before and after running a file. If
there are new shortcuts, a program was installed, and each one becomes an
entry of the application menu.

A program that the user takes out of the isolation (see "What the programs can
reach") moves to a bottle of its own. In the functions, "bottle" is the name of
that one, app["bottle"], or None for the bottle of all programs.
"""

import base64
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

from . import bridge, desktop, formats
from .desktop import Failure, _

BOTTLES = "com.usebottles.bottles"
BOTTLE = "MedleyOS"
PREFIX = Path.home() / ".var/app" / BOTTLES / "data/bottles/bottles" / BOTTLE

# The folders of the user that Windows programs can use, besides the folder of
# the file that was opened. Not the whole home folder: see docs/decisions.md.
# When the user isolates these programs (medleyos-protection), they do not get
# them: only EXCHANGE, a folder made for that, which is their drive W:.
FOLDERS = ("xdg-documents", "xdg-download", "xdg-desktop", "xdg-pictures", "xdg-music",
           "xdg-videos")

ISOLATED = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / (
    "medleyos/isolate-windows")  # exists if the user turned it on
EXCHANGE = Path.home() / "Windows"
DRIVE = "w:"
HOME_DRIVE = "h:"  # the home folder, for the programs that are not isolated

# Runs a command of Bottles and stays until every Windows program is closed.
# Flatpak ends everything when the first process ends, and many programs start
# another one and end: launchers, uninstallers, "Open it now" in an installer.
KEEP_OPEN = """"$@"
echo medleyos-launcher: started
running() {
    for link in /proc/[0-9]*/exe; do
        case $(readlink "$link") in */wine*) return 0 ;; esac
    done
    return 1
}
while running; do sleep 2; done"""
MARK = "medleyos-launcher: started"

MSIEXEC = r"C:\windows\system32\msiexec.exe"

# Shortcuts that are not programs to have in the menu.
IGNORED_FILES = (".txt", ".pdf", ".html", ".htm", ".chm", ".hlp", ".url", ".rtf", ".md", ".doc")
IGNORED_NAMES = re.compile(
    r"\b(uninstall|uninst|unins\d*|desinstalar|deinstall\w*|désinstaller|disinstalla|readme|"
    r"license|website|web site|homepage|release notes|changelog)\b", re.IGNORECASE)

# What Wine prints when a program cannot work.
FAILURES = re.compile(r"Unhandled exception|Unhandled page fault|err:module:import_dll|"
                      r"err:module:LdrInitializeThunk|Bad EXE format|ShellExecuteEx|"
                      r"could not load .*status c0")
QUICK = 20  # seconds: a program that ends later than this did open


# --- The bottle ---

def prefix(bottle=None):
    return PREFIX.parent / bottle if bottle else PREFIX


def bottle_ready(bottle=None):
    folder = prefix(bottle)
    return (folder / "bottle.yml").is_file() and (folder / "system.reg").is_file()


def ensure_bottle():
    if subprocess.run(["flatpak", "info", BOTTLES], stdout=subprocess.DEVNULL,
                      stderr=subprocess.DEVNULL, check=False).returncode != 0:
        raise Failure(_("Bottles is not installed yet. MedleyOS installs it by itself a few "
                        "minutes after starting, with an internet connection."))
    if bottle_ready():
        return
    with desktop.lock("windows"):
        if bottle_ready():
            return
        if PREFIX.is_dir():  # left by an attempt that failed
            shutil.rmtree(PREFIX)
        with desktop.Progress(_("Preparing Windows programs")) as progress:
            progress.update(_("Only the first time. It can take several minutes."))
            desktop.run(["flatpak", "run", "--command=bottles-cli", BOTTLES, "new",
                         "--bottle-name", BOTTLE, "--environment", "application"])
        if not bottle_ready():
            raise Failure(_("Could not prepare Windows programs. Check the internet connection "
                            "and open the file again."))


def to_unix(path, bottle=None):
    """File of the bottle for a Windows path, or None. Windows ignores case."""
    match = re.match(r"([A-Za-z]):[\\/]*(.*)$", path)
    places = {"c": prefix(bottle) / "drive_c", "w": EXCHANGE, "z": Path("/")}
    if not match or match[1].lower() not in places:
        return None
    found = places[match[1].lower()]
    for part in re.split(r"[\\/]+", match[2]):
        if part in ("", "."):
            continue
        if part == "..":
            return None
        if not (found / part).exists():
            try:
                part = next(name for name in os.listdir(found) if name.lower() == part.lower())
            except (OSError, StopIteration):
                return None
        found = found / part
    return found


def to_windows(path, bottle):
    """Windows path of a file, which Bottles saves in either of the two forms."""
    if re.match(r"[A-Za-z]:", path):
        return path
    drive = (prefix(bottle) / "drive_c").resolve()
    real = Path(path).resolve()
    if real.is_relative_to(drive):
        return "C:\\" + "\\".join(real.relative_to(drive).parts)
    return "Z:" + str(real).replace("/", "\\")


def expand(path):
    """Replaces the usual variables of a Windows path."""
    values = {"programfiles": r"C:\Program Files", "programfiles(x86)": r"C:\Program Files (x86)",
              "programw6432": r"C:\Program Files", "windir": r"C:\windows",
              "systemroot": r"C:\windows", "systemdrive": "C:", "programdata": r"C:\ProgramData"}
    return re.sub(r"%([^%]+)%", lambda m: values.get(m[1].lower(), m[0]), path)


# --- What an installer leaves ---

def shortcuts(bottle=None):
    """{path inside the bottle: (modification time, size)} of the shortcuts."""
    drive = prefix(bottle) / "drive_c"
    found = {}
    # The Start menu first: a program that is also on the desktop is the same.
    for pattern in ("ProgramData/Microsoft/Windows/Start Menu/**/*.lnk",
                    "users/*/AppData/Roaming/Microsoft/Windows/Start Menu/**/*.lnk",
                    "users/*/Start Menu/**/*.lnk", "users/*/Desktop/*.lnk"):
        for path in sorted(drive.glob(pattern)):
            try:
                status = path.stat()
            except OSError:
                continue
            found[str(path.relative_to(drive))] = (status.st_mtime_ns, status.st_size)
    return found


def read_shortcuts(names, bottle=None):
    """The programs that some shortcuts open, without repeating any."""
    programs = []
    for name in names:
        path = prefix(bottle) / "drive_c" / name
        try:
            link = formats.read_link(path.read_bytes())
        except OSError:
            continue
        if not link:
            continue
        target = expand(link["target"])
        executable = target.replace("\\", "/").rsplit("/", 1)[-1]
        if (target.lower().endswith(IGNORED_FILES) or IGNORED_NAMES.search(path.stem)
                or re.match(r"unins\w*\d*\.exe$", executable, re.IGNORECASE)):
            continue
        program = {"name": path.stem, "target": target, "arguments": link["arguments"],
                   "folder": expand(link["folder"]), "icon": expand(link["icon"]),
                   "shortcuts": [name]}
        same = [p for p in programs if (p["target"].lower(), p["arguments"])
                == (target.lower(), program["arguments"])]
        if same:
            same[0]["shortcuts"].append(name)
        else:
            programs.append(program)
    return programs


def read_registry(text):
    """{key: values} of the installed programs in a registry file of Wine."""
    found, values = {}, None
    for line in text.splitlines():
        if line.startswith("["):
            key = line[1:line.rfind("]")].replace("\\\\", "\\")
            match = re.search(r"\\CurrentVersion\\Uninstall\\([^\\]+)$", key, re.IGNORECASE)
            values = found.setdefault(match[1], {}) if match else None
        elif values is not None:
            match = re.match(r'"((?:[^"\\]|\\.)*)"=(?:str\(\d\):)?"((?:[^"\\]|\\.)*)"$', line)
            if match:
                values[match[1]] = _unescape(match[2])
    return {key: values for key, values in found.items() if values.get("DisplayName")}


def _unescape(text):
    """Undoes the escapes of Wine: \\\\, \\", \\0 and \\x followed by hexadecimal."""
    def replace(match):
        if match[1]:
            return chr(int(match[1], 16))
        return {"0": "", "n": "\n", "r": "\r", "t": "\t"}.get(match[2], match[2])
    return re.sub(r"\\(?:x([0-9a-fA-F]{1,4})|(.))", replace, text)


def installed_programs(bottle=None):
    found = {}
    for name in ("system.reg", "user.reg"):
        try:
            found.update(read_registry((prefix(bottle) / name).read_text("utf-8", errors="replace")))
        except OSError:
            pass
    return found


def uninstaller(values, bottle=None):
    """(program, arguments) that remove a program without asking, or None."""
    msi = re.search(r"msiexec(?:\.exe)?\"?\s+/[xi]\s*(\{[0-9a-f-]+\})",
                    values.get("UninstallString", ""), re.IGNORECASE)
    if msi:
        return MSIEXEC, f"/x {msi[1]} /qn"
    quiet = values.get("QuietUninstallString")
    command = expand(quiet or values.get("UninstallString") or "")
    # The path can have spaces and no quotes, so try each ".exe".
    quoted = re.match(r'"([^"]+)"\s*(.*)$', command)
    choices = [quoted.groups()] if quoted else [
        (command[:match.end()], command[match.end():].strip())
        for match in re.finditer(r"\.exe\b", command, re.IGNORECASE)]
    for program, arguments in choices:
        path = to_unix(program, bottle)
        if path and path.is_file():
            if not quiet and formats.Program(path).installer() == "NSIS":
                arguments = f"{arguments} /S".strip()
            return program, arguments
    return None


def save_icon(app_id, number, program, bottle=None):
    """Copies the icon of a program for the menu. Returns its file name."""
    icon, _comma, _index = program["icon"].partition(",")
    for name in (icon, program["target"]):
        path = to_unix(name, bottle) if name else None
        if not path or not path.is_file():
            continue
        if path.suffix.lower() == ".ico":
            found = (".ico", path.read_bytes())
        else:
            found = formats.Program(path).icon()
        if found:
            file = f"{app_id}-{number}{found[0]}"
            desktop.ICONS.mkdir(parents=True, exist_ok=True)
            (desktop.ICONS / file).write_bytes(found[1])
            return file
    return None


def register(before, registry, source, checksum, bottle=None):
    """Adds to the menu what a program installed. Returns the new apps.

    It can be called twice: when the installer ends, and when Wine closes and
    has written its registry.
    """
    after = shortcuts(bottle)
    changed = [name for name, state in after.items() if before.get(name) != state]
    programs = read_shortcuts(changed, bottle)
    if not programs:
        return []
    now = installed_programs(bottle)
    news = [key for key, values in now.items() if registry.get(key) != values]
    # Only those of the same bottle: an isolated program that makes a shortcut
    # called like another one must not take its place.
    known = [app for app in desktop.apps("windows") if app.get("bottle") == bottle]
    owners = [app for app in known if any(
        name in changed for program in app["programs"] for name in program["shortcuts"])]
    app = owners[0] if owners else None
    entry = pick_registry(now, news, programs)
    if app and entry and len(app["programs"]) > 1:
        # The first call was before Wine wrote the name of the group.
        app["registry"] = entry
        app["name"] = title(app, now)
    if app is None:
        name = now[entry]["DisplayName"] if entry else programs[0]["name"]
        # "7-Zip 26.01 (x64)" is the name of a version, not of the program.
        if len(programs) == 1:
            name = programs[0]["name"]
        app = {"id": desktop.new_id("windows", name), "kind": "windows", "name": name}
        if bottle:
            app["bottle"] = bottle
        same = desktop.load(app["id"])
        if same and same.get("bottle") != bottle:
            app["id"] = desktop.new_id("windows", f"{name} {bottle or BOTTLE}")
    fresh = app.get("programs") is None
    if not fresh:
        # An update can leave part of the shortcuts as they were.
        kept = [p for p in app["programs"]
                if any(name in after and name not in changed for name in p["shortcuts"])
                and p["target"].lower() not in {q["target"].lower() for q in programs}]
        programs += kept
    app["source"] = source
    if checksum:
        app["checksum"] = checksum
    if entry:
        app["registry"] = entry
    write_entries(app, programs)
    return [app] if fresh else []


def title(app, registry=None):
    """The name of an app. When an installer brings several programs, such as
    PuTTY, it is the one of the installer and not that of the first program."""
    names = [program["name"] for program in app["programs"]]
    if len(names) < 2 or app["name"] not in names or not app.get("registry"):
        return app["name"]
    values = (registry or installed_programs(app.get("bottle"))).get(app["registry"], {})
    return values.get("DisplayName") or app["name"]


def write_entries(app, programs):
    """Saves an app with these programs, and its entries of the menu."""
    bottle = app.get("bottle")
    for old in app.get("menu", []):
        (desktop.MENU / old).unlink(missing_ok=True)
    app.update(programs=programs, menu=[], icons=[])
    for number, program in enumerate(programs):
        icon = save_icon(app["id"], number, program, bottle)
        if icon:
            app["icons"].append(icon)
        file = f"medleyos-{app['id']}-{number}.desktop"
        executable = program["target"].replace("\\", "/").rsplit("/", 1)[-1]
        desktop.write(desktop.MENU / file, desktop.entry(
            app["id"], program["name"], f"{desktop.COMMAND} run {app['id']} {number}",
            str(desktop.ICONS / icon) if icon else "application-x-ms-dos-executable",
            executable.lower(), uninstall=not app.get("external")))
        app["menu"].append(file)
    desktop.save(app)
    desktop.refresh_menu()


def pick_registry(now, news, programs):
    """Key of the registry that describes some programs, or None."""
    def score(key):
        folder = now[key].get("InstallLocation", "").strip('"').rstrip("\\").lower()
        icon = now[key].get("DisplayIcon", "").strip('"').split(",")[0].lower()
        name = now[key]["DisplayName"].lower()
        targets = [program["target"].lower() for program in programs]
        return (sum(bool(folder) and target.startswith(folder + "\\") for target in targets) * 4
                + (icon in targets) * 2
                + any(program["name"].lower() in name for program in programs))
    best = max(news, key=score, default=None)
    return best if best and (score(best) or len(news) == 1) else None


# --- What was installed from Bottles ---

HIDDEN = "NoDisplay=true\nX-MedleyOS-Hidden=true"


def bottle_config(folder):
    import yaml  # only the list of programs needs it
    try:
        config = yaml.safe_load((folder / "bottle.yml").read_text(encoding="utf-8"))
        return config if isinstance(config, dict) else {}
    except (OSError, UnicodeDecodeError, yaml.YAMLError):
        return {}


def programs_of(bottle, config):
    """The programs that Bottles shows in a bottle: those that the user added,
    and those of the Start menu."""
    programs = []
    added = config.get("External_Programs")
    for values in added.values() if isinstance(added, dict) else []:
        if isinstance(values, dict) and values.get("path") and not values.get("removed"):
            programs.append({"name": str(values.get("name") or values.get("executable")),
                             "target": to_windows(str(values["path"]), bottle),
                             "arguments": str(values.get("arguments") or ""),
                             "folder": "", "icon": "", "shortcuts": []})
    known = {program["target"].lower() for program in programs}
    programs += [program for program in read_shortcuts(shortcuts(bottle), bottle)
                 if program["target"].lower() not in known]
    return [program for program in programs
            if (path := to_unix(program["target"], bottle)) and path.is_file()]


def all_programs():
    """The apps of the list and, without saving them, what the user installed
    from Bottles.

    Bottles has no access to the documents, so those are isolated until the user
    takes them out. The programs of a bottle that the user made can change each
    other, so the whole bottle is one app ("external" is its name in Bottles).
    """
    saved = desktop.apps("windows")
    found = list(saved)
    own = {app.get("bottle") for app in saved}
    targets = {program["target"].lower() for app in saved if not app.get("external")
               for program in app["programs"]}
    for file in sorted(PREFIX.parent.glob("*/bottle.yml")):
        bottle = file.parent.name
        if bottle in own:
            continue
        config = bottle_config(file.parent)
        if bottle != PREFIX.name:
            programs = programs_of(bottle, config)
            if programs:
                name = str(config.get("Name") or bottle)
                found.append({"id": desktop.new_id("windows", f"bottle {bottle}"), "kind": "windows",
                              "name": name, "bottle": bottle, "external": name, "programs": programs})
            continue
        for program in programs_of(None, config):
            if program["target"].lower() in targets:
                continue
            app_id = desktop.new_id("windows", program["name"])
            if any(app["id"] == app_id for app in found):
                app_id = desktop.new_id("windows", program["target"])
            found.append({"id": app_id, "kind": "windows", "name": program["name"],
                          "programs": [program]})
    return sorted(found, key=lambda app: app["name"].casefold())


def show_entries_of_bottles(app, show):
    """Hides the menu entries that Bottles made for some programs, or shows them
    again. Those open the programs without access to the documents."""
    names = {desktop.escape(program["name"]) for program in app["programs"]}
    for path in desktop.MENU.glob("*.desktop"):
        try:
            content = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        name = re.search(r"(?m)^Name=(.*)$", content)
        command = re.search(r"(?m)^Exec=(.*)$", content)
        if not name or not command or name[1].strip() not in names or not (
                "bottles" in command[1] and app["external"] in command[1].replace("\\", "")):
            continue
        changed = content.replace(f"\n{HIDDEN}", "")
        if not show:
            changed = changed.replace("[Desktop Entry]", f"[Desktop Entry]\n{HIDDEN}", 1)
        if changed != content:
            # It can be a link to the folder where the desktop portal keeps it.
            desktop.write(path.resolve(), changed)
    desktop.refresh_menu()


# --- What the programs can reach ---

def isolated():
    return ISOLATED.exists()


def isolate(turn_on):
    """Used by medleyos-protection."""
    if turn_on:
        EXCHANGE.mkdir(exist_ok=True)
        ISOLATED.parent.mkdir(parents=True, exist_ok=True)
        ISOLATED.touch()
    else:
        ISOLATED.unlink(missing_ok=True)


def is_free(app):
    """The user took this program out of the isolation."""
    return bool(app and app.get("free"))


def set_free(app, free):
    """Takes a program out of the isolation, or puts it back.

    Isolated programs can write in the bottle where they run. If a free program
    were in the same one, a virus could change it, or leave something in the
    registry that runs with it, and reach the documents that way. So the first
    time it gets a copy of the bottle, which the others cannot write (see
    permissions()). It keeps that bottle when it is isolated again.

    A bottle that the user made in Bottles is not copied. Taken out, its
    programs get an entry in the menu that opens them with the documents.
    """
    if app.get("external"):
        if free:
            app["free"] = True
            write_entries(app, app["programs"])
        show_entries_of_bottles(app, show=not free)
        if not free:
            desktop.forget(app)
        return
    if free and not app.get("bottle"):
        if in_use():
            raise Failure(_("Close Bottles and the Windows programs that are open first."))
        if not bottle_ready() or not is_installed(app):
            raise Failure(_("%s is no longer installed.") % app["name"])
        app["bottle"] = copy_bottle(f"{BOTTLE}-{app['id'].removeprefix('windows-')}")
    app["free"] = free
    if "menu" in app:
        desktop.save(app)
    else:  # installed from Bottles
        write_entries(app, app["programs"])


def copy_bottle(name):
    target = prefix(name)
    new = target.with_name(f".{name}.new")
    for folder in (new, target):  # left by an attempt that failed
        if folder.is_dir():
            shutil.rmtree(folder)
    try:
        # In Btrfs, both share the space until one of them changes.
        subprocess.run(["cp", "-a", "--reflink=auto", str(PREFIX), str(new)], check=True)
        config = (new / "bottle.yml").read_text(encoding="utf-8")
        for key in ("Name", "Path"):
            config = re.sub(rf"(?m)^{key}:.*$", f"{key}: {name}", config, count=1)
        (new / "bottle.yml").write_text(config, encoding="utf-8")
        for file in ("system.reg", "user.reg"):
            path = new / file
            text = path.read_bytes().decode("utf-8", "surrogateescape")
            path.write_bytes(without_autostart(text).encode("utf-8", "surrogateescape"))
        for pattern in ("ProgramData/Microsoft/Windows/Start Menu/Programs/Startup/*",
                        "users/*/AppData/Roaming/Microsoft/Windows/Start Menu/Programs/Startup/*"):
            for file in (new / "drive_c").glob(pattern):
                if file.is_symlink() or not file.is_dir():
                    file.unlink()
        new.rename(target)
    except (OSError, subprocess.CalledProcessError) as error:
        shutil.rmtree(new, ignore_errors=True)
        raise Failure(_("Could not copy the Windows programs. Check the free space of the disk.")) from error
    return name


def without_autostart(registry):
    """The registry without what other programs start together with Wine."""
    kept, skip = [], False
    for line in registry.splitlines(keepends=True):
        if line.startswith("["):
            skip = bool(re.search(r"\\\\CurrentVersion\\\\Run(Once|OnceEx|Services|ServicesOnce)?(\\\\[^\]]*)?\]",
                                  line, re.IGNORECASE))
        if not skip:
            kept.append(line)
    return "".join(kept)


def protect_others(bottle):
    """Options of `flatpak run` so that an isolated program cannot write in the
    bottles of other programs, nor in the Wine that runs them.

    Always, and not only while there is a free program: a virus could change
    Wine first, and wait until the user takes a program out or turns the
    isolation off."""
    data = PREFIX.parent.parent
    options = [f"--filesystem={_flatpak_path(prefix(bottle))}",
               f"--filesystem={_flatpak_path(PREFIX.parent)}:ro"]
    for name in ("runners", "runtimes", "dxvk", "vkd3d", "nvapi", "latencyflex"):
        if (data / name).is_dir():
            options.append(f"--filesystem={_flatpak_path(data / name)}:ro")
    return options


def add_drive(letter, folder, bottle=None):
    """Shows a folder as a drive, if that letter is free."""
    drive = prefix(bottle) / "dosdevices" / letter
    if drive.parent.is_dir() and not drive.is_symlink():
        drive.symlink_to(folder)


def remove_drive(letter, folder, bottle=None):
    drive = prefix(bottle) / "dosdevices" / letter
    if drive.is_symlink() and drive.readlink() == folder:
        drive.unlink()


def permissions(folder=None, file=None, app=None):
    """Options of `flatpak run` with the folders that a program can use.

    folder: the one of the file that was opened, for the other files that an
    installer needs. The home folder, or one that contains it, is never given:
    then the program gets only the file. app: the one that runs, if it is in
    the list.
    """
    alone = isolated() and not is_free(app)
    bottle = app.get("bottle") if app else None
    shared = [] if alone else list(FOLDERS)
    if alone:
        EXCHANGE.mkdir(exist_ok=True)
        # It would not give them anything, only show an empty drive.
        remove_drive(HOME_DRIVE, Path.home(), bottle)
    else:
        # Nobody has to know that Downloads is Z:\\home\\name\\Downloads. Only the
        # folders of the list below are inside.
        add_drive(HOME_DRIVE, Path.home(), bottle)
    if EXCHANGE.is_dir():
        # Also after turning the isolation off, for what was saved there.
        shared.append(_flatpak_path(EXCHANGE))
        add_drive(DRIVE, EXCHANGE, bottle)
    if folder and not Path(folder).is_relative_to(EXCHANGE):
        wide = Path.home().resolve().is_relative_to(Path(folder).resolve())
        place = file if wide else folder
        if place:
            shared.append(_flatpak_path(place) + (":ro" if alone else ""))
    return [f"--filesystem={name}" for name in shared] + (protect_others(bottle) if alone else [])


def _flatpak_path(path):
    # A colon starts the mode, such as ":ro".
    return str(path).replace("\\", "\\\\").replace(":", "\\:")


# --- Running ---

def start(target, arguments="", folder=None, on_start=None, file=None, app=None):
    """Runs a program in the bottle and waits until it is closed.

    target: a Windows path, or a file of this computer. folder and file: see
    permissions(). app: the one of the list that runs, if any. Returns the
    output.
    """
    bottle = (app or {}).get("bottle")
    name = (app or {}).get("external") or bottle or BOTTLE
    program = to_unix(str(target), bottle) if re.match(r"[A-Za-z]:", str(target)) else Path(target)
    if re.match(r"C:[\\/]+windows[\\/]", str(target), re.IGNORECASE):
        program = None  # msiexec, for example: a part of Wine, not a program
    options, script, before = permissions(folder, file, app), KEEP_OPEN, []
    # bottles-cli quotes each argument for the shell, and Wine joins them again
    # with the quotes that Windows needs.
    arguments = split(arguments)
    if bridge.wanted(program):
        # medleyos-bridge.exe runs the program, after making the desktop.
        place = bridge.prepare()
        options.append(f"--filesystem={_flatpak_path(place)}:ro")
        script = bridge.SCRIPT + KEEP_OPEN
        before = [bridge.PIPE, str(place / bridge.HELPER)]
        arguments = [bridge.PIPE, to_windows(str(target), bottle), *arguments]
        target = place / bridge.PROGRAM
    command = ["flatpak", "run", "--command=sh", *options, BOTTLES, "-c", script, "sh", *before,
               "bottles-cli", "run", "-b", name, "-e", str(target)]
    if arguments:
        command += ["--", *arguments]

    def on_line(line):
        if line == MARK and on_start:
            on_start()

    return desktop.run(command, on_line)[1]


def split(arguments):
    """Splits arguments as Windows programs do. Only double quotes count."""
    return [part.replace('"', "") for part in re.findall(r'(?:[^\s"]|"[^"]*"?)+', arguments)]


def open_file(path, checksum):
    kind = formats.detect(path)
    machine = formats.Program(path).machine if kind == "exe" else None
    if machine == "16-bit":
        raise Failure(_("%s is a program for MS-DOS or for Windows 3, which this computer cannot run.")
                      % path.name)
    if machine in ("arm", "arm64"):
        raise Failure(_("%s is only for Windows on ARM processors. Download the version for x64.")
                      % path.name)
    if kind == "msi":
        # An .msi that is already installed would only offer to repair it.
        for app in desktop.apps("windows"):
            if app.get("checksum") == checksum and is_installed(app):
                return run_app(app)
    ensure_bottle()
    target, arguments = path, ""
    if kind == "msi":
        # Run by the installer of Windows. Drive Z: is the root folder.
        target = MSIEXEC
        arguments = '/i "Z:' + str(path).replace("/", "\\") + '"'
    execute(target, arguments, path.parent, path.name, checksum, open_after=kind == "msi",
            file=path)


def execute(target, arguments, folder, name, checksum=None, open_after=False, file=None,
            app=None):
    """Runs something, adds to the menu what it installs and explains failures."""
    bottle = app.get("bottle") if app else None
    before, registry = shortcuts(bottle), installed_programs(bottle)
    installed = []

    def look():
        with desktop.lock("windows-menu"):
            for new in register(before, registry, name, checksum, bottle):
                installed.append(new)
                if not open_after:
                    desktop.notify(_("%s is installed") % new["name"],
                                   _("It is in the application menu."))

    started = time.monotonic()
    output = start(target, arguments, folder, look, file, app)
    elapsed = time.monotonic() - started
    look()
    if installed:
        if open_after:
            run_app(installed[0])
    elif elapsed < QUICK and FAILURES.search(output):
        fail_program(name, target)


def fail_program(name, target):
    """Says that a program does not work, and offers WinBoat if it is ready."""
    text = _("Wine, which runs Windows programs, could not open it.")
    if isinstance(target, Path) and winboat_ready():
        raise Failure(_("%s does not work") % name + ". " + text,
                      (_("Open with WinBoat"),
                       [desktop.COMMAND, "with", "winboat", str(target)]))
    raise Failure(_("%s does not work") % name + ". " + text)


def is_installed(app):
    path = to_unix(app["programs"][0]["target"], app.get("bottle"))
    return bool(path and path.exists())


def run_app(app, number=0):
    if not bottle_ready(app.get("external") and app["bottle"]) or number >= len(app["programs"]):
        raise Failure(_("%s is no longer installed.") % app["name"])
    program = app["programs"][number]
    path = to_unix(program["target"], app.get("bottle"))
    if not path:
        raise Failure(_("%s is no longer installed.") % app["name"])
    execute(program["target"], program["arguments"], None, program["name"], app=app)


def remove(app):
    """Runs the uninstaller of a program, without questions if it can."""
    if app.get("external"):
        raise Failure(_("%s was installed from Bottles. Uninstall it there.") % app["name"])
    if app.get("bottle"):
        if in_use():
            raise Failure(_("Close Bottles and the Windows programs that are open first."))
        shutil.rmtree(prefix(app["bottle"]), ignore_errors=True)
        # Its first copy is still in the bottle of all programs, unless it was
        # installed again there and is another app of the list.
        shared = {key: value for key, value in app.items() if key not in ("bottle", "free")}
        if any(not other.get("bottle") and other["programs"][0]["target"].lower()
               == app["programs"][0]["target"].lower() for other in desktop.apps("windows")):
            desktop.forget(app)
            return
        app = shared
        desktop.save(app)
    if bottle_ready() and is_installed(app):
        values = installed_programs().get(app.get("registry", ""), {})
        command = uninstaller(values)
        if command:
            start(*command)
            # Some uninstallers go on for a moment after everything closes.
            for _attempt in range(10):
                if not is_installed(app):
                    break
                time.sleep(1)
            if is_installed(app):
                raise Failure(_("The uninstaller of %s did not remove it.") % app["name"])
        # Without an uninstaller, only the shortcuts are removed. The files
        # disappear when the bottle is deleted.
    for program in app["programs"]:
        for name in program["shortcuts"]:
            (PREFIX / "drive_c" / name).unlink(missing_ok=True)
    desktop.forget(app)


def in_use():
    """Bottles or a program of a bottle is open."""
    result = subprocess.run(["flatpak", "ps", "--columns=application"], capture_output=True,
                            text=True, check=False)
    return BOTTLES in result.stdout.split()


def clean():
    """Deletes the bottle, with every program and file in it."""
    if any(not app.get("external") for app in desktop.apps("windows")):
        raise Failure(_("There are apps that still use it. Uninstall them first."))
    if in_use():
        raise Failure(_("Close Bottles and the Windows programs that are open first."))
    with desktop.lock("windows"):
        if PREFIX.is_dir():
            shutil.rmtree(PREFIX)


def open_with_bottles(path):
    """The window of Bottles, which asks for the bottle."""
    os.execvp("flatpak", ["flatpak", "run", "--file-forwarding", BOTTLES, "@@", str(path), "@@"])


# --- WinBoat ---

# WinBoat 0.9 (src/renderer/lib/constants.ts, config.ts and data/docker.ts).
WINBOAT = Path.home() / ".winboat"
WINBOAT_APP = Path.home() / "Applications/WinBoat.AppImage"
CONTAINER = "WinBoat"
RDP_PORT, API_PORT = 3389, 7148
SETTINGS = ["systemsettings", "kcm_medleyos_windows"]
# Name of the drive with the folder of the file, only for that program.
SHARE = "MedleyOS"
CONNECTION_WAITS = (20, 40, 80)  # seconds for a program to start
CLOSING = 2
# FreeRDP's other program, xfreerdp, stops moving and resizing a window after
# the first time it is dragged. See docs/decisions.md. Without the second
# variable, closing the last window from the desktop leaves its program open.
FREERDP = ["env", "SDL_VIDEO_DRIVER=x11", "SDL_QUIT_ON_LAST_WINDOW_CLOSE=0", "sdl-freerdp"]


def engine():
    """Program that runs the container: Docker, or Podman if chosen in WinBoat."""
    try:
        config = json.loads((WINBOAT / "winboat.config.json").read_text(encoding="utf-8"))
        return "podman" if config.get("containerRuntime") == "Podman" else "docker"
    except (OSError, ValueError, AttributeError):
        return "docker"


def docker(*arguments):
    try:
        result = subprocess.run([engine(), *arguments], capture_output=True, text=True, check=False)
    except OSError:
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""


def winboat_problem():
    """What is missing to use WinBoat, as a Failure, or None if nothing is."""
    # Only its id: the rest has the password, and the output goes to the log.
    code, error = desktop.run([engine(), "container", "inspect", "--format", "{{.Id}}", CONTAINER])
    if code == 0:
        return None
    error = error.lower()
    if "no such container" in error:
        if WINBOAT_APP.exists():
            return Failure(_("WinBoat does not have a Windows yet. Open WinBoat and install it there. "
                             "It takes a while, and WinBoat shows the progress."),
                           (_("Open WinBoat"), [str(WINBOAT_APP), "--no-sandbox"]))
        return Failure(_("WinBoat is not installed. Install it in System Settings > Windows Programs."),
                       (_("Open the Settings"), SETTINGS))
    if "permission denied" in error:
        return Failure(_("Your user cannot use Docker yet. Restart the computer. If this appears "
                         "again, turn Docker off and on in System Settings > Windows Programs."),
                       (_("Open the Settings"), SETTINGS))
    if subprocess.run(["systemctl", "--quiet", "is-enabled", "docker.socket"],
                      stderr=subprocess.DEVNULL, check=False).returncode:
        return Failure(_("Docker is off, and WinBoat needs it. Turn it on in System Settings > "
                         "Windows Programs."), (_("Open the Settings"), SETTINGS))
    return Failure(_("Docker is on but does not work. Restart the computer. The error is in %s.")
                   % desktop.LOG)


def winboat_ready():
    """WinBoat has a Windows, and Docker works."""
    return winboat_problem() is None


def host_port(port):
    """Port of this computer for a port of the container, or None."""
    match = re.search(r"127\.0\.0\.1:(\d+)", docker("port", CONTAINER, f"{port}/tcp"))
    return int(match[1]) if match else None


def is_online():
    port = host_port(API_PORT)
    if port is None:  # a stopped container has no ports
        return False
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=3) as response:
            return response.status == 200
    except (OSError, urllib.error.URLError, ValueError):
        return False


def start_winboat():
    """Starts the Windows of WinBoat and waits for it."""
    with desktop.Progress(_("Starting the Windows of WinBoat")) as progress:
        progress.update(_("It can take a few minutes."))
        # WinBoat can also pause it, and then "start" fails.
        docker("unpause", CONTAINER)
        docker("start", CONTAINER)
        for _attempt in range(100):
            if is_online():
                return
            time.sleep(3)
    raise Failure(_("The Windows of WinBoat did not start, or is still being installed. "
                    "Open WinBoat to see it."),
                  (_("Open WinBoat"), [str(WINBOAT_APP), "--no-sandbox"])
                  if WINBOAT_APP.exists() else None)


# These run in Windows, in PowerShell. They copy the file to Windows first: the
# drive with its folder disappears when another program is opened. A program
# with .dll files next to it needs its folder, and runs from the drive.
# The file "started" tells connect() that Windows received the order, and
# avoids running it twice.
OPEN_START = r"""foreach ($attempt in 1..20) {
    if (Test-Path '\\tsclient\Started\started') { exit }
    try { [IO.File]::Open('\\tsclient\Started\started', 'CreateNew').Close(); break }
    catch { Start-Sleep -Milliseconds 500 }
}
"""
OPEN_EXE = r"""$source = Get-Item -LiteralPath '%(source)s'
$folder = Join-Path $env:TEMP 'MedleyOS\%(id)s'
$file = Join-Path $folder $source.Name
if (Test-Path (Join-Path ([Management.Automation.WildcardPattern]::Escape($source.DirectoryName)) '*.dll')) {
    $folder = $source.DirectoryName
    $file = $source.FullName
} else {
    New-Item -ItemType Directory -Force $folder | Out-Null
    Copy-Item -LiteralPath $source.FullName -Destination $file -Force -ErrorAction SilentlyContinue
}
$start = New-Object Diagnostics.ProcessStartInfo $file
$start.WorkingDirectory = $folder
$start.UseShellExecute = $true
$process = [Diagnostics.Process]::Start($start)
if ($process) { $process.WaitForExit() }
"""
# Windows does not install .msi files from a remote desktop, which is how
# WinBoat shows the programs, unless an administrator allows it.
OPEN_MSI = r"""$source = Get-Item -LiteralPath '%(source)s'
$folder = Join-Path $env:TEMP 'MedleyOS\%(id)s'
$file = Join-Path $folder $source.Name
New-Item -ItemType Directory -Force $folder | Out-Null
Copy-Item -LiteralPath $source.FullName -Destination $file -Force
$policy = 'HKLM\SOFTWARE\Policies\Microsoft\Windows\Installer'
Start-Process cmd.exe -Verb RunAs -WindowStyle Hidden -Wait -ArgumentList (
    "/c reg add $policy /v EnableAdminTSRemote /t REG_DWORD /d 1 /f & msiexec.exe /i `"$file`"")
"""


def close_connections(port):
    """Closes the windows of WinBoat that are open, without closing their programs.

    Windows accepts one connection at a time. With a second one, the programs
    of both disappear. After closing the first one, they come back with the new.
    """
    output = subprocess.run(["ss", "-Htnp", "dst", f"127.0.0.1:{port}"], capture_output=True,
                            text=True, check=False).stdout
    pids = {int(pid) for pid in re.findall(r'"[^"]*freerdp[^"]*",pid=(\d+)', output)}
    for pid in pids:
        try:
            os.kill(pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    for _attempt in range(50):
        if not any(Path(f"/proc/{pid}").exists() for pid in pids):
            break
        time.sleep(0.1)
    if pids:
        # Until Windows closes its side, it refuses the next connection or
        # accepts it without running the program.
        time.sleep(CLOSING)


def connect(arguments, port):
    """Opens a program of WinBoat and waits until it closes. Returns (exit code, output).

    Sometimes Windows accepts the connection and then neither shows its windows
    nor runs the program, so this connects again until the program starts.
    """
    results, asked, refused = [], threading.Event(), threading.Event()

    def on_line(line):
        if "LOGON_MSG_BUMP_OPTIONS" in line:
            asked.set()
        # Windows shows a black screen: all its connections are in use.
        if "LOGON_FAILED_OTHER" in line:
            refused.set()

    def client(folder):
        # Without stdbuf, its messages arrive when it closes.
        results.append(desktop.run(["stdbuf", "-oL", *FREERDP, "/args-from:stdin"], on_line,
                                   "\n".join(["-sdl-connection-dialog", f"/drive:Started,{folder}",
                                              *arguments]) + "\n"))

    with tempfile.TemporaryDirectory(
            prefix="medleyos-winboat-", dir=os.environ.get("XDG_RUNTIME_DIR")) as folder:
        for wait in CONNECTION_WAITS:
            refused.clear()
            thread = threading.Thread(target=client, args=(folder,))
            # Another file opened meanwhile waits for this one to start.
            with desktop.lock("winboat"):
                close_connections(port)
                thread.start()
                end = time.monotonic() + wait
                while (thread.is_alive() and not Path(folder, "started").exists()
                       and not refused.is_set() and (asked.is_set() or time.monotonic() < end)):
                    time.sleep(0.2)
                again = (thread.is_alive() and not Path(folder, "started").exists()
                         and wait != CONNECTION_WAITS[-1])
                if again:
                    close_connections(port)
            thread.join()
            # Or Windows closed it, because the previous one was still closing.
            if (not Path(folder, "started").exists() and wait != CONNECTION_WAITS[-1]
                    and (refused.is_set() or "RAIL exec error" in results[-1][1])):
                time.sleep(CLOSING)
                again = True
            if not again:
                break
    return results[-1]


def restart_winboat(path):
    docker("restart", CONTAINER)
    open_with_winboat(path)


def open_with_winboat(path):
    problem = winboat_problem()
    if problem:
        raise problem
    if not is_online():
        start_winboat()
    path = Path(path).resolve()
    settings = json.loads(docker("container", "inspect", "--format", "{{json .Config.Env}}",
                                 CONTAINER) or "[]")
    values = dict(line.split("=", 1) for line in settings if "=" in line)
    name = re.sub(r"[^\w .-]", "", path.stem) or "Windows"
    # WinBoat shares nothing with Windows unless the user chose it. This drive
    # has only the folder of the file, and only while the program is open.
    script = OPEN_START + (OPEN_MSI if path.suffix.lower() == ".msi" else OPEN_EXE) % {
        "source": f"\\\\tsclient\\{SHARE}\\{path.name}".replace("'", "''"),
        "id": hashlib.sha256(str(path).encode()).hexdigest()[:12]}
    # PowerShell on its own leaves a black window, even when it is hidden.
    app = (f"/app:program:C:\\Windows\\System32\\conhost.exe,name:{name},"
           "cmd:--headless powershell.exe -ExecutionPolicy Bypass -EncodedCommand "
           + base64.b64encode(script.encode("utf-16-le")).decode())
    port = host_port(RDP_PORT)
    # The same arguments as WinBoat, and quotes for names with commas. They go
    # through the standard input, so that the password is not in the list of
    # processes.
    arguments = [f"/u:{values.get('USERNAME', '')}", f"/p:{values.get('PASSWORD', '')}",
                 "/v:127.0.0.1", f"/port:{port}", "/cert:ignore", "+clipboard",
                 "/sound:sys:pulse", "/microphone:sys:pulse", "/floatbar", "/compression",
                 "/sec:tls", "-wallpaper", f'/drive:{SHARE},"{path.parent}"',
                 f"/wm-class:winboat-{name}", app]
    started = time.monotonic()
    code, output = connect(arguments, port)
    if code and "LOGON_MSG_BUMP_OPTIONS" in output and "LOGOFF_BY_USER" in output:
        # Windows asked if the other session could be closed, and nobody answered.
        raise Failure(_("Windows is still in the session of its installation. Restart that Windows "
                        "once, and this does not happen again."),
                      (_("Restart It and Open the File"),
                       [desktop.COMMAND, "restart-winboat", str(path)]))
    # Its normal end is LOGOFF_BY_USER, when the last program closes. "Signal
    # Terminated" is close_connections(), for another file.
    normal = "LOGOFF_BY_USER" in output or "Signal Terminated" in output
    if code and not normal and time.monotonic() - started < QUICK:
        raise Failure(_("WinBoat could not open %s.") % path.name)
