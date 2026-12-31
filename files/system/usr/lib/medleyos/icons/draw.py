"""Draws an app icon in the style of the Mosaic icons, from the logo of the app.

The logo is never redrawn or recolored: it is only scaled and placed on the
tile, so the app is still recognized. Only the tile, its light and the shadow
change. When the logo and the tile are too similar, a halo separates them.
"""

import colorsys
import io
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageChops, ImageDraw, ImageFilter

SIZE = 512           # of the drawing; the tile is designed on 64 units
UNIT = SIZE / 64
MAX_SIDE = 8192      # larger images are refused
RESAMPLE = Image.Resampling.LANCZOS

# The tile of the Mosaic icons, as four Bezier curves.
TILE = (((32, 2), (51, 2), (62, 5), (62, 32)), ((62, 32), (62, 59), (51, 62), (32, 62)),
        ((32, 62), (13, 62), (2, 59), (2, 32)), ((2, 32), (2, 5), (13, 2), (32, 2)))

# Color of the tile, from top to bottom.
LIGHT = ((243, 247, 247), (195, 210, 213))
DARK = ((66, 78, 91), (27, 34, 42))
TEAL = 0.48          # hue of MedleyOS, for logos without a color of their own
NAVY = 0.62
# For logos that do not stand out on the other tiles, such as black ones.
MORE = {"amber": ((255, 226, 160), (240, 178, 74)), "sky": ((190, 224, 250), (110, 168, 220))}
# Only when the user asks for more than three icons.
EXTRA = {"teal": ((98, 214, 200), (24, 140, 130)), "green": ((164, 222, 150), (74, 158, 84)),
         "purple": ((190, 160, 240), (112, 78, 184)), "pink": ((250, 190, 214), (222, 118, 162)),
         "red": ((240, 124, 112), (182, 48, 52)), "navy": ((72, 104, 168), (26, 44, 92))}
COUNT = 3
MOST = 12            # as many as there are tiles

# The logo in an icon that the user designs, in % of its usual size. With a
# larger one, the corners of the tile would cut it.
SIZES = (60, 120)

# Smallest distance (CIE76) between the border of a logo and the tile.
ENOUGH = 28


class BadImage(Exception):
    """The file is not an image that can be used."""


# --- Reading ---

def read(data):
    """The logo in the bytes of an image file, without its empty margins."""
    try:
        if is_svg(data):
            data = rasterize(data)
        image = Image.open(io.BytesIO(data))
        if image.format == "ICO":
            image.size = max(image.info["sizes"])
        if max(image.size) > MAX_SIDE:
            raise BadImage("too large")
        image = image.convert("RGBA")
    except BadImage:
        raise
    except Exception as error:  # Pillow raises many types for damaged files
        raise BadImage(str(error)) from error
    # The threshold leaves out soft shadows around the logo.
    box = image.getchannel("A").point(lambda a: 255 if a > 100 else 0).getbbox()
    if not box:
        raise BadImage("empty")
    return image.crop(box)


def is_svg(data):
    head = data[:4096].lstrip()
    return data[:2] == b"\x1f\x8b" or (head.startswith((b"<", b"\xef\xbb\xbf<")) and b"<svg" in data[:65536])


def rasterize(data):
    # From standard input, librsvg does not open other files.
    try:
        result = subprocess.run(["rsvg-convert", "--width", str(SIZE), "--height", str(SIZE),
                                 "--keep-aspect-ratio"], input=data, capture_output=True,
                                timeout=20, check=False)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise BadImage(str(error)) from error
    if result.returncode != 0:
        raise BadImage(result.stderr.decode(errors="replace"))
    return result.stdout


def letters(name):
    """A logo with the initials of an app that has no icon."""
    words = [word for word in name.split() if word[0].isalnum()] or ["?"]
    text = words[0][:2] if len(words) == 1 else words[0][0] + words[1][0]
    text = text[0].upper() + text[1:]
    logo = read(('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 60">'
                 '<text x="50" y="50" text-anchor="middle" font-family="sans-serif" '
                 f'font-weight="bold" font-size="52" fill="#1fa89a">{escape(text)}</text></svg>').encode())
    logo.info["letters"] = True
    return logo


# --- What the logo is like ---

def thumbnail(logo, side=64):
    return logo.resize((side, side), Image.Resampling.BOX)


def pixels(image):
    data = image.tobytes()
    step = len(image.getbands())
    return [data[i] for i in range(len(data))] if step == 1 else [
        tuple(data[i:i + step]) for i in range(0, len(data), step)]


def is_plate(logo):
    """True if the icon already is a full square, rounded square or circle."""
    width, height = logo.size
    if not 0.93 < width / height < 1.07:
        return False
    side = 64
    alpha = pixels(thumbnail(logo, side).getchannel("A"))
    if sum(a > 200 for a in alpha) > 0.93 * side * side:
        return True
    center = (side - 1) / 2
    wrong = sum((a > 127) != ((i % side - center) ** 2 + (i // side - center) ** 2 < (side / 2) ** 2)
                for i, a in enumerate(alpha))
    return wrong < 0.03 * side * side


def lab(color):
    linear = [(c / 255 / 12.92) if c <= 10 else ((c / 255 + 0.055) / 1.055) ** 2.4 for c in color[:3]]
    red, green, blue = linear
    xyz = ((0.4124 * red + 0.3576 * green + 0.1805 * blue) / 0.9505,
           0.2126 * red + 0.7152 * green + 0.0722 * blue,
           (0.0193 * red + 0.1192 * green + 0.9505 * blue) / 1.089)
    x, y, z = (v ** (1 / 3) if v > 0.008856 else 7.787 * v + 16 / 116 for v in xyz)
    return 116 * y - 16, 500 * (x - y), 200 * (y - z)


def distance(one, other):
    return sum((a - b) ** 2 for a, b in zip(lab(one), lab(other))) ** 0.5


def border(logo):
    """Colors of the logo where it meets the tile."""
    small = Image.new("RGBA", (66, 66))
    small.paste(thumbnail(logo), (1, 1))
    solid = small.getchannel("A").point(lambda a: 255 if a > 127 else 0)
    edge = ImageChops.subtract(solid, solid.filter(ImageFilter.MinFilter(3)))
    return [color for color, on in zip(pixels(small), pixels(edge)) if on]


def contrast(colors, tile):
    """How well a tile separates from the border of the logo.

    The 20th percentile: a small part may be close to the tile, but not a side
    of the logo.
    """
    middle = middle_color(tile)
    distances = sorted(distance(color, middle) for color in colors)
    return distances[len(distances) // 5] if distances else 0


def main_hue(logo):
    """The hue that covers most of the logo, or None if it has no color."""
    bins = [0.0] * 24
    for red, green, blue, alpha in pixels(thumbnail(logo)):
        hue, saturation, value = colorsys.rgb_to_hsv(red / 255, green / 255, blue / 255)
        if alpha > 127 and saturation > 0.25 and value > 0.2:
            bins[int(hue * 24) % 24] += saturation * value
    return (bins.index(max(bins)) + 0.5) / 24 if max(bins) > 64 * 64 * 0.02 else None


def color_tiles(logo, colors):
    """Tiles with the color of the logo, pale and deep, first the one that shows it better."""
    hue = main_hue(logo)
    hue = TEAL if hue is None else hue

    def tone(light, saturation):
        return tuple(round(c * 255) for c in colorsys.hls_to_rgb(hue, light, saturation))

    pale = (tone(0.90, 0.75), tone(0.74, 0.55))
    # A deep orange or yellow is brown. Navy is their opposite.
    hue = NAVY if 0.03 < hue < 0.2 else hue
    deep = (tone(0.36, 0.55), tone(0.17, 0.60))
    return sorted((pale, deep), key=lambda tile: contrast(colors, tile), reverse=True)


def color_tile(logo, colors):
    return color_tiles(logo, colors)[0]


def middle_color(tile):
    return tuple((a + b) // 2 for a, b in zip(*tile))


def tile_of(color, relief=True):
    """A tile of any color, which is the one in its middle."""
    if not relief:
        return color, color
    return (tuple(c + (255 - c) * 28 // 100 for c in color), tuple(c * 72 // 100 for c in color))


# --- Drawing ---

def tile_mask():
    points = []
    for a, b, c, d in TILE:
        for step in range(48):
            t = step / 48
            points.append(tuple(2 * UNIT * ((1 - t) ** 3 * a[i] + 3 * (1 - t) ** 2 * t * b[i]
                                            + 3 * (1 - t) * t * t * c[i] + t ** 3 * d[i])
                                for i in (0, 1)))
    mask = Image.new("L", (2 * SIZE, 2 * SIZE))
    ImageDraw.Draw(mask).polygon(points, fill=255)
    return mask.resize((SIZE, SIZE), RESAMPLE)


MASK = tile_mask()


def gradient(top, bottom):
    ramp = Image.linear_gradient("L").resize((SIZE, SIZE))
    return Image.composite(Image.new("RGB", (SIZE, SIZE), bottom),
                           Image.new("RGB", (SIZE, SIZE), top), ramp).convert("RGBA")


def finish(image, relief=True):
    """Cuts the tile and adds the light of its upper border."""
    if not relief:
        image.putalpha(MASK)
        return image
    inner = MASK.resize((SIZE - 24, SIZE - 24), RESAMPLE)
    inside = Image.new("L", (SIZE, SIZE))
    inside.paste(inner, (12, 12))
    rim = ImageChops.subtract(MASK, inside)
    fade = Image.linear_gradient("L").resize((SIZE, SIZE)).point(lambda v: (255 - v) // 2)
    image.paste((255, 255, 255, 255), (0, 0), ImageChops.multiply(rim, fade))
    image.putalpha(MASK)
    return image


def fit(logo, side):
    scale = side * UNIT / max(logo.size)
    return logo.resize([max(1, round(length * scale)) for length in logo.size], RESAMPLE)


def on_tile(logo, tile, colors, zoom=1.0, shadow=True, relief=True):
    """The logo as an object over a tile, with its shadow."""
    image = gradient(*tile)
    # At most 54 of the 60 units of the tile, or its corners would cut the logo.
    logo = fit(logo, min(54, (39 if is_plate(logo) or logo.info.get("letters") else 44) * zoom))
    place = ((SIZE - logo.width) // 2, (SIZE - logo.height) // 2)
    shape = Image.new("L", (SIZE, SIZE))
    shape.paste(logo.getchannel("A"), place)

    if shadow:
        shade = tuple(c // 5 for c in tile[1])
        soft = ImageChops.offset(shape, round(UNIT / 2), round(2 * UNIT)).filter(ImageFilter.GaussianBlur(UNIT))
        image.paste((*shade, 255), (0, 0), soft.point(lambda a: a * 38 // 100))
    if contrast(colors, tile) < ENOUGH:
        dark = sum(tile[0]) > 384
        halo = shape.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(UNIT / 2))
        image.paste((30, 40, 50, 255) if dark else (255, 255, 255, 255), (0, 0),
                    halo.point(lambda a: a * (45 if dark else 75) // 100))
    layer = Image.new("RGBA", (SIZE, SIZE))
    layer.paste(logo, place)
    return finish(Image.alpha_composite(image, layer), relief)


def whole(logo):
    """An icon that already has a background: its background fills the tile."""
    image = Image.new("RGBA", (SIZE, SIZE))
    base = round(60.5 * UNIT)
    # Larger copies underneath continue the background up to the corners.
    for scale in (1.32, 1.26, 1.2, 1.15, 1.1, 1.06, 1.03, 1):
        side = round(base * scale)
        copy = logo.resize((side, side), RESAMPLE)
        layer = Image.new("RGBA", (SIZE, SIZE))
        layer.paste(copy, ((SIZE - side) // 2, (SIZE - side) // 2))
        image = Image.alpha_composite(image, layer)
    opaque = Image.new("RGBA", (SIZE, SIZE), (*average(logo), 255))
    return finish(Image.alpha_composite(opaque, image))


def average(logo):
    colors = border(logo) or [(128, 128, 128)]
    return tuple(sum(color[i] for color in colors) // len(colors) for i in range(3))


def variants(logo, count=COUNT):
    """[(name, function)]: icons of the same logo, the clearest one first.

    The first three are always the same, whatever the count.

    Each function draws the icon; its argument makes the logo larger.
    """
    colors = border(logo)
    best, other = color_tiles(logo, colors)
    tiles = {"light": LIGHT, "dark": DARK, "color": best}
    clear = {name: contrast(colors, tile) for name, tile in (tiles | MORE).items()}
    # The three usual tiles; another one only takes the place of one that fails.
    order = sorted(clear, key=lambda name: (clear[name] < ENOUGH, name in MORE,
                                            -min(clear[name], 60)))[:3]
    if count > 3:
        rest = {name: tile for name, tile in (tiles | MORE | EXTRA | {"color2": other}).items()
                if name not in order}
        # Last, those too similar to the logo.
        order += sorted(rest, key=lambda name: contrast(colors, rest[name]) < ENOUGH)
    tiles |= MORE | EXTRA | {"color2": other}
    found = [(name, lambda zoom=1.0, tile=tiles[name]: on_tile(logo, tile, colors, zoom))
             for name in order]
    if is_plate(logo):
        found = [("whole", lambda zoom=1.0: whole(logo)), *found[:2], *found[3:], found[2]]
    return found[:count]


def custom(logo, color=None, size=100, shadow=True, relief=True):
    """(color, function): an icon with the background that the user chooses.

    Without a color, the one that `variants` would use. If the logo is not seen
    well on that color, it gets a halo, as the others.
    """
    colors = border(logo)
    color = color or middle_color(color_tile(logo, colors))
    tile = tile_of(color, relief)
    return color, lambda zoom=1.0: on_tile(logo, tile, colors, zoom * size / 100, shadow, relief)


def save(draw, folder, name, sizes):
    """Writes an icon in the folders of an icon theme."""
    normal, small = draw(), draw(1.18)
    for size in sizes:
        path = Path(folder) / f"{size}x{size}/apps/{name}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        (small if size <= 32 else normal).resize((size, size), RESAMPLE).save(path)
