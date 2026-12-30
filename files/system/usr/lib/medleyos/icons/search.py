"""Looks for the logo of an app on the internet, only when the user asks.

Three free catalogs, without an account or a key:
  Iconify  https://iconify.design/docs/api/  sets of logos in color
  Flathub  https://flathub.org               icons that Linux apps publish
  Papirus  https://github.com/PapirusDevelopmentTeam/papirus-icon-theme

Each one gets the words of the search, and nothing else about the computer.
Nothing here is part of the image. The logos belong to their owners.
"""

import json
import re
import unicodedata
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from . import draw

ICONIFY = "https://api.iconify.design"
# Sets of logos in color. The others are drawings for interfaces.
SETS = ("logos", "thesvg-color", "selfhst", "devicon", "skill-icons")
FLATHUB = "https://flathub.org/api/v2/search"
PAPIRUS = ("https://raw.githubusercontent.com/PapirusDevelopmentTeam/papirus-icon-theme/"
           "master/Papirus/64x64/apps/")
MAX_BYTES = 4 * 1024 * 1024
MOST = 12            # results shown
TIMEOUT = 10


def fetch(url, data=None):
    if not url.startswith("https://"):
        raise ValueError(url)
    headers = {"User-Agent": "medleyos-icons"}
    if data is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(data).encode()
    with urllib.request.urlopen(urllib.request.Request(url, data, headers), timeout=TIMEOUT) as answer:
        content = answer.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise ValueError("too large")
    return content


def words(text):
    """"Notepad++ (64-bit x64) 8.6" -> ["notepad"], to compare names."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"\(.*?\)|\b(x64|x86|64-bit|32-bit|v?\d+(\.\d+)+)\b", " ", text)
    return re.findall(r"[a-z0-9]+", text)


def rank(query, name):
    """How far a name is from the search: 0 is the same, None is another thing."""
    wanted, found = words(query), words(name)
    if not wanted or not found:
        return None
    if "".join(wanted) == "".join(found):
        return 0
    if set(wanted) <= set(found):
        return len(found) - len(wanted)
    # "Google Chrome" also finds "chrome", after the others.
    return 10 + len(wanted) if set(found) <= set(wanted) else None


def from_iconify(query):
    query = " ".join(words(query))
    parameters = urllib.parse.urlencode({"query": query, "limit": 64, "prefixes": ",".join(SETS)})
    answer = json.loads(fetch(f"{ICONIFY}/search?{parameters}"))
    for icon in answer["icons"]:
        prefix, _colon, name = icon.partition(":")
        if prefix not in SETS or re.search(r"wordmark|horizontal|-text\b", name):
            continue
        info = answer["collections"].get(prefix, {})
        credit = f"{info.get('name', prefix)} ({info.get('license', {}).get('title', '?')})"
        yield name, credit, f"{ICONIFY}/{prefix}/{urllib.parse.quote(name)}.svg"


def from_flathub(query):
    for app in json.loads(fetch(FLATHUB, {"query": query}))["hits"][:8]:
        if app.get("icon"):
            yield app["name"], f"Flathub ({app.get('project_license') or '?'})", app["icon"]


def from_papirus(query):
    parts = words(query)
    for name in dict.fromkeys(("-".join(parts), "".join(parts))):
        if name:
            yield name, "Papirus (GPL-3.0)", f"{PAPIRUS}{name}.svg"


def download(result):
    """The logo of a result, or None if it is not there or cannot be used."""
    distance, credit, url = result
    try:
        data = fetch(url)
        if url.startswith(PAPIRUS) and re.fullmatch(rb"[\w.+-]+\.svg", data.strip()):
            data = fetch(PAPIRUS + data.strip().decode())  # a link in the repository
        logo = draw.read(data)
    except (OSError, ValueError, draw.BadImage):
        return None
    # A long logo is the written name, which cannot be read in an icon.
    return (distance, credit, logo) if max(logo.size) < 1.7 * min(logo.size) else None


def same(one, other):
    """True if two logos look the same."""
    pairs = zip(draw.pixels(draw.thumbnail(one, 16)), draw.pixels(draw.thumbnail(other, 16)))
    return sum(abs(a[3] - b[3]) + sum(abs(x * a[3] - y * b[3]) for x, y in zip(a[:3], b[:3])) / 255
               for a, b in pairs) < 16 * 16 * 4 * 6


def search(query):
    """([(credit, logo)], whether any catalog answered)."""
    results = []

    def ask(source):
        try:
            return list(source(query))
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            print(f"{source.__name__}: {error}")
            return None

    with ThreadPoolExecutor(8) as pool:
        answers = list(pool.map(ask, (from_flathub, from_iconify, from_papirus)))
        for found in answers:
            for name, credit, url in found or []:
                distance = rank(query, name)
                if distance is not None:
                    results.append((distance, credit, url))
        results.sort(key=lambda result: result[0])
        logos = []
        for found in pool.map(download, results[:2 * MOST]):
            if found and not any(same(found[2], logo) for _credit, logo in logos):
                logos.append(found[1:])
    # Nothing is asked to Papirus before the downloads, so it does not count here.
    return logos[:MOST], bool(logos) or any(found is not None for found in answers[:2])
