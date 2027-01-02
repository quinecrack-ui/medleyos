"""Reserves the space of a docked bar in Wayland.

KWin does not read what X11 windows reserve (_NET_WM_STRUT) in a Wayland
session: only the surfaces of the layer-shell protocol can. For each bar this
makes one, transparent, of one pixel and without input, on the same edge. It is
in the layer "bottom", and KWin gives the space to the panels of Plasma first
because they are in the layer "top", so it does not matter which one came first.

It speaks the protocol of Wayland by itself, because the sandbox of Bottles has
no Python library for it. The numbers are those of the protocol files: the
position of each request and event in its interface.
"""

import os
import socket
import struct

LEFT, TOP, RIGHT, BOTTOM = range(4)  # ABE_* of Windows
ANCHORS = {TOP: 1, BOTTOM: 2, LEFT: 4, RIGHT: 8}
LAYER_BOTTOM, LAYER_TOP = 1, 2

WANTED = {"wl_compositor": 1, "wp_single_pixel_buffer_manager_v1": 1, "zwlr_layer_shell_v1": 1,
          "zxdg_output_manager_v1": 1}
DISPLAY, REGISTRY = 1, 2


def message(target, request, *arguments):
    """One request. Arguments: int, or str."""
    body = b""
    for argument in arguments:
        if isinstance(argument, str):
            text = argument.encode() + b"\0"
            body += struct.pack("=I", len(text)) + text + b"\0" * (-len(text) % 4)
        else:
            body += struct.pack("=i" if argument < 0 else "=I", argument)
    return struct.pack("=II", target, (8 + len(body)) << 16 | request) + body


def space(place, edge, root, outputs):
    """Which output a bar is in and how much it takes there, or None.

    place: x, y, width and height in X11. root: size of the X11 screen, which can
    be larger than that of Wayland (scaled screens). outputs: {number: (x, y,
    width, height)} in Wayland."""
    if not outputs:
        return None
    scale = root[0] / max(max(x + width for x, _y, width, _height in outputs.values()), 1)
    x, y, width, height = place
    middle = (x + width / 2) / scale, (y + height / 2) / scale
    for number, (left, top, wide, high) in outputs.items():
        if left <= middle[0] < left + wide and top <= middle[1] < top + high:
            return number, max(round((height if edge in (TOP, BOTTOM) else width) / scale), 1)
    return None


class Wayland:
    """Raises OSError if there is no Wayland, or without the protocols needed."""

    def __init__(self):
        name = os.environ.get("WAYLAND_DISPLAY") or "wayland-0"
        self.socket = socket.socket(socket.AF_UNIX)
        self.socket.connect(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/"), name))
        self.data = b""
        self.last = REGISTRY
        self.found = {}     # {interface: object}
        self.names = {}     # {number of the compositor: wl_output}
        self.logical = {}   # {xdg_output: wl_output}
        self.outputs = {}   # {wl_output: [x, y, width, height]}
        self.surfaces = {}  # {layer surface: wl_surface}
        self.bars = {}      # {X11 window: (layer surface, what it reserves)}
        self.synced = None
        self.send(DISPLAY, 1, REGISTRY)
        self.wait()  # for the list of what there is
        if not set(WANTED) <= set(self.found):
            raise OSError("the compositor has no layer-shell")
        for output in self.names.values():
            self.ask_place(output)
        self.wait()  # for the place of each output

    def new(self):
        self.last += 1
        return self.last

    def send(self, target, request, *arguments):
        self.socket.sendall(message(target, request, *arguments))

    def wait(self):
        callback = self.new()
        self.send(DISPLAY, 0, callback)
        while self.synced != callback:
            self.read()

    def read(self):
        """Handles what has arrived, and waits if there is nothing."""
        data = self.socket.recv(65536)
        if not data:
            raise OSError("the compositor closed the connection")
        self.data += data
        while len(self.data) >= 8:
            target, second = struct.unpack_from("=II", self.data)
            size = second >> 16
            if size < 8:
                raise OSError("the compositor sent something that is not Wayland")
            if len(self.data) < size:
                break
            body, self.data = self.data[8:size], self.data[size:]
            self.event(target, second & 0xffff, body)

    def event(self, target, number, body):
        if target == DISPLAY and number == 0:
            raise OSError(f"error of Wayland: {body[12:]}")
        if target == REGISTRY and number == 0:
            name, length = struct.unpack_from("=II", body)
            self.add(name, body[8:7 + length].decode())
        elif target == REGISTRY:
            self.outputs.pop(self.names.pop(struct.unpack("=I", body)[0], None), None)
        elif target in self.logical and number < 2:  # position or size
            self.outputs.setdefault(self.logical[target], [0, 0, 0, 0])[2 * number:2 * number + 2] = (
                struct.unpack("=ii", body))
        elif target in self.surfaces and number == 0:  # configure
            surface, buffer = self.surfaces[target], self.new()
            self.send(target, 6, struct.unpack_from("=I", body)[0])
            self.send(self.found["wp_single_pixel_buffer_manager_v1"], 1, buffer, 0, 0, 0, 0)
            self.send(surface, 1, buffer, 0, 0)
            self.send(surface, 6)
        elif target in self.surfaces:  # closed: its output is gone
            self.close(target)
        elif target > REGISTRY and target not in self.found.values() and len(body) == 4:
            self.synced = target  # the answer to wait()

    def add(self, name, interface):
        if interface in WANTED or interface == "wl_output":
            number = self.new()
            self.send(REGISTRY, 0, name, interface, 1, number)
            if interface != "wl_output":
                self.found[interface] = number
                return
            self.names[name] = number
            if set(WANTED) <= set(self.found) and self.outputs:  # connected later
                self.ask_place(number)

    def ask_place(self, output):
        number = self.new()
        self.logical[number] = output
        self.send(self.found["zxdg_output_manager_v1"], 1, number, output)

    def reserve(self, bar, place, edge, root, layer=LAYER_BOTTOM):
        """True if it is a new space, and False if it was already there."""
        wanted = space(place, edge, root, self.outputs)
        old = self.bars.get(bar)
        if old and old[1] == (wanted, edge) and old[0] in self.surfaces:
            return False
        self.release(bar)
        if not wanted:
            return False
        surface, region, panel = self.new(), self.new(), self.new()
        compositor = self.found["wl_compositor"]
        self.send(compositor, 0, surface)
        self.send(compositor, 1, region)
        self.send(surface, 5, region)  # empty: the clicks go to what is below
        self.send(region, 0)
        self.send(self.found["zwlr_layer_shell_v1"], 0, panel, surface, wanted[0], layer, "medleyos-bridge")
        self.send(panel, 0, 1, 1)
        self.send(panel, 1, ANCHORS[edge])
        self.send(panel, 2, wanted[1])
        self.send(surface, 6)
        self.surfaces[panel] = surface
        self.bars[bar] = panel, (wanted, edge)
        return True

    def extend(self, bar, zone, root):
        """Changes what a bar reserves, in pixels of X11, without a moment in between."""
        panel = self.bars[bar][0]
        scale = root[0] / max(max(x + width for x, _y, width, _height in self.outputs.values()), 1)
        if panel in self.surfaces:
            self.send(panel, 2, max(round(zone / scale), 1))
            self.send(self.surfaces[panel], 6)

    def close(self, panel):
        surface = self.surfaces.pop(panel, None)
        if surface:
            self.send(panel, 7)
            self.send(surface, 0)

    def release(self, bar):
        if bar in self.bars:
            self.close(self.bars.pop(bar)[0])
