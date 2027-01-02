#!/usr/bin/python3
"""Runs the desktop bridge with Wine in a virtual X server.

Usage: bridge.py FOLDER [WINE [PROGRAM]]
       bridge.py --kwin FOLDER [WINE]

FOLDER has the programs that files/src/medleyos_bridge/build.sh makes, and WINE
is the folder of a Wine with bin/wine ("soda", of Bottles, in bridge.yml). By
default, that of the system. PROGRAM is one of the test programs; by default all
of them run at the same time, each with its own screen and Wine prefix. It needs Xvfb, openbox, xprop, xwininfo, xclock
and import (ImageMagick).

Each program runs first without the bridge, where it has to fail, and then with
it. openbox takes the place of KWin: it follows the same rules (EWMH) for docked
bars and for the windows that stay below the others.

With --kwin, they run one after another in a Wayland session of the real KWin
with the desktop of Plasma, inside a window of Xvfb. It also needs plasmashell
and xdotool, and the KWin script medleyos-bridge has to be installed.
"""

import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HELPER = ROOT / "files/system/usr/lib/medleyos/bridge/x11.py"
TESTS = ("test-wallpaper", "test-bar", "test-widget")
WIDTH, HEIGHT, PANEL = 1280, 800, 30
WAIT = 30  # seconds

kwin = sys.argv[1:2] == ["--kwin"]
if kwin:
    sys.argv.pop(1)
test = sys.argv[3] if len(sys.argv) > 3 else None
DISPLAY = f":{87 + TESTS.index(test) if test else 87}"
programs = Path(sys.argv[1]).resolve()
wine = str(Path(sys.argv[2]).resolve() / "bin/wine") if len(sys.argv) > 2 else shutil.which("wine")
work = Path(tempfile.mkdtemp(prefix="bridge-")) if test or kwin else Path()
# Nothing else from the environment: TMPDIR makes the Wine of Ubuntu 24.04 fail.
environment = {
    "PATH": f"{Path(wine).parent}:{os.environ['PATH']}", "HOME": str(work), "DISPLAY": DISPLAY,
    "WINEPREFIX": str(work / "prefix"), "WINEDEBUG": os.environ.get("WINEDEBUG", "fixme-all"),
    "WINEDLLOVERRIDES": "mscoree,mshtml=", "LANG": "C.UTF-8"}
inside = kwin and "BRIDGE_INSIDE" in os.environ  # KWin started this
screen = dict(environment)  # what can be seen, in Xvfb
if inside:
    environment |= {name: os.environ[name] for name in ("DISPLAY", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR", "XAUTHORITY")
                    if name in os.environ}
failures = []


def output(*command, env=None):
    return subprocess.run(command, env=env or environment, capture_output=True, text=True, check=False).stdout


def windows():
    """{X11 window: properties} of the windows on the screen."""
    found = {}
    for number in re.findall(r"^\s+(0x[0-9a-f]+) ", output("xwininfo", "-root", "-tree"), re.MULTILINE):
        state = output("xwininfo", "-id", number)
        if "Map State: IsViewable" in state:
            place = [int(re.search(rf"{name}:\s+(-?\d+)", state)[1]) for name in (
                "Absolute upper-left X", "Absolute upper-left Y", "Width", "Height")]
            found[number] = {"place": place, "managed": "Override Redirect State: no" in state,
                             "text": output("xprop", "-id", number)}
    return found


def strut(window):
    match = re.search(r"_NET_WM_STRUT_PARTIAL\(CARDINAL\) = (.*)", window["text"])
    return [int(number) for number in match[1].split(",")] if match else None


def work_area():
    match = re.search(r"= (\d+), (\d+), (\d+), (\d+)", output("xprop", "-root", "_NET_WORKAREA"))
    return [int(number) for number in match.groups()] if match else None


def color(x, y):
    """Color of a point of the screen, as RRGGBB."""
    text = output("import", "-window", "root", "-crop", f"1x1+{x}+{y}", "-depth", "8", "txt:-", env=screen)
    match = re.search(r"#([0-9A-F]{6})", text)
    return match[1] if match else None


def typed(kind):
    # The class of the window is not looked at: the Wine of Valve changes it.
    return lambda window: f"_NET_WM_WINDOW_TYPE_{kind}" in window["text"] and window["managed"]


def is_wallpaper():
    """The window is the desktop, and what the program draws can be seen. Also
    after a click, with which KWin raises the desktop of Plasma."""
    if not any(typed("DESKTOP")(window) and window["place"] == [0, 0, WIDTH, HEIGHT]
               for window in windows().values()):
        return False
    if kwin:
        output("xdotool", "mousemove", str(WIDTH // 2), str(HEIGHT - 100), "click", "1", env=screen)
        time.sleep(0.5)
    return color(WIDTH // 2, HEIGHT - 10) == "008080"


def is_bar():
    """Docked below the panel that was there, with the place of both reserved."""
    return any(typed("DOCK")(window) and window["place"] == [0, PANEL, WIDTH, 40]
               and (kwin or strut(window) == [0, 0, PANEL + 40, 0, 0, 0, 0, 0, 0, WIDTH - 1, 0, 0])
               for window in windows().values()) and work_area() == [0, PANEL + 40, WIDTH, HEIGHT - PANEL - 40] \
        and color(WIDTH // 2, PANEL + 10) == "A02060"


def widget(window):
    return (window["managed"] and "_NET_WM_STATE_SKIP_TASKBAR" in window["text"]
            and window["place"] == [200, 200, 300, 150])


def is_widget():
    """It has to stay at the bottom, also when the program moves the window."""
    for _time in range(5):
        if not any(widget(window) and "_NET_WM_STATE_BELOW" in window["text"] for window in windows().values()):
            return False
        time.sleep(0.4)
    return True


def is_normal_widget():
    return any(widget(window) and "_NET_WM_STATE_BELOW" not in window["text"] for window in windows().values())


def until(check, seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if check():
            return True
        time.sleep(0.5)
    return False


def report(good, text):
    print("ok  " if good else "FAIL", text, flush=True)
    if not good:
        failures.append(text)
        for number, window in windows().items():
            print(number, window["place"], "managed" if window["managed"] else "unmanaged")
            print("   ", window["text"].replace("\n", "\n    ")[:1500])
        print("work area:", work_area(), flush=True)


def run(name, check, *arguments):
    program = f"Z:{programs}/{name}.exe".replace("/", "\\")
    pipe = work / "pipe"
    name = " ".join([name, *arguments])

    print(f"--- {name} without the bridge", flush=True)
    alone = subprocess.Popen([wine, program, *arguments, "8"], env=environment)
    report(not until(check, 8), f"{name} fails without the bridge")
    alone.wait(WAIT)
    wait_for_wine()

    print(f"--- {name} with the bridge", flush=True)
    pipe.unlink(missing_ok=True)
    os.mkfifo(pipe)
    helper = subprocess.Popen([sys.executable, "-I", str(HELPER), str(pipe)], env=environment)
    bridged = subprocess.Popen([wine, str(programs / "medleyos-bridge.exe"), str(pipe), program,
                                *arguments, "15"], env=environment)
    report(until(check, 14), f"{name} works with the bridge")
    try:
        code = bridged.wait(WAIT)
    except subprocess.TimeoutExpired:
        code = "still open"
    report(code == 0, f"{name} ends (exit code {code})")
    # The bridge ends with the last program, and x11.py with the bridge.
    try:
        helper.wait(WAIT)
    except subprocess.TimeoutExpired:
        helper.kill()
        report(False, f"the bridge ends after {name}")
    report(until(lambda: not check() and work_area() == [0, PANEL, WIDTH, HEIGHT - PANEL], 5),
           f"the desktop is as before {name}")
    wait_for_wine()


def start(name, *arguments):
    """Starts a program with the bridge, as the launcher does. Returns x11.py too."""
    pipe = work / f"pipe-{name}-{arguments[-1]}"
    os.mkfifo(pipe)
    helper = subprocess.Popen([sys.executable, "-I", str(HELPER), str(pipe)], env=environment)
    program = f"Z:{programs}/{name}.exe".replace("/", "\\")
    return helper, subprocess.Popen([wine, str(programs / "medleyos-bridge.exe"), str(pipe), program, *arguments],
                                    env=environment)


def with_a_panel_that_dodges(panel):
    """A real panel of Plasma that reserves nothing, in the place of the other one."""
    print("--- test-bar with a panel that dodges windows", flush=True)
    panel.release("panel")
    panel.wait()
    evaluate(f"""const panel = new Panel; panel.location = "top"; panel.floating = false;
        panel.height = {PANEL}; panel.hiding = "dodgewindows"; """)
    time.sleep(5)
    _helper, program = start("test-bar", "top", "20")
    report(until(is_bar, 19), "test-bar is next to the panel, and the space of both is reserved")
    program.wait(WAIT)
    wait_for_wine()


def without_the_first():
    """The x11.py of the first program ends before it, and there is another one."""
    print("--- test-bar after the end of the first x11.py", flush=True)
    first, widget_program = start("test-widget", "40")
    report(until(is_widget, 20), "test-widget works")
    first.send_signal(signal.SIGINT)  # Ctrl+C in the terminal
    time.sleep(1)
    report(first.poll() is None, "x11.py goes on after Ctrl+C")
    first.kill()
    second, bar_program = start("test-bar", "top", "15")
    report(until(is_bar, 14), "test-bar works")
    third, other_program = start("test-bar", "top", "2")
    other_program.wait(WAIT)
    report(until(lambda: third.poll() is not None, 5), "the x11.py that is not used ends with its program")
    report(second.poll() is None, "the one that is used goes on")
    bar_program.wait(WAIT)
    widget_program.kill()
    subprocess.run([str(Path(wine).parent / "wineserver"), "-k"], env=environment, check=False)
    report(until(lambda: second.poll() is not None, 10), "x11.py ends with Wine")


def with_another_panel():
    """The panel gets larger while a program is open, and Wine does not look again."""
    global PANEL
    print("--- test-bar after a change in the panel", flush=True)
    _helper, widget_program = start("test-widget", "30")
    report(until(is_widget, 20), "test-widget works")
    PANEL += 20
    output("xprop", "-name", "panel", "-f", "_NET_WM_STRUT", "32c", "-set", "_NET_WM_STRUT", f"0,0,{PANEL},0")
    report(until(lambda: work_area() == [0, PANEL, WIDTH, HEIGHT - PANEL], 5), "the panel is larger")
    _helper, bar_program = start("test-bar", "top", "10")
    report(until(is_bar, 9), "test-bar is next to the panel")
    bar_program.wait(WAIT)
    widget_program.kill()
    subprocess.run([str(Path(wine).parent / "wineserver"), "-k"], env=environment, check=False)
    wait_for_wine()


def wait_for_wine():
    """wineserver ends about a second after the last program. One that starts in that
    moment fails ("recvmsg: Connection reset by peer"), with the bridge or without it."""
    subprocess.run([str(Path(wine).parent / "wineserver"), "-w"], env=environment, timeout=WAIT, check=False)


def prepare_wine():
    # Without this, "fails without the bridge" would be true of a Wine that does not start.
    version = subprocess.run([wine, "--version"], env=environment, capture_output=True, text=True, check=False)
    if version.returncode:
        sys.exit(f"Wine does not start: {version.stderr.strip()}")
    print(version.stdout.strip(), flush=True)
    subprocess.run([wine, "wineboot", "-i"], env=environment, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, timeout=180, check=False)
    wait_for_wine()


def evaluate(script):
    """Runs a script in Plasma."""
    output("dbus-send", "--session", "--print-reply", "--dest=org.kde.plasmashell", "/PlasmaShell",
           "org.kde.PlasmaShell.evaluateScript", f"string:{script}", env=os.environ)


def start_plasma():
    """The desktop of Plasma, with a plain color and without panels."""
    config = work / "plasma"
    config.mkdir()
    session = os.environ | {"XDG_CONFIG_HOME": str(config), "QT_QPA_PLATFORM": "wayland",
                            "QT_QUICK_BACKEND": "software", "LANG": "C.UTF-8"}
    # The services that Plasma starts through D-Bus need the display too.
    output("dbus-update-activation-environment", "--all", env=session)
    plasma = subprocess.Popen(["plasmashell"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=session)
    script = """panels().forEach(panel => panel.remove());
        desktops().forEach(desktop => {
            desktop.wallpaperPlugin = "org.kde.color";
            desktop.currentConfigGroup = ["Wallpaper", "org.kde.color", "General"];
            desktop.writeConfig("Color", "#406020");
        });"""

    def ready():
        evaluate(script)
        time.sleep(1)
        return color(WIDTH // 2, HEIGHT - 10) == "406020"

    report(until(ready, 60), f"the desktop of Plasma is ready ({color(WIDTH // 2, HEIGHT - 10)})")
    return plasma


def in_kwin():
    if not inside:
        server = subprocess.Popen(["Xvfb", DISPLAY, "-screen", "0", f"{WIDTH}x{HEIGHT}x24", "-nolisten", "tcp"],
                                  stderr=subprocess.DEVNULL)
        until(lambda: "Width" in output("xwininfo", "-root"), 10)
        command = shlex.join([sys.executable, __file__, "--kwin", str(programs), str(Path(wine).parent.parent)])
        try:
            result = subprocess.run(
                ["kwin_wayland", "--x11-display", DISPLAY, "--width", str(WIDTH), "--height", str(HEIGHT),
                 "--xwayland", "--no-lockscreen", "--exit-with-session", command],
                env=os.environ | {"BRIDGE_INSIDE": "1", "DISPLAY": DISPLAY, "KWIN_COMPOSE": "Q"},
                stdout=subprocess.PIPE, text=True, check=False).stdout
        finally:
            server.terminate()
            shutil.rmtree(work, ignore_errors=True)
        print(result, flush=True)
        return "Everything works" not in result
    plasma = start_plasma()
    # In the place of a panel of Plasma, which reserves its space the same way.
    sys.path.insert(0, str(HELPER.parent))
    import wayland
    panel = wayland.Wayland()
    panel.reserve("panel", (0, 0, WIDTH, PANEL), wayland.TOP, (WIDTH, HEIGHT), wayland.LAYER_TOP)
    panel.wait()
    try:
        prepare_wine()
        # KWin has not told X11 about the panel yet: x11.py makes it do so.
        run("test-wallpaper", is_wallpaper)
        run("test-wallpaper", is_wallpaper, "minimized")
        run("test-bar", is_bar, "top")
        run("test-widget", is_widget)
        run("test-widget", is_normal_widget, "normal")
        with_a_panel_that_dodges(panel)
    finally:
        subprocess.run([str(Path(wine).parent / "wineserver"), "-k"], env=environment, check=False)
        plasma.terminate()
        shutil.rmtree(work, ignore_errors=True)
    print(f"{len(failures)} failures" if failures else "Everything works", flush=True)
    return bool(failures)


def main():
    children = [subprocess.Popen(["Xvfb", DISPLAY, "-screen", "0", f"{WIDTH}x{HEIGHT}x24", "-nolisten", "tcp"],
                                 stderr=subprocess.DEVNULL)]
    try:
        until(lambda: work_area() or "screen" in output("xwininfo", "-root", "-stats") or
              "Width" in output("xwininfo", "-root"), 10)
        children.append(subprocess.Popen(["openbox"], env=environment, stderr=subprocess.DEVNULL))
        until(work_area, 10)
        # A panel at the top, like that of Mosaic.
        children.append(subprocess.Popen(["xclock", "-geometry", f"{WIDTH}x{PANEL}+0+0", "-name", "panel"],
                                         env=environment))

        def panel():
            output("xprop", "-name", "panel", "-f", "_NET_WM_STRUT", "32c", "-set", "_NET_WM_STRUT", f"0,0,{PANEL},0")
            return work_area() == [0, PANEL, WIDTH, HEIGHT - PANEL]

        report(until(panel, 10), "the panel is ready")
        prepare_wine()
        if test == "test-wallpaper":
            run(test, is_wallpaper)
            run(test, is_wallpaper, "minimized")
        elif test == "test-bar":
            run(test, is_bar, "top")
            with_another_panel()
            without_the_first()
        else:
            run(test, is_widget)
            run(test, is_normal_widget, "normal")
    finally:
        subprocess.run([str(Path(wine).parent / "wineserver"), "-k"], env=environment, check=False)
        for child in reversed(children):
            child.send_signal(signal.SIGTERM)
        shutil.rmtree(work, ignore_errors=True)
    return bool(failures)


def all_tests():
    running = [subprocess.Popen([sys.executable, __file__, str(programs), str(Path(wine).parent.parent), name],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for name in TESTS]
    failed = 0
    for name, process in zip(TESTS, running):
        print(f"=== {name}\n{process.communicate()[0]}", flush=True)
        failed += process.returncode != 0
    print(f"{failed} of {len(TESTS)} failed" if failed else "Everything works", flush=True)
    return bool(failed)


if __name__ == "__main__":
    sys.exit(in_kwin() if kwin else main() if test else all_tests())
