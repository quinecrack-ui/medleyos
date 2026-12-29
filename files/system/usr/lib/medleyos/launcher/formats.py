"""Reads the files that the launcher opens, without running anything.

Every function takes a path or bytes, and returns None or an empty value when
the file is damaged or is not what it says. They must never raise because of
the content: these files come from the internet.
"""

import struct
import zipfile
from pathlib import Path

EXTENSIONS = {
    ".exe": "exe", ".msi": "msi", ".apk": "apk", ".deb": "deb", ".rpm": "rpm",
    ".appimage": "appimage", ".flatpak": "flatpak", ".flatpakref": "flatpakref",
}

# Extensions of documents. "invoice.pdf.exe" is a program that wants to look
# like a document.
DOCUMENTS = {
    ".pdf", ".doc", ".docx", ".odt", ".rtf", ".txt", ".xls", ".xlsx", ".ods", ".csv",
    ".ppt", ".pptx", ".odp", ".jpg", ".jpeg", ".png", ".gif", ".webp", ".mp3", ".mp4",
    ".mkv", ".avi", ".mov", ".zip", ".rar", ".7z", ".html", ".htm",
}
# Characters that change the direction of the text: "annexe\u202Efdp.exe" is
# shown as "annexeexe.pdf".
DIRECTION = set("\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\u200e\u200f")


def detect(path):
    """Kind of file, one of the values of EXTENSIONS, or None.

    The content decides. The extension only tells apart kinds that have the
    same container: an .apk is a ZIP file and an .msi an OLE document.
    """
    path = Path(path)
    extension = EXTENSIONS.get(path.suffix.lower())
    try:
        with open(path, "rb") as handle:
            head = handle.read(512)
    except OSError:
        return None
    if head.startswith(b"MZ"):
        return "exe"
    if head.startswith(b"\x7fELF"):
        return "appimage" if head[8:10] == b"AI" or extension == "appimage" else None
    if head.startswith(b"!<arch>\ndebian-binary"):
        return "deb"
    if head.startswith(b"\xed\xab\xee\xdb"):
        return "rpm"
    if head.startswith(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"):
        return "msi" if extension == "msi" else None
    if head.startswith(b"PK"):
        return "apk" if extension == "apk" else None
    if head.startswith(b"flatpak\x00"):
        return "flatpak"
    if b"[Flatpak Ref]" in head:
        return "flatpakref"
    return None


def looks_like_document(path):
    """True for a program whose name pretends to be a document."""
    name = Path(path).name
    if DIRECTION & set(name):
        return True
    return Path(Path(name).stem.rstrip(" .")).suffix.lower() in DOCUMENTS


# --- Windows programs (PE files) ---

MACHINES = {0x14C: "x86", 0x8664: "x64", 0x1C0: "arm", 0x1C4: "arm", 0xAA64: "arm64"}
RT_ICON, RT_GROUP_ICON, RT_VERSION, RT_MANIFEST = 3, 14, 16, 24
# Only this much of a program is searched for the marks of the installers. The
# marks are at the start of the data that follows the program.
SEARCH = 4 * 1024 * 1024


class Program:
    """The parts of a Windows program that the launcher needs."""

    def __init__(self, path):
        self.machine = None  # a value of MACHINES, or "16-bit"
        self.sections = []   # (name, virtual address, virtual size, offset, size)
        self.data = b""
        self.resources = {}  # {type: [bytes, ...]}
        self.icons = {}      # {id: bytes}
        try:
            with open(path, "rb") as handle:
                self._read(handle)
        except (OSError, struct.error, ValueError, IndexError, RecursionError):
            pass

    def _read(self, handle):
        head = handle.read(4096)
        if head[:2] != b"MZ":
            return
        [start] = struct.unpack_from("<I", head, 0x3C)
        handle.seek(start)
        head = handle.read(24 + 240 + 96 * 40)
        if head[:4] != b"PE\0\0":
            self.machine = "16-bit"
            return
        machine, count, _, _, _, optional = struct.unpack_from("<HHIIIH", head, 4)
        self.machine = MACHINES.get(machine, "unknown")
        [magic] = struct.unpack_from("<H", head, 24)
        directories = 24 + (112 if magic == 0x20B else 96)
        for index in range(min(count, 96)):
            name, size, address, raw, offset = struct.unpack_from(
                "<8sIIII", head, 24 + optional + 40 * index)
            self.sections.append((name.rstrip(b"\0"), address, size, offset, raw))
        end = max((offset + raw for _, _, _, offset, raw in self.sections), default=0)
        handle.seek(0)
        self.data = handle.read(SEARCH)
        handle.seek(end)
        self.overlay = handle.read(SEARCH)
        [address, size] = struct.unpack_from("<II", head, directories + 8 * 2)
        for _, start, length, offset, raw in self.sections:
            if address and start <= address < start + max(length, raw):
                handle.seek(offset)
                block = handle.read(min(raw, 32 * 1024 * 1024))
                self._read_resources(block, address - start, start)

    overlay = b""

    def _read_resources(self, block, root, address):
        def entries(offset):
            named, numbered = struct.unpack_from("<HH", block, offset + 12)
            for index in range(min(named + numbered, 4096)):
                yield struct.unpack_from("<II", block, offset + 16 + 8 * index)

        def leaves(offset, depth=0):
            for _, target in entries(root + offset):
                if target & 0x80000000:
                    if depth < 3:
                        yield from leaves(target & 0x7FFFFFFF, depth + 1)
                else:
                    where, size = struct.unpack_from("<II", block, root + target)
                    if where >= address:
                        yield block[where - address:where - address + size]

        for kind, target in entries(root):
            if kind not in (RT_ICON, RT_GROUP_ICON, RT_VERSION, RT_MANIFEST):
                continue
            if not target & 0x80000000:
                continue
            if kind == RT_ICON:
                for number, below in entries(root + (target & 0x7FFFFFFF)):
                    if below & 0x80000000:
                        found = next(leaves(below & 0x7FFFFFFF, 1), None)
                        if found:
                            self.icons[number] = found
            else:
                self.resources[kind] = list(leaves(target & 0x7FFFFFFF))

    def installer(self):
        """Name of the tool that made this installer, or None.

        None means "it does not look like an installer". It can be wrong in
        both directions, so nothing important depends on it (see windows.py).
        """
        names = {name for name, *_ in self.sections}
        manifest = b"".join(self.resources.get(RT_MANIFEST, []))
        version = b"".join(self.resources.get(RT_VERSION, [])).replace(b"\0", b"")
        if b"\xef\xbe\xad\xdeNullsoftInst" in self.overlay or b"Nullsoft.NSIS" in manifest:
            return "NSIS"
        if (b"Inno Setup Setup Data" in self.overlay or b"JR.Inno.Setup" in manifest
                or b"Inno Setup" in version or b"Inno Setup Setup Data" in self.data):
            return "Inno Setup"
        if b".wixburn" in names:
            return "WiX"
        if b"InstallShield" in version or b"InstallShield" in manifest:
            return "InstallShield"
        if b"Squirrel" in version or b"SquirrelAwareVersion" in version:
            # The version block of apps updated by Squirrel has the second
            # one too, but those have no data after the program.
            return "Squirrel" if self.overlay or b"Setup" in version else None
        if b"Wise Installation" in self.data:
            return "Wise"
        if b"requestedExecutionLevel" in manifest and b"requireAdministrator" in manifest:
            words = (b"setup", b"install")
            if any(word in version.lower() for word in words):
                return "unknown"
        return None

    def icon(self):
        """(extension, bytes) of the largest icon, or None."""
        for group in self.resources.get(RT_GROUP_ICON, [])[:1]:
            try:
                [count] = struct.unpack_from("<H", group, 4)
                found = []
                for index in range(min(count, 64)):
                    fields = struct.unpack_from("<BBBBHHIH", group, 6 + 14 * index)
                    image = self.icons.get(fields[7])
                    if image:
                        found.append((fields[0] or 256, fields[5], fields[:6], image))
            except struct.error:
                return None
            if not found:
                return None
            _, _, header, image = max(found, key=lambda item: item[:2])
            if image.startswith(b"\x89PNG"):
                return ".png", image
            # An .ico file with only that image.
            return ".ico", (struct.pack("<HHH", 0, 1, 1)
                            + struct.pack("<BBBBHHII", *header, len(image), 22) + image)
        return None


# --- Windows shortcuts (.lnk) ---

def read_link(data):
    """{"target", "arguments", "folder", "icon"} of a .lnk file, or None.

    Format: https://learn.microsoft.com/openspecs/windows_protocols/ms-shllink
    """
    try:
        size, flags = struct.unpack_from("<I16xI", data, 0)
        if size != 0x4C:
            return None
        position = size
        if flags & 1:  # list of shell items: the path is also below
            position += 2 + struct.unpack_from("<H", data, position)[0]
        target = ""
        if flags & 2:
            length, header, kind, _, base, _, suffix = struct.unpack_from("<7I", data, position)
            if kind & 1 and base:
                if header >= 0x24:
                    wide, wide_suffix = struct.unpack_from("<II", data, position + 28)
                    target = (_wide(data, position + wide)
                              + (_wide(data, position + wide_suffix) if wide_suffix else ""))
                else:
                    target = _narrow(data, position + base) + _narrow(data, position + suffix)
            position += length
        texts = []
        for bit in range(2, 7):  # description, relative path, folder, arguments, icon
            text = ""
            if flags & 1 << bit:
                [count] = struct.unpack_from("<H", data, position)
                position += 2
                length = count * 2 if flags & 0x80 else count
                text = data[position:position + length].decode(
                    "utf-16-le" if flags & 0x80 else "cp1252", errors="replace")
                position += length
            # Wine counts the final zero as part of the text.
            texts.append(text.partition("\0")[0])
        if not target:
            target = _environment_target(data, position)
        if not target:
            return None
        return {"target": target, "folder": texts[2], "arguments": texts[3], "icon": texts[4]}
    except (struct.error, ValueError):
        return None


def _wide(data, position):
    end = position
    while data[end:end + 2] not in (b"\0\0", b""):
        end += 2
    return data[position:end].decode("utf-16-le", errors="replace")


def _narrow(data, position):
    return data[position:data.index(b"\0", position)].decode("cp1252", errors="replace")


def _environment_target(data, position):
    """Path with variables such as %ProgramFiles%, in the extra blocks."""
    while position + 8 <= len(data):
        size, signature = struct.unpack_from("<II", data, position)
        if size < 8:
            return ""
        if signature == 0xA0000001:
            return _wide(data, position + 8 + 260)
        position += size
    return ""


# --- Android apps ---

def read_apk(path):
    """{"package", "abis"} of an .apk file, or None.

    abis: processors it has native code for. Empty means that it works on all.
    """
    try:
        with zipfile.ZipFile(path) as archive:
            info = archive.getinfo("AndroidManifest.xml")
            if info.file_size > 16 * 1024 * 1024:
                return None
            package = _manifest_package(archive.read(info))
            abis = {name.split("/")[1] for name in archive.namelist()
                    if name.startswith("lib/") and name.endswith(".so") and name.count("/") == 2}
    except (OSError, KeyError, zipfile.BadZipFile, struct.error, ValueError, IndexError,
            RuntimeError, NotImplementedError, EOFError):
        return None
    return {"package": package, "abis": abis} if package else None


def _manifest_package(data):
    """The "package" attribute of a compiled AndroidManifest.xml."""
    strings = []
    [position] = struct.unpack_from("<H", data, 2)
    while position + 8 <= len(data):
        kind, header, size = struct.unpack_from("<HHI", data, position)
        if size < 8:
            return None
        if kind == 0x0001:
            count, _, flags, start = struct.unpack_from("<IIII", data, position + 8)
            offsets = struct.unpack_from(f"<{min(count, 100000)}I", data, position + header)
            for offset in offsets:
                strings.append(_pool_string(data, position + start + offset, flags & 0x100))
        elif kind == 0x0102:
            name, _, _, count = struct.unpack_from("<IHHH", data, position + header + 4)
            if strings[name] != "manifest":
                return None
            for index in range(count):
                attribute = position + header + 20 + 20 * index
                key, raw, _, _, _, value = struct.unpack_from("<IIHBBI", data, attribute + 4)
                if strings[key] == "package":
                    package = strings[raw if raw != 0xFFFFFFFF else value]
                    valid = package.replace(".", "").replace("_", "")
                    return package if valid.isascii() and valid.isalnum() else None
            return None
        position += size
    return None


def _pool_string(data, position, utf8):
    def length(position, wide):
        if wide:
            [value] = struct.unpack_from("<H", data, position)
            if value & 0x8000:
                [low] = struct.unpack_from("<H", data, position + 2)
                return (value & 0x7FFF) << 16 | low, position + 4
            return value, position + 2
        value = data[position]
        if value & 0x80:
            return (value & 0x7F) << 8 | data[position + 1], position + 2
        return value, position + 1

    if utf8:
        _, position = length(position, False)
        count, position = length(position, False)
        return data[position:position + count].decode("utf-8", errors="replace")
    count, position = length(position, True)
    return data[position:position + 2 * count].decode("utf-16-le", errors="replace")
