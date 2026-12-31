"""The installed apps, their icons, and the icon theme with the chosen ones.

The chosen icons are in a theme of the user, medleyos-apps, which inherits from
the theme that was in use. The icons of the apps are not changed: with another
theme, or without this one, everything looks as before.

Some menu entries do not name an icon of a theme: they have the path of a file
(Android, Windows), a general icon that is also used elsewhere, or none. For
those, the entry gets a name of its own, and keeps the original in
X-MedleyOS-Icon. An entry of the system is copied to the folder of the user.
"""

import configparser
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from . import draw

HOME = Path.home()
DATA = Path(os.environ.get("XDG_DATA_HOME") or HOME / ".local/share")
CACHE = Path(os.environ.get("XDG_CACHE_HOME") or HOME / ".cache") / "medleyos/icons"
SYSTEM = [Path(folder) for folder in dict.fromkeys(
    [*(os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":"),
     str(DATA / "flatpak/exports/share"), "/var/lib/flatpak/exports/share",
     "/usr/local/share", "/usr/share"]) if folder]
MENU = DATA / "applications"
THEME = "medleyos-apps"
FOLDER = DATA / "icons" / THEME
ORIGINALS = DATA / "icons/hicolor"
CHOICES = DATA / "medleyos/app-icons.json"
PREFIX = "medleyos-app-"
SIZES = (16, 22, 24, 32, 48, 64, 128, 256)
UNITS = ("medleyos-icons.path", "medleyos-icons.service")
TYPES = (".svg", ".svgz", ".png", ".xpm")
MAX_BYTES = 16 * 1024 * 1024


def run(command):
    """Output of a command, or None if it could not run or failed."""
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=60, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout if result.returncode == 0 else None


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    new = path.with_name(f".{path.name}.new")
    new.write_text(content, encoding="utf-8")
    os.replace(new, path)


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()[:12]


# --- Icon themes ---

class Theme:
    """The folders of one icon theme, in every place where it has files."""

    def __init__(self, name):
        self.name = name
        roots = [root / "icons" / name for root in [DATA, *SYSTEM]]
        self.roots = [root for root in dict.fromkeys(roots) if root.is_dir()]
        self.index = configparser.RawConfigParser(strict=False, interpolation=None,
                                                  delimiters=("=",))
        for root in self.roots:
            try:
                self.index.read_string((root / "index.theme").read_text(encoding="utf-8"))
                break
            except (OSError, ValueError, configparser.Error):
                continue
        self.parents = self.get("Icon Theme", "Inherits").split(",")
        self.folders = []
        for folder in self.get("Icon Theme", "Directories").split(","):
            folder = folder.strip()
            size = self.get(folder, "Size")
            if size.isdigit() and "symbolic" not in folder:
                scalable = self.get(folder, "Type").lower() == "scalable"
                apps = self.get(folder, "Context").lower() == "applications"
                self.folders.append((int(size) + 1000 * scalable, folder, apps))
        self.folders.sort(reverse=True)

    def get(self, section, key):
        return self.index.get(section, key, fallback="")

    def find(self, name):
        """(file, is an icon of apps) with the largest size, or None."""
        for _size, folder, apps in self.folders:
            for root in self.roots:
                for end in TYPES:
                    path = root / folder / (name + end)
                    if path.is_file():
                        return path, apps
        return None


class Icons:
    """Finds icons as the desktop does, from a theme and those it inherits."""

    def __init__(self, base):
        self.themes, waiting = [], [base]
        while waiting:
            name = waiting.pop(0).strip()
            if name and name not in ("hicolor", THEME) and name not in [t.name for t in self.themes]:
                self.themes.append(Theme(name))
                waiting += self.themes[-1].parents
        self.themes.append(Theme("hicolor"))

    def find(self, name):
        """(file, is an icon of apps, theme), or None."""
        for theme in self.themes:
            found = theme.find(name)
            if found:
                return *found, theme.name
        for root in [DATA, *SYSTEM]:
            for end in TYPES:
                path = root / "pixmaps" / (name + end)
                if path.is_file():
                    return path, True, "hicolor"
        return None


def current():
    return (run(["kreadconfig6", "--file", "kdeglobals", "--group", "Icons",
                 "--key", "Theme"]) or "").strip()


def is_on():
    return current() == THEME


def base():
    """The theme that ours inherits from."""
    theme = current()
    if theme == THEME:
        theme = Theme(THEME).parents[0]
    return theme or "breeze-dark"


# --- Menu entries ---

def parse(text):
    """The keys of the [Desktop Entry] group."""
    values, inside = {}, False
    for line in text.splitlines():
        if line.startswith("["):
            inside = line.strip() == "[Desktop Entry]"
        elif inside and "=" in line and not line.startswith("#"):
            key, _equals, value = line.partition("=")
            values.setdefault(key.strip(), value.strip())
    return values


def with_values(text, changes):
    """The text of an entry with other values in [Desktop Entry]. None removes a key."""
    lines, inside, left = [], False, {k: v for k, v in changes.items() if v is not None}

    def add_left():
        # Before the empty lines that separate the groups.
        place = len(lines)
        while place and not lines[place - 1].strip():
            place -= 1
        lines[place:place] = [f"{key}={value}" for key, value in left.items()]
        left.clear()

    for line in text.splitlines():
        if line.startswith("["):
            if inside:
                add_left()
            inside = line.strip() == "[Desktop Entry]"
        elif inside and (key := line.partition("=")[0].strip()) in changes:
            if key in left:
                lines.append(f"{key}={left.pop(key)}")
            continue
        lines.append(line)
    if inside:
        add_left()
    return "\n".join(lines) + "\n"


def language():
    value = next((os.environ[key] for key in ("LC_ALL", "LC_MESSAGES", "LANG")
                  if os.environ.get(key)), "")
    return value.partition(".")[0].partition("@")[0]


def name_of(values):
    lang = language()
    return (values.get(f"Name[{lang}]") or values.get(f"Name[{lang.partition('_')[0]}]")
            or values.get("Name", ""))


def visible(values):
    def has_kde(key):
        return "KDE" in values.get(key, "").split(";")
    return (values.get("Type") == "Application" and name_of(values)
            and values.get("NoDisplay") != "true" and values.get("Hidden") != "true"
            and (not values.get("OnlyShowIn") or has_kde("OnlyShowIn"))
            and not has_kde("NotShowIn"))


def entries():
    """[(id, path, text)] of the menu entries that the desktop uses."""
    found = {}
    for root in [DATA, *SYSTEM]:
        folder = root / "applications"
        for path in sorted(folder.rglob("*.desktop")) if folder.is_dir() else []:
            name = str(path.relative_to(folder)).replace("/", "-")
            if name not in found:
                try:
                    found[name] = (name, path, path.read_text(encoding="utf-8"))
                except (OSError, UnicodeDecodeError):
                    continue
    return list(found.values())


def apps(icons=None):
    """The apps in the menu: {key: app}. Those that share an icon are one app.

    app: name, icon (what the entry says), file (Path or None), and entry (its
    id, only if the entry has to be changed).
    """
    icons = icons or Icons(base())
    found, chosen = {}, choices()
    for entry, path, text in entries():
        values = parse(text)
        if not visible(values):
            continue
        icon = values.get("Icon", "")
        if icon.startswith(PREFIX):
            icon = values.get("X-MedleyOS-Icon", "")
        if icon.startswith("/"):
            file, named = Path(icon) if Path(icon).is_file() else None, False
        else:
            # An extension is wrong here, but it happens.
            icon = re.sub(r"\.(png|svg|xpm)$", "", icon)
            result = icons.find(icon) if re.fullmatch(r"[^/\0]+", icon) else None
            file, named, theme = result or (None, False, "")
            if theme.startswith("MedleyOS") and digest(f"icon {icon}") not in chosen:
                continue  # it is already a Mosaic icon
        app = {"name": name_of(values), "icon": icon, "file": file,
               "entry": None if named else entry}
        found.setdefault(digest(f"icon {icon}" if named else f"entry {entry}"), app)
    return dict(sorted(found.items(), key=lambda item: item[1]["name"].casefold()))


def logo(app):
    """The original logo of an app, or its initials."""
    if app["file"]:
        try:
            if app["file"].stat().st_size <= MAX_BYTES:
                return draw.read(app["file"].read_bytes())
        except (OSError, draw.BadImage) as error:
            print(f"{app['file']}: {error}")
    return draw.letters(app["name"])


def theme_name(key, app):
    return f"{PREFIX}{key}" if app["entry"] else app["icon"]


# --- Choices ---

def choices():
    """{key: {"icon": name in the theme, "entry": id or None}}"""
    try:
        saved = json.loads(CHOICES.read_text(encoding="utf-8"))
        return {k: v for k, v in saved.items() if v["icon"] and "entry" in v}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def save_choices(saved):
    write(CHOICES, json.dumps(saved, indent=1) + "\n")


def chosen_file(icon):
    return FOLDER / f"256x256/apps/{icon}.png"


def write_index(inherits):
    """The description of our theme. True if it was not there or was another."""
    folders = [f"{size}x{size}/apps" for size in SIZES]
    # The icons of one color, such as those of buttons, change to the color of
    # the text only if the theme in use says so, not the one it inherits from.
    follows = Theme(inherits).get("Icon Theme", "FollowsColorScheme") or "false"
    text = "\n".join([
        "[Icon Theme]", "Name=MedleyOS Apps",
        "Comment=Icons chosen in App Icons", f"Inherits={inherits},hicolor",
        f"FollowsColorScheme={follows}",
        f"Directories={','.join(folders)}", "",
        *(line for size, folder in zip(SIZES, folders) for line in (
            f"[{folder}]", f"Size={size}", "Context=Applications", "Type=Fixed", ""))])
    path = FOLDER / "index.theme"
    if path.is_file() and path.read_text(encoding="utf-8") == text:
        return False
    write(path, text)
    return True


def install(key, app, function):
    """Puts a drawing in the theme and remembers the choice."""
    icon = theme_name(key, app)
    if app["entry"]:
        # So that the entry has an icon with any other theme too.
        original = ORIGINALS / f"256x256/apps/{icon}.png"
        original.parent.mkdir(parents=True, exist_ok=True)
        image = logo(app)
        image.thumbnail((256, 256))
        image.save(original)
    draw.save(function, FOLDER, icon, SIZES)
    save_choices(choices() | {key: {"icon": icon, "entry": app["entry"]}})


def remove(key):
    """Gives an app its original icon."""
    saved = choices()
    choice = saved.pop(key, None)
    if not choice:
        return
    if choice["entry"]:
        restore_entry(choice["entry"])
    for folder in (FOLDER, ORIGINALS) if choice["icon"].startswith(PREFIX) else (FOLDER,):
        for path in folder.glob("*/apps/*.png"):
            if path.stem == choice["icon"]:
                path.unlink()
    save_choices(saved)


def change_entry(entry, icon):
    """Makes a menu entry use an icon of the theme. True if it was changed."""
    _entry, path, text = next((e for e in entries() if e[0] == entry), (None, None, None))
    if not path:
        return False
    values = parse(text)
    source = values.get("X-MedleyOS-Source")
    if source or MENU not in path.parents:
        # A copy of an entry of the system: made again when the system changes it.
        source = Path(source) if source else path
        if not source.is_file():
            path.unlink()  # the app was uninstalled
            return True
        content = source.read_text(encoding="utf-8")
        if values.get("X-MedleyOS-Digest") != digest(content):
            path, text = MENU / entry, content
            values = parse(text)
            text = with_values(text, {"X-MedleyOS-Source": source, "X-MedleyOS-Digest": digest(content)})
    if values.get("Icon") == icon:
        return False
    write(path, with_values(text, {"Icon": icon, "X-MedleyOS-Icon": values.get("Icon", "")}))
    return True


def restore_entry(entry):
    for name, path, text in entries():
        values = parse(text)
        if name != entry or MENU not in path.parents:
            continue
        if "X-MedleyOS-Source" in values:
            path.unlink()
        elif values.get("Icon", "").startswith(PREFIX):
            write(path, with_values(text, {"Icon": values.get("X-MedleyOS-Icon") or None,
                                           "X-MedleyOS-Icon": None}))


# --- The desktop ---

def reload():
    """Tells the open programs to read the icons again."""
    run(["update-desktop-database", "-q", str(MENU)])
    run(["busctl", "--user", "emit", "/KIconLoader", "org.kde.KIconLoader", "iconChanged", "i", "0"])


def apply_theme(name):
    if run(["/usr/libexec/plasma-changeicons", name]) is None:
        return False
    # It deletes the key for the default theme of Plasma, and then the one of
    # the system (/etc/xdg) would be in use.
    if current() != name:
        run(["kwriteconfig6", "--file", "kdeglobals", "--group", "Icons", "--key", "Theme", name])
    return current() == name


def change_base(name):
    """Another theme for the icons that ours does not have."""
    # Plasma reads what a theme inherits from only when it changes to it.
    changed = apply_theme(name)
    write_index(name)
    return changed and apply_theme(THEME)


def sync():
    """Changes our theme and the menu entries that need it. True if there was any."""
    changed = [write_index(base())]
    changed += [change_entry(choice["entry"], choice["icon"])
                for choice in choices().values() if choice["entry"]]
    return any(changed)


def turn_on():
    """Shows the chosen icons. False if Plasma did not change the theme."""
    sync()
    if not is_on() and not apply_theme(THEME):
        return False
    run(["systemctl", "--user", "enable", "--now", UNITS[0]])
    run(["systemctl", "--user", "enable", UNITS[1]])
    reload()
    return True


def turn_off():
    """Shows the original icons. The choices stay for the next time."""
    run(["systemctl", "--user", "disable", "--now", *UNITS])
    if is_on() and not apply_theme(base()):
        return False
    for choice in choices().values():
        if choice["entry"]:
            restore_entry(choice["entry"])
    reload()
    return True


def candidates(key):
    return CACHE / key


def new_candidates(key):
    folder = candidates(key)
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    return folder
