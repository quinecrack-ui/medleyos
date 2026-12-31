"""Packages of Linux distributions (.deb and .rpm), in Distrobox containers.

There is one container for each kind of package. It is made the first time,
and the next packages reuse it. The programs can read the home folder, but
they cannot change MedleyOS. The menu entries are written here instead of with
distrobox-export, which copies the icons of other programs with a similar name
and deletes, when it undoes the export, entries that it did not make.
"""

import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path

from . import desktop
from .desktop import Failure, _

UBUNTU = ("medleyos-ubuntu", "quay.io/toolbx/ubuntu-toolbox:26.04")
BIN = Path.home() / ".local/bin"

# These run as root inside the container. $1 is the package and $2 the language.
# They end with 10 if it is damaged and with 11 if it is for another processor.
# Of the files of the package they print only the ones that can go in the menu
# or in the terminal: large apps have thousands, and desktop.run() keeps the
# last lines.
#
# Speed matters most on hard disks, so they do not install the optional
# packages of the dependencies (only the ones of the package itself) nor the
# manuals, and the .deb one does not wait for the disk after each file: a power
# cut can damage the container, which can be made again, but nothing else.
# BASE is what Ubuntu and Fedora programs expect to find in any desktop. The
# first package installs it, so that there is only one round.
BASE = {
    "deb": "ca-certificates curl dbus-bin fontconfig gnupg libegl-mesa0 libegl1 libgl1 "
           "libgles2 libglx-mesa0 libnotify4 libnss-myhostname libpulse0 libsecret-1-0 libvulkan1 "
           "libxss1 libxtst6 locales lsb-release mesa-vulkan-drivers python3 sudo tzdata wget "
           "xdg-utils",
    "rpm": "default-fonts-core-sans glibc-locale-source libglvnd-egl libglvnd-gles libglvnd-glx "
           "libnotify libsecret libXScrnSaver libXtst mesa-dri-drivers mesa-libEGL mesa-libGL "
           "mesa-vulkan-drivers nss-mdns pulseaudio-libs vulkan-loader xdg-utils",
}
# Each container keeps the one of the list it has, in /var/lib/medleyos-ready.
# When the list changes, the next package or program installs what is new.
BASE_ID = {kind: hashlib.sha256(names.encode()).hexdigest()[:12] for kind, names in BASE.items()}
SHOWN = r"grep -E '^/usr/(local/)?(share/applications/[^/]+\.desktop|(bin|games)/[^/]+)$'"
INSTALL = {
    "deb": """set -e
export DEBIAN_FRONTEND=noninteractive
trap 'rm -f /tmp/medleyos.deb' EXIT
cp -- "$1" /tmp/medleyos.deb
name=$(dpkg-deb -f /tmp/medleyos.deb Package) || exit 10
arch=$(dpkg-deb -f /tmp/medleyos.deb Architecture)
case $arch in all|"$(dpkg --print-architecture)") ;; *) exit 11 ;; esac
cat > /etc/dpkg/dpkg.cfg.d/medleyos <<'END'
force-unsafe-io
path-exclude=/usr/share/doc/*
path-include=/usr/share/doc/*/copyright
path-exclude=/usr/share/info/*
path-exclude=/usr/share/man/*
END
rm -f /var/lib/man-db/auto-update
ready=/var/lib/medleyos-ready
base=
[ "$(cat $ready 2>/dev/null)" = """ + BASE_ID["deb"] + """ ] || base='""" + BASE["deb"] + """'
update() { apt-get update && touch /var/lib/apt/medleyos-updated; }
[ -n "$(find /var/lib/apt/medleyos-updated -mmin -720 2>/dev/null)" ] || update
extra=
for other in $(dpkg-deb -f /tmp/medleyos.deb Recommends | tr , '\\n' | sed 's/[|(:].*//'); do
    ! apt-cache policy "$other" | grep -q 'Candidate: [^(]' || extra="$extra $other"
done
add() {
    apt-get install -y --no-install-recommends --allow-downgrades -o APT::Status-Fd=1 \\
        -o APT::Sandbox::User=root -o Dpkg::Options::=--force-confold /tmp/medleyos.deb "$@"
}
add $base $extra || { update; add $base; }
if [ -n "$base" ]; then
    case $2 in *.UTF-8) locale-gen "$2" || : ;; esac
    echo """ + BASE_ID["deb"] + """ > $ready
fi
dpkg -L "$name" | """ + SHOWN + """ | sed 's/^/medleyos-file=/'
echo "medleyos-package=$name"
""",
    "rpm": """set -e
trap 'rm -f /tmp/medleyos.rpm' EXIT
cp -- "$1" /tmp/medleyos.rpm
name=$(rpm -qp --nosignature --qf '%{NAME}' /tmp/medleyos.rpm) || exit 10
arch=$(rpm -qp --nosignature --qf '%{ARCH}' /tmp/medleyos.rpm)
case $arch in noarch|"$(uname -m)"|i?86) ;; *) exit 11 ;; esac
ready=/var/lib/medleyos-ready
base=
[ "$(cat $ready 2>/dev/null)" = """ + BASE_ID["rpm"] + """ ] || base='""" + BASE["rpm"] + """'
extra=$(rpm -qp --nosignature --recommends /tmp/medleyos.rpm | grep -E '^[A-Za-z0-9._+-]+$' || :)
dnf install -y --allowerasing --skip-unavailable --setopt=install_weak_deps=False \\
    --setopt=tsflags=nodocs /tmp/medleyos.rpm $base $extra
if [ -n "$base" ]; then
    case $2 in *.UTF-8) localedef -i "${2%.*}" -f UTF-8 "$2" || : ;; esac
    echo """ + BASE_ID["rpm"] + """ > $ready
fi
rpm -ql "$name" | """ + SHOWN + """ | sed 's/^/medleyos-file=/'
echo "medleyos-package=$name"
""",
}
# Installs a newer BASE in a container that already has programs.
UPDATE = {
    "deb": f"""[ "$(cat /var/lib/medleyos-ready 2>/dev/null)" != {BASE_ID["deb"]} ] || exit 0
set -e
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y --no-install-recommends -o APT::Status-Fd=1 {BASE["deb"]}
echo {BASE_ID["deb"]} > /var/lib/medleyos-ready""",
    "rpm": f"""[ "$(cat /var/lib/medleyos-ready 2>/dev/null)" != {BASE_ID["rpm"]} ] || exit 0
set -e
dnf install -y --skip-unavailable --setopt=install_weak_deps=False --setopt=tsflags=nodocs \\
    {BASE["rpm"]}
echo {BASE_ID["rpm"]} > /var/lib/medleyos-ready""",
}
REMOVE = {
    "deb": 'export DEBIAN_FRONTEND=noninteractive; '
           'dpkg -s "$1" >/dev/null 2>&1 || exit 0; apt-get purge -y --autoremove "$1"',
    "rpm": 'rpm -q "$1" >/dev/null 2>&1 || exit 0; dnf remove -y "$1"',
}

# Prints the .desktop files given as arguments and copies the best icon of
# each one. $1 is the folder for the icons and $2 the start of their names.
EXPORT = r"""icons=$1; prefix=$2; shift 2
mkdir -p "$icons"
number=0
for file; do
    echo "medleyos-desktop=$file"
    cat "$file"; echo
    icon=$(sed -n 's/^Icon=//p' "$file" | head -n 1)
    case $icon in
        "") found= ;;
        /*) found=$icon ;;
        *) found=
           for place in hicolor/scalable hicolor/512x512 hicolor/256x256 hicolor/128x128 \
                        hicolor/96x96 hicolor/64x64 hicolor/48x48 hicolor/32x32; do
               for type in svg png; do
                   [ -n "$found" ] || [ ! -e "/usr/share/icons/$place/apps/$icon.$type" ] ||
                       found=/usr/share/icons/$place/apps/$icon.$type
               done
           done
           for other in "/usr/share/pixmaps/$icon" "/usr/share/pixmaps/$icon".*; do
               [ -n "$found" ] || [ ! -e "$other" ] || found=$other
           done ;;
    esac
    case $found in
        *.png|*.svg|*.xpm)
            cp -L "$found" "$icons/$prefix-$number.${found##*.}" &&
                echo "medleyos-icon=$prefix-$number.${found##*.}" ;;
    esac
    number=$((number + 1))
done"""

# Keys of the original menu entry that are kept.
KEPT = re.compile(r"(Name|GenericName|Comment|Keywords|Categories|MimeType|Terminal|"
                  r"StartupNotify|StartupWMClass|NoDisplay)(\[[\w@.-]+\])?=")


# --- The containers ---

def fedora():
    """The Fedora container has the version of Fedora of MedleyOS."""
    version = ""
    for line in Path("/etc/os-release").read_text(encoding="utf-8").splitlines():
        if line.startswith("VERSION_ID="):
            version = line.partition("=")[2].strip("\"'")
    return f"medleyos-fedora-{version}", f"registry.fedoraproject.org/fedora-toolbox:{version}"


def container_for(kind):
    return UBUNTU if kind == "deb" else fedora()


def exists(name):
    return subprocess.run(["podman", "container", "exists", name], stdout=subprocess.DEVNULL,
                          stderr=subprocess.DEVNULL, check=False).returncode == 0


def ensure_container(kind):
    name, image = container_for(kind)
    if exists(name):
        return name
    with desktop.lock(name):
        if exists(name):
            return name
        with desktop.Progress(_("Preparing apps for Ubuntu") if kind == "deb"
                              else _("Preparing apps for Fedora")) as progress:
            progress.update(_("Only the first time. It can take several minutes."))
            # Distrobox adds about 60 packages of terminal tools to each new
            # container, unless this file says that it already did. INSTALL
            # adds what the programs need.
            command = ["distrobox", "create", "--yes", "--no-entry", "--name", name,
                       "--image", image, "--pre-init-hooks", "touch /.containersetupdone"]
            if Path("/proc/driver/nvidia").exists():
                command.append("--nvidia")  # uses the driver of the system
            code, _output = desktop.run(command)
            if code == 0:
                # The first start sets up the user and the shared folders.
                code, _output = desktop.run(["distrobox", "enter", "--name", name, "--", "true"])
            if code != 0:
                # A container that is half made would fail every time.
                desktop.run(["podman", "rm", "--force", name])
                raise Failure(_("Could not prepare the container. Check the internet connection "
                                "and open the file again."))
    return name


def update_base(name, kind):
    """Adds what a newer MedleyOS puts in BASE to a container made by an older one.

    If it fails, the program opens as before, and the next one tries again.
    """
    done = desktop.STATE / f"{name}.base"  # so as not to enter the container each time
    try:
        if done.read_text(encoding="ascii") == BASE_ID[kind]:
            return
    except OSError:
        pass
    with desktop.lock(f"{name}-packages"), desktop.Progress(
            _("Preparing apps for Ubuntu") if kind == "deb"
            else _("Preparing apps for Fedora")) as progress:
        progress.update(_("Only the first time. It can take several minutes."))
        code, _output = run_as_root(
            name, UPDATE[kind],
            on_line=progress_of(kind, lambda percent: progress.update(percent=percent)))
    if code == 0:
        done.write_text(BASE_ID[kind], encoding="ascii")


def inside(name, *command):
    return ["distrobox", "enter", "--name", name, "--", *map(str, command)]


def run_as_root(name, script, *arguments, on_line=None):
    """Runs a script as root inside a container. Returns (exit code, output)."""
    code, output = desktop.run(inside(name, "true"))  # starts it
    if code != 0:
        return code, output
    return desktop.run(["podman", "exec", "--user", "root", name, "sh", "-c", script, "sh",
                        *map(str, arguments)], on_line)


def progress_of(kind, show):
    """A function that reads the output of apt or dnf and calls show(percent).

    Both download first and install later, and each part goes from 0 to 100.
    """
    part, before, shown = 0, 0.0, 0

    def on_line(line):
        nonlocal part, before, shown
        if kind == "deb":
            found = re.match(r"(dl|pm)status:.*?:([\d.]+):", line)
            if not found:
                return
            part, done = int(found[1] == "pm"), float(found[2]) / 100
        else:
            found = re.match(r"\[ *(\d+)/(\d+)\] ", line)
            if not found or found[2] == "0":
                return
            done = int(found[1]) / int(found[2])
            if before - done > 0.5:  # it counts again from 1
                part = 1
            before = done
        percent = min(99, int(40 + done * 60 if part else done * 40))
        if percent > shown:
            shown = percent
            show(percent)
    return on_line


def container_path(path):
    """Path of a file of this computer inside a container."""
    path = Path(os.path.abspath(path))
    for home in {Path.home(), Path.home().resolve()}:
        if path.is_relative_to(home):
            return str(path)
    return f"/run/host{path}"


def stop_if_unused(name):
    """Stops a container in which only its own processes are left."""
    result = subprocess.run(["podman", "top", name, "user"], capture_output=True, text=True,
                            check=False)
    users = set(result.stdout.split()[1:])
    if result.returncode == 0 and users <= {"root"}:
        subprocess.run(["podman", "stop", "--time", "2", name], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, check=False)


# --- Menu entries ---

def parse_entry(text):
    """The [Desktop Entry] group of a .desktop file: [(key, value)]."""
    values, inside_group = [], False
    for line in text.splitlines():
        if line.startswith("["):
            inside_group = line.strip() == "[Desktop Entry]"
        elif inside_group and "=" in line and not line.startswith("#"):
            key, _sign, value = line.partition("=")
            values.append((key.strip(), value.strip()))
    return values


def split_exec(text):
    """Arguments of an Exec key, or [] if it is not valid."""
    # The value has two levels of escapes: the one of the file and the quotes.
    text = re.sub(r"\\([snrt\\])", lambda m: {"s": " ", "n": "\n", "r": "\r", "t": "\t",
                                              "\\": "\\"}[m[1]], text)
    try:
        return shlex.split(text)
    except ValueError:
        return []


def fill_exec(arguments, files):
    """Puts the opened files in the place of %f, %F, %u or %U."""
    command = []
    for argument in arguments:
        if argument in ("%f", "%F", "%u", "%U"):
            command += files
        elif re.fullmatch(r"%[a-zA-Z]", argument):
            continue  # %i, %c, %k and old ones
        else:
            command.append(argument.replace("%%", "%"))
    return command


def make_entry(app_id, number, original, icon):
    """The menu entry of an app of a container, and the command it runs."""
    values = parse_entry(original["text"])
    keys = dict(values)
    command = split_exec(keys.get("Exec", ""))
    if keys.get("Type", "Application") != "Application" or not command or not keys.get("Name"):
        return None
    if keys.get("Hidden") == "true":
        return None
    files = next((a for a in command if a in ("%f", "%F", "%u", "%U")), "")
    lines = ["[Desktop Entry]", "Type=Application"]
    lines += [f"{key}={value}" for key, value in values if KEPT.match(f"{key}=")]
    if "StartupWMClass" not in keys:
        # On Wayland, windows usually have the name of the original entry.
        lines.append(f"StartupWMClass={Path(original['file']).stem}")
    lines += [f"Exec={desktop.COMMAND} run {app_id} {number} {files}".rstrip(),
              f"Icon={desktop.ICONS / icon if icon else 'application-x-executable'}",
              "Actions=medleyos-uninstall;", f"X-MedleyOS-App={app_id}", "",
              desktop.uninstall_action(app_id)]
    return desktop.add_section("\n".join(lines), app_id.partition("-")[0]), {"name": keys["Name"], "command": command,
                              "hidden": keys.get("NoDisplay") == "true"}


def read_export(output):
    """The menu entries that EXPORT printed."""
    found = []
    for line in output.splitlines():
        if line.startswith("medleyos-desktop="):
            found.append({"file": line.partition("=")[2], "text": "", "icon": None})
        elif line.startswith("medleyos-icon=") and found:
            found[-1]["icon"] = line.partition("=")[2]
        elif found:
            found[-1]["text"] += line + "\n"
    return found


# --- Packages ---

def open_file(path, checksum, kind):
    for app in desktop.apps(kind):
        if app.get("checksum") == checksum and app["programs"] and exists(app["container"]):
            return run_app(app)
    name = ensure_container(kind)
    with desktop.lock(f"{name}-packages"), desktop.Progress(
            _("Installing %s") % path.name) as progress:
        code, output = run_as_root(
            name, INSTALL[kind], container_path(path), os.environ.get("LANG", ""),
            on_line=progress_of(kind, lambda percent: progress.update(percent=percent)))
        if code == 10:
            raise Failure(_("%s is damaged. Download it again.") % path.name)
        if code == 11:
            raise Failure(_("%s is for another type of processor. Download the version for "
                            "x86-64 (also called amd64).") % path.name)
        package = re.search(r"^medleyos-package=([\w.+-]+)$", output, re.MULTILINE)
        if code != 0 or not package:
            raise Failure(_("%s could not be installed. It may need something that this version "
                            "of Ubuntu does not have, or the internet connection failed.")
                          % path.name if kind == "deb" else
                          _("%s could not be installed. It may need something that this version "
                            "of Fedora does not have, or the internet connection failed.")
                          % path.name)
        files = re.findall(r"^medleyos-file=(.+)$", output, re.MULTILINE)
        app = add_package(kind, name, package[1], files, path.name, checksum)
    stop_if_unused(name)
    visible = [number for number, program in enumerate(app["programs"])
               if not program.get("hidden")]
    if len(visible) == 1:
        run_app(app, visible[0])
    elif visible:
        desktop.notify(_("%s is installed") % app["name"], _("It is in the application menu."))
    elif app["commands"]:
        desktop.notify(_("%s is installed") % app["name"],
                       _("It has no window. In a terminal, use: %s") % ", ".join(app["commands"]))
    else:
        desktop.notify(_("%s is installed") % app["name"], _("It has no program to open."))


def add_package(kind, container, package, files, source, checksum):
    """Adds the programs of an installed package to the menu."""
    app_id = desktop.new_id(kind, f"{container}-{package}")
    old = desktop.load(app_id)
    if old:  # another version of the same package
        remove_commands(old)
        desktop.forget(old)
    app = {"id": app_id, "kind": kind, "name": package, "package": package,
           "container": container, "source": source, "checksum": checksum,
           "programs": [], "commands": [], "menu": [], "icons": []}
    entries = [file for file in files
               if re.fullmatch(r"/usr/(local/)?share/applications/[^/]+\.desktop", file)]
    if entries:
        _code, output = desktop.run(inside(container, "sh", "-c", EXPORT, "sh", desktop.ICONS,
                                           app_id, *entries))
        for original in read_export(output):
            made = make_entry(app_id, len(app["programs"]), original, original["icon"])
            if original["icon"]:
                app["icons"].append(original["icon"])
            if made:
                file = f"medleyos-{app_id}-{len(app['programs'])}.desktop"
                desktop.write(desktop.MENU / file, made[0])
                app["menu"].append(file)
                app["programs"].append(made[1])
    visible = [program for program in app["programs"] if not program["hidden"]]
    if visible:
        app["name"] = visible[0]["name"]
    else:
        add_commands(app, files)
    desktop.save(app)
    desktop.refresh_menu()
    return app


def add_commands(app, files):
    """Commands for the terminal, for packages without an entry in the menu."""
    for file in files:
        name = Path(file).name
        if (not re.fullmatch(r"/usr/(local/)?(bin|games)/[\w.+-]+", file)
                or (BIN / name).exists() or shutil.which(name)):
            continue  # never in front of a command of the system
        BIN.mkdir(parents=True, exist_ok=True)
        (BIN / name).write_text(
            "#!/bin/sh\n# Made by medleyos-open\n"
            f'[ "$CONTAINER_ID" = {app["container"]} ] && exec {file} "$@"\n'
            f'exec distrobox enter --name {app["container"]} -- {file} "$@"\n', encoding="utf-8")
        (BIN / name).chmod(0o755)
        app["commands"].append(name)


def remove_commands(app):
    for name in app.get("commands", []):
        try:
            if "# Made by medleyos-open" in (BIN / name).read_text(encoding="utf-8"):
                (BIN / name).unlink()
        except (OSError, UnicodeDecodeError):
            pass


def run_app(app, number=0, files=()):
    if number >= len(app["programs"]) or not exists(app["container"]):
        raise Failure(_("%s is no longer installed.") % app["name"])
    update_base(app["container"], app["kind"])
    program = app["programs"][number]
    opened = []
    for file in files:
        if file.startswith("file:///"):
            opened.append("file://" + container_path(file[7:]))
        else:
            opened.append(file if "://" in file or not file.startswith("/")
                          else container_path(file))
    code, _output = desktop.run(inside(app["container"], *fill_exec(program["command"], opened)))
    stop_if_unused(app["container"])
    if code in (126, 127):
        raise Failure(_("%s does not work") % program["name"] + ".")


def remove(app):
    if exists(app["container"]):
        code, _output = run_as_root(app["container"], REMOVE[app["kind"]], app["package"])
        stop_if_unused(app["container"])
        if code != 0:
            raise Failure(_("%s could not be uninstalled.") % app["name"])
    remove_commands(app)
    desktop.forget(app)


def names(kind):
    """The containers of MedleyOS for a kind of package that exist."""
    result = subprocess.run(["podman", "ps", "--all", "--format", "{{.Names}}"],
                            capture_output=True, text=True, check=False)
    start = "medleyos-ubuntu" if kind == "deb" else "medleyos-fedora-"
    return [name for name in result.stdout.split() if name.startswith(start)]


def clean(kind):
    if desktop.apps(kind):
        raise Failure(_("There are apps that still use it. Uninstall them first."))
    images = {container_for(kind)[1]}
    for name in names(kind):
        images.add(subprocess.run(
            ["podman", "container", "inspect", "--format", "{{.ImageName}}", name],
            capture_output=True, text=True, check=False).stdout.strip())
        desktop.run(["podman", "rm", "--force", name])
    for image in images - {""}:
        desktop.run(["podman", "image", "rm", image])  # fails if something else uses it


# --- .rpm packages on the system itself ---

def has_kernel_module(path):
    name = _rpm(path, "--qf", "%{NAME}")
    return bool(re.match(r"(a?kmod|dkms)-", name) or re.search(
        r"^/(usr/)?lib/modules/|^/usr/src/akmods/|\.ko(\.\w+)?$", _rpm(path, "--list"),
        re.MULTILINE))


def _rpm(path, *arguments):
    return subprocess.run(["rpm", "-qp", "--nosignature", *arguments, str(path)],
                          capture_output=True, text=True, errors="replace", check=False).stdout


def warning(path):
    """What to say before installing a package on the system."""
    text = _("%s will be part of the system, not of a container. Before continuing:") % path.name
    points = [
        _("The computer has to be restarted before it can be used."),
        _("Each system update will take longer. If the package conflicts with a newer version of "
          "MedleyOS, updates stop until you uninstall it."),
        _("Packages with kernel modules make Easy Anti-Cheat reject this computer, and games "
          "such as Fortnite stop working."),
    ]
    text += "\n\n" + "\n\n".join(f"• {point}" for point in points)
    if has_kernel_module(path):
        text += "\n\n" + _("This package HAS a kernel module.")
    return text


def change_system(action, target):
    """Runs rpm-ostree. Returns its exit code, or None if the user gave up, and its output.

    With pkexec, because rpm-ostree itself closes after a minute of waiting
    for the password.
    """
    code, output = desktop.run(["pkexec", "rpm-ostree", action, str(target)])
    return (None if code == 126 else code), output


def install_on_system(path):
    name = _rpm(path, "--qf", "%{NAME}")
    if not name:
        raise Failure(_("%s is damaged. Download it again.") % path.name)
    if not desktop.ask(_("Install on the system"), warning(path), _("Install")):
        return
    with desktop.Progress(_("Installing %s") % path.name) as progress:
        progress.update(_("It can take several minutes."))
        code, output = change_system("install", path)
    if code is None:
        return
    if code != 0:
        reasons = [line for line in output.splitlines() if line.startswith("error:")]
        raise Failure(_("%s was not installed. Nothing has changed.") % path.name
                      + (" " + reasons[-1] if reasons else ""))
    desktop.notify(_("%s is installed") % name, _("Restart the computer to use it."))


def system_packages(text=None):
    """The packages that the user added to the system, as apps of the list."""
    if text is None:
        try:
            text = subprocess.run(["rpm-ostree", "status", "--json"], capture_output=True,
                                  text=True, check=False).stdout
        except OSError:
            return []
    try:
        newest = json.loads(text)["deployments"][0]
        found = newest.get("requested-local-packages", []) + newest.get("requested-packages", [])
    except (ValueError, KeyError, IndexError, TypeError):
        return []
    return [{"id": desktop.new_id("system", package), "kind": "system", "name": package,
             "package": package} for package in sorted(found)]


def remove_from_system(app):
    with desktop.Progress(_("Uninstalling %s") % app["name"]):
        code, output = change_system("uninstall", app["package"])
    if code is None:
        return
    if code != 0:
        reasons = [line for line in output.splitlines() if line.startswith("error:")]
        raise Failure(_("%s could not be uninstalled.") % app["name"]
                      + (" " + reasons[-1] if reasons else ""))
    desktop.notify(_("%s is uninstalled") % app["name"], _("Restart the computer to finish."))
