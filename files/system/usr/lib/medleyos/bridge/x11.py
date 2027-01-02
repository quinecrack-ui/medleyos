#!/usr/bin/python3
"""Marks the windows of the desktop bridge for the window manager.

Usage: x11.py PIPE

medleyos-bridge.exe (files/src/medleyos_bridge/) writes to PIPE which windows
of Windows programs are the wallpaper, a docked bar or a widget. This sets the
X11 properties that KWin reads, and ends when the other end is closed.

It runs in the same sandbox as the Windows programs, never outside: it can do
the same as them and nothing more, so a program that writes in PIPE gains
nothing. That is why it only needs Python and libX11, which Bottles has.
"""

import ctypes
import os
import re
import select
import signal
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))  # python3 -I leaves it out
from wayland import Wayland  # noqa: E402

OPENING = 900  # seconds that Wine has to start, the first time in a slow disk
LINE = re.compile(rb"(wallpaper|bar|widget|tool|normal) (\d{1,10})(?: ([0-3]))?")
LEFT, TOP, RIGHT, BOTTOM = range(4)  # ABE_* of Windows
MOST_PANEL = 300  # pixels that a panel can have
SETTLE = 0.3  # seconds without changes before looking at the result

ATOM, CARDINAL = 4, 6  # predefined in X11
PROPERTY_NOTIFY, CONFIGURE_NOTIFY, CLIENT_MESSAGE, DESTROY_NOTIFY = 28, 22, 33, 17
STRUCTURE_MASK, PROPERTY_MASK = 1 << 17, 1 << 22
SUBSTRUCTURE_MASKS = 1 << 19 | 1 << 20
SHAPE_INPUT = 2
BELOW = "_NET_WM_STATE_BELOW"

TYPES = {"wallpaper": "_NET_WM_WINDOW_TYPE_DESKTOP", "bar": "_NET_WM_WINDOW_TYPE_DOCK",
         "widget": "_NET_WM_WINDOW_TYPE_NORMAL", "tool": "_NET_WM_WINDOW_TYPE_NORMAL",
         "normal": "_NET_WM_WINDOW_TYPE_NORMAL"}
# KWin reads the type again when a state changes, so every kind asks for one.
STATES = {"wallpaper": (BELOW, "_NET_WM_STATE_STICKY"),
          "bar": ("_NET_WM_STATE_SKIP_TASKBAR", "_NET_WM_STATE_SKIP_PAGER"),
          "widget": (BELOW, "_NET_WM_STATE_STICKY",
                     "_NET_WM_STATE_SKIP_TASKBAR", "_NET_WM_STATE_SKIP_PAGER"),
          # A widget that is not at the bottom: other windows can cover it.
          "tool": ("_NET_WM_STATE_STICKY", "_NET_WM_STATE_SKIP_TASKBAR", "_NET_WM_STATE_SKIP_PAGER")}

c_ulong, c_long, c_int, c_void_p = ctypes.c_ulong, ctypes.c_long, ctypes.c_int, ctypes.c_void_p


class Event(ctypes.Union):
    """The fields used here, which have the same place in the events listened to."""

    class Any(ctypes.Structure):
        _fields_ = [("type", c_int), ("serial", c_ulong), ("send_event", c_int),
                    ("display", c_void_p), ("window", c_ulong), ("atom", c_ulong)]

    class Client(ctypes.Structure):
        _fields_ = [("type", c_int), ("serial", c_ulong), ("send_event", c_int),
                    ("display", c_void_p), ("window", c_ulong), ("message_type", c_ulong),
                    ("format", c_int), ("data", c_long * 5)]

    _fields_ = [("type", c_int), ("any", Any), ("client", Client), ("pad", c_long * 24)]


ERROR_HANDLER = ctypes.CFUNCTYPE(c_int, c_void_p, c_void_p)


class X11:
    def __init__(self):
        self.lib = lib = ctypes.CDLL("libX11.so.6")
        for name, result, *arguments in (
                ("XOpenDisplay", c_void_p, ctypes.c_char_p),
                ("XDefaultRootWindow", c_ulong, c_void_p),
                ("XInternAtom", c_ulong, c_void_p, ctypes.c_char_p, c_int),
                ("XChangeProperty", c_int, c_void_p, c_ulong, c_ulong, c_ulong, c_int, c_int,
                 c_void_p, c_int),
                ("XDeleteProperty", c_int, c_void_p, c_ulong, c_ulong),
                ("XGetWindowProperty", c_int, c_void_p, c_ulong, c_ulong, c_long, c_long, c_int,
                 c_ulong, *[c_void_p] * 5),
                ("XGetGeometry", c_int, c_void_p, c_ulong, *[c_void_p] * 7),
                ("XTranslateCoordinates", c_int, c_void_p, c_ulong, c_ulong, c_int, c_int,
                 *[c_void_p] * 3),
                ("XSelectInput", c_int, c_void_p, c_ulong, c_long),
                ("XSendEvent", c_int, c_void_p, c_ulong, c_int, c_long, c_void_p),
                ("XConnectionNumber", c_int, c_void_p), ("XPending", c_int, c_void_p),
                ("XNextEvent", c_int, c_void_p, c_void_p),
                ("XFree", c_int, c_void_p), ("XSetErrorHandler", c_void_p, ERROR_HANDLER)):
            function = getattr(lib, name)
            function.restype, function.argtypes = result, arguments
        try:
            self.ext = ctypes.CDLL("libXext.so.6")
            self.ext.XShapeCombineRectangles.argtypes = [
                c_void_p, c_ulong, c_int, c_int, c_int, c_void_p, c_int, c_int, c_int]
        except OSError:
            self.ext = None
        # A window can close at any moment. By default Xlib would end the process.
        self.handler = ERROR_HANDLER(lambda _display, _error: 0)
        lib.XSetErrorHandler(self.handler)
        self.display = lib.XOpenDisplay(None)
        if not self.display:
            sys.exit("medleyos-bridge: there is no X11 display")
        self.root = lib.XDefaultRootWindow(self.display)
        self.atoms = {}

    def atom(self, name):
        if name not in self.atoms:
            self.atoms[name] = self.lib.XInternAtom(self.display, name.encode(), 0)
        return self.atoms[name]

    def set(self, window, name, kind, values):
        data = (c_ulong * len(values))(*values)
        self.lib.XChangeProperty(self.display, window, self.atom(name), kind, 32, 0, data, len(values))

    def get(self, window, name):
        """First value of a property, or None."""
        values = self.get_all(window, name)
        return values[0] if values else None

    def get_all(self, window, name):
        kind, form, number, left = c_ulong(), c_int(), c_ulong(), c_ulong()
        data = ctypes.POINTER(c_ulong)()
        self.lib.XGetWindowProperty(
            self.display, window, self.atom(name), 0, 64, 0, 0, ctypes.byref(kind), ctypes.byref(form),
            ctypes.byref(number), ctypes.byref(left), ctypes.byref(data))
        values = data[:number.value] if data and form.value == 32 else []
        if data:
            self.lib.XFree(data)
        return values

    def state(self, window, name, turn_on=True):
        """Asks the window manager for a state, as EWMH says."""
        event = Event()
        event.client.type = CLIENT_MESSAGE
        event.client.window = window
        event.client.message_type = self.atom("_NET_WM_STATE")
        event.client.format = 32
        event.client.data[0], event.client.data[1] = int(turn_on), self.atom(name)
        event.client.data[3] = 1
        self.lib.XSendEvent(self.display, self.root, 0, SUBSTRUCTURE_MASKS, ctypes.byref(event))

    def size(self, window):
        root, border, depth = c_ulong(), ctypes.c_uint(), ctypes.c_uint()
        x, y, width, height = c_int(), c_int(), ctypes.c_uint(), ctypes.c_uint()
        if not self.lib.XGetGeometry(self.display, window, *map(ctypes.byref, (
                root, x, y, width, height, border, depth))):
            return None
        return width.value, height.value

    def place(self, window):
        """(x, y, width, height) in the root window, or None."""
        size = self.size(window)
        x, y, child = c_int(), c_int(), c_ulong()
        if not size or not self.lib.XTranslateCoordinates(
                self.display, window, self.root, 0, 0, *map(ctypes.byref, (x, y, child))):
            return None
        return x.value, y.value, *size

    def ignore_mouse(self, window):
        if self.ext:
            self.ext.XShapeCombineRectangles(self.display, window, SHAPE_INPUT, 0, 0, None, 0, 0, 0)


def strut(place, edge, screen):
    """_NET_WM_STRUT_PARTIAL of a bar: left, right, top, bottom, and where each
    one starts and ends. The distances are from the edge of the whole desktop,
    so the panel of Plasma that can be between them is included. Only for X11
    sessions: in Wayland, wayland.py does it."""
    x, y, width, height = place
    values = [0] * 12
    if edge in (TOP, BOTTOM):
        first, last = max(x, 0), x + width - 1
    else:
        first, last = max(y, 0), y + height - 1
    index = {LEFT: 0, RIGHT: 1, TOP: 2, BOTTOM: 3}[edge]
    values[index] = max({LEFT: x + width, RIGHT: screen[0] - x,
                         TOP: y + height, BOTTOM: screen[1] - y}[edge], 0)
    values[4 + 2 * index:6 + 2 * index] = first, max(last, first)
    return values


def taken(place, edge, screen):
    """Pixels from an edge of the screen to the other side of a bar."""
    x, y, width, height = place
    return {LEFT: x + width, RIGHT: screen[0] - x, TOP: y + height, BOTTOM: screen[1] - y}[edge]


def left_out(area, edge, screen):
    """Pixels of an edge that are not in the work area."""
    x, y, width, height = area
    return {LEFT: x, RIGHT: screen[0] - x - width, TOP: y, BOTTOM: screen[1] - y - height}[edge]


class Bridge:
    def __init__(self, x11, wayland=None, area=None):
        self.x11 = x11
        self.area = area  # file for write_area()
        self.wayland = wayland
        self.windows = {}  # {X11 window: (kind, edge or None)}
        self.struts = {}
        self.zones = {}  # {X11 window: pixels reserved in Wayland}
        self.changed = None  # when something moved, for settle()
        self.x11.lib.XSelectInput(self.x11.display, self.x11.root, PROPERTY_MASK)
        self.write_area()

    def write_area(self):
        """The space that the panels leave now, and the size of the desktop, for
        medleyos-bridge.exe: Wine only reads it when its first program starts."""
        self.changed = time.monotonic()
        if not self.area:
            return
        # Four numbers for each virtual desktop, which are all the same in KWin.
        area, size = self.x11.get_all(self.x11.root, "_NET_WORKAREA")[:4], self.x11.size(self.x11.root)
        if len(area) == 4 and size:
            new = self.area.with_suffix(".new")
            new.write_text(" ".join(map(str, (*area, *size))))
            new.replace(self.area)

    def line(self, line):
        match = LINE.fullmatch(line)
        if not match:
            return
        kind, window = match[1].decode(), int(match[2])
        old = self.windows.get(window, ("normal", None))[0]
        self.windows[window] = (kind, int(match[3]) if match[3] else None)
        self.x11.lib.XSelectInput(self.x11.display, window, STRUCTURE_MASK | PROPERTY_MASK)
        if kind == "wallpaper":
            # The clicks go to the desktop of Plasma, which is below.
            self.x11.ignore_mouse(window)
        for name in STATES.get(old, ()):
            if name not in STATES.get(kind, ()):
                self.x11.state(window, name, False)
        self.apply(window)
        if kind == "normal":
            self.x11.lib.XSelectInput(self.x11.display, window, 0)
            for name in ("_NET_WM_STRUT_PARTIAL", "_NET_WM_STRUT"):
                self.x11.lib.XDeleteProperty(self.x11.display, window, self.x11.atom(name))
            self.forget(window)

    def forget(self, window):
        self.windows.pop(window)
        self.struts.pop(window, None)
        self.zones.pop(window, None)
        if self.wayland:
            self.wayland.release(window)

    def apply(self, window):
        kind, edge = self.windows[window]
        wanted = self.x11.atom(TYPES[kind])
        # Wine writes its own type when it shows the window. Only if it is
        # another one, so that this change does not call this again.
        if self.x11.get(window, "_NET_WM_WINDOW_TYPE") != wanted:
            self.x11.set(window, "_NET_WM_WINDOW_TYPE", ATOM, [wanted])
        for name in STATES.get(kind, ()):
            self.x11.state(window, name)
        if kind == "bar" and edge is not None:
            self.reserve(window, edge)

    def reserve(self, window, edge):
        place, screen = self.x11.place(window), self.x11.size(self.x11.root)
        if not place or not screen:
            return
        if self.wayland:
            size = place[3] if edge in (TOP, BOTTOM) else place[2]
            if self.wayland.reserve(window, place, edge, screen):
                self.zones[window] = size
            elif window not in self.wayland.bars:  # it is out of the screen
                self.zones.pop(window, None)
            self.changed = time.monotonic()
            return
        values = strut(place, edge, screen)
        if self.struts.get(window) != values:
            self.struts[window] = values
            self.x11.set(window, "_NET_WM_STRUT_PARTIAL", CARDINAL, values)
            self.x11.set(window, "_NET_WM_STRUT", CARDINAL, values[:4])

    def settle(self):
        """A panel that dodges windows is next to the bar but reserves nothing, so
        the space of the bar is not enough: windows would go below it. This looks
        at the result and adds what is missing, or takes away what is left.

        With several monitors, _NET_WORKAREA does not say what each one has."""
        self.changed = None
        if not self.wayland or len(self.wayland.outputs) != 1:
            return
        area, screen = self.x11.get_all(self.x11.root, "_NET_WORKAREA")[:4], self.x11.size(self.x11.root)
        if len(area) != 4 or not screen:
            return
        for edge in range(4):
            bars = {window: place for window, (kind, where) in self.windows.items()
                    if kind == "bar" and where == edge and window in self.zones
                    and (place := self.x11.place(window))}
            if not bars:
                continue
            last = max(bars, key=lambda window: taken(bars[window], edge, screen))
            size = bars[last][3] if edge in (TOP, BOTTOM) else bars[last][2]
            zone = self.zones[last] + taken(bars[last], edge, screen) - left_out(area, edge, screen)
            zone = min(max(zone, size), size + MOST_PANEL)
            if zone != self.zones[last]:
                self.zones[last] = zone
                self.wayland.extend(last, zone, screen)

    def events(self):
        event = Event()
        while self.x11.lib.XPending(self.x11.display):
            self.x11.lib.XNextEvent(self.x11.display, ctypes.byref(event))
            window = event.any.window
            if window == self.x11.root and event.type == PROPERTY_NOTIFY \
                    and event.any.atom == self.x11.atom("_NET_WORKAREA"):
                self.write_area()
            if window not in self.windows:
                continue
            kind, edge = self.windows[window]
            if event.type == DESTROY_NOTIFY:
                self.forget(window)
            elif event.type == CONFIGURE_NOTIFY and kind == "bar" and edge is not None:
                self.reserve(window, edge)
            elif event.type == PROPERTY_NOTIFY and event.any.atom in (
                    self.x11.atom("_NET_WM_WINDOW_TYPE"), self.x11.atom("WM_STATE")):
                # WM_STATE: the window manager took the window, and Wine wrote
                # its own list of states.
                self.apply(window)
            elif (event.type == PROPERTY_NOTIFY and kind == "widget"
                  and event.any.atom == self.x11.atom("_NET_WM_STATE")
                  and self.x11.atom(BELOW) not in self.x11.get_all(window, "_NET_WM_STATE")):
                # The Wine of Valve, and that of Bottles, which comes from it,
                # takes this state away when the program moves the window.
                self.x11.state(window, BELOW)
        # No XSync here: it would leave events in the queue of Xlib, where
        # select() does not see them. XPending has already sent everything.


def publish_work_area(x11, wayland):
    """KWin tells X11 programs the space that its panels leave (_NET_WORKAREA)
    only when it changes. If XWayland started after the panels, Wine would not
    know about them, so this reserves one pixel for a moment."""
    screen = x11.size(x11.root)
    for _attempt in range(20):
        if x11.get(x11.root, "_NET_WORKAREA") is not None:
            return
        wayland.reserve(None, (0, 0, screen[0], 1), TOP, screen)
        wayland.wait()  # the size of the surface arrives,
        wayland.wait()  # and KWin has it on the screen
        wayland.release(None)
        wayland.wait()
        time.sleep(0.1)


def main(path):
    # Ctrl+C in a terminal, or closing it, ends the launcher but not Wine.
    for number in (signal.SIGINT, signal.SIGHUP):
        signal.signal(number, signal.SIG_IGN)
    x11 = X11()
    try:
        wayland = Wayland()
        publish_work_area(x11, wayland)
    except OSError:
        wayland = None
    bridge = Bridge(x11, wayland, Path(f"{path}.area"))
    signal.alarm(OPENING)  # it ends if Wine does not start
    pipe = os.open(path, os.O_RDONLY)  # waits for medleyos-bridge.exe
    signal.alarm(0)
    connections = [pipe, x11.lib.XConnectionNumber(x11.display)]
    if wayland:
        connections.append(wayland.socket.fileno())
    rest = b""
    while True:
        bridge.events()
        wait = None if bridge.changed is None else max(bridge.changed + SETTLE - time.monotonic(), 0)
        ready, _, _ = select.select(connections, [], [], wait)
        if not ready:
            bridge.settle()
            continue
        if wayland and wayland.socket.fileno() in ready:
            wayland.read()
        if pipe in ready:
            data = os.read(pipe, 4096)
            if not data:
                return
            *lines, rest = (rest + data).split(b"\n")
            for line in lines:
                if line:
                    bridge.line(line)
                else:  # medleyos-bridge.exe asks if this is still here
                    Path(f"{path}.ok").touch()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__.strip())
    try:
        main(sys.argv[1])
    finally:
        os.unlink(sys.argv[1])
        Path(f"{sys.argv[1]}.area").unlink(missing_ok=True)
