#!/usr/bin/env python3
"""Generates the MedleyOS wallpaper and the theme previews.

The wallpaper is a hexagon mosaic with a dark gradient and a few accent
colored tiles. Everything comes from this script: there are no third-party
images. The seed is fixed, so two runs give the same result.

Usage (from the repository root):
    python3 tools/generate_wallpaper.py

Requires Pillow (`pip install pillow`, or your distribution's python3-pillow
or python3-pil package). Writes the images to files/system/usr/share/...;
commit them, because the image build does not run this script.
"""

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw

SEED = 2026
WIDTH, HEIGHT = 3840, 2160
SUPERSAMPLE = 2          # draw at twice the size and downscale to smooth the edges
HEX_RADIUS = 92          # hexagon radius in pixels of the final image
GAP = 5                  # gap between tiles

# Palette (the same as MedleyOSDark.colors).
GAP_COLOR = (13, 16, 20)
GRADIENT_START = (20, 26, 34)    # top left
GRADIENT_END = (18, 58, 60)      # bottom right
ACCENTS = [
    ((31, 168, 154), 0.55),      # teal, the most common
    ((59, 130, 196), 0.30),      # blue
    ((229, 168, 59), 0.15),      # amber, the rarest
]

ROOT = Path(__file__).resolve().parent.parent
WALLPAPER_DIR = ROOT / "files/system/usr/share/wallpapers/MedleyOS/contents/images"
PREVIEW_DIR = (ROOT / "files/system/usr/share/plasma/look-and-feel/"
               "org.medleyos.desktop/contents/previews")
OUTPUT_SIZES = [(3840, 2160), (2560, 1440), (1920, 1080)]


def lerp(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def hexagon(cx, cy, radius):
    """Vertices of a pointy-top hexagon."""
    return [(cx + radius * math.cos(math.radians(60 * i - 30)),
             cy + radius * math.sin(math.radians(60 * i - 30)))
            for i in range(6)]


def pick_accent(rng):
    value = rng.random()
    for color, weight in ACCENTS:
        if value < weight:
            return color
        value -= weight
    return ACCENTS[0][0]


def tile_color(rng, x, y):
    # Normalized position along the diagonal: 0 top left, 1 bottom right.
    t = min(1.0, max(0.0, (x / WIDTH) * 0.6 + (y / HEIGHT) * 0.4))
    base = lerp(GRADIENT_START, GRADIENT_END, t)

    # Accent tiles gather in a band that crosses the image diagonally,
    # towards the right, to keep the desktop icon area clear.
    band = abs((x / WIDTH) - 0.35 - (1 - y / HEIGHT) * 0.5)
    accent_probability = max(0.0, 0.16 - band * 0.35)
    if rng.random() < accent_probability:
        accent = pick_accent(rng)
        return lerp(base, accent, rng.uniform(0.55, 0.9))

    jitter = rng.uniform(-0.06, 0.06)
    return tuple(min(255, max(0, round(c * (1 + jitter)))) for c in base)


def render():
    rng = random.Random(SEED)
    scale = SUPERSAMPLE
    image = Image.new("RGB", (WIDTH * scale, HEIGHT * scale), GAP_COLOR)
    draw = ImageDraw.Draw(image)

    horizontal_step = math.sqrt(3) * HEX_RADIUS
    vertical_step = 1.5 * HEX_RADIUS
    rows = int(HEIGHT / vertical_step) + 2
    columns = int(WIDTH / horizontal_step) + 2

    for row in range(-1, rows):
        offset = horizontal_step / 2 if row % 2 else 0
        for column in range(-1, columns):
            cx = column * horizontal_step + offset
            cy = row * vertical_step
            color = tile_color(rng, cx, cy)
            points = [(px * scale, py * scale)
                      for px, py in hexagon(cx, cy, HEX_RADIUS - GAP / 2)]
            draw.polygon(points, fill=color)

    return image.resize((WIDTH, HEIGHT), Image.LANCZOS)


def main():
    image = render()
    WALLPAPER_DIR.mkdir(parents=True, exist_ok=True)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)

    for width, height in OUTPUT_SIZES:
        resized = image if (width, height) == image.size else image.resize((width, height), Image.LANCZOS)
        resized.save(WALLPAPER_DIR / f"{width}x{height}.png")

    image.resize((1920, 1080), Image.LANCZOS).save(
        PREVIEW_DIR / "fullscreenpreview.jpg", quality=88)
    image.resize((640, 360), Image.LANCZOS).save(PREVIEW_DIR / "preview.png")
    image.resize((640, 360), Image.LANCZOS).save(
        WALLPAPER_DIR.parent / "screenshot.png")
    print("Images written to", WALLPAPER_DIR, "and", PREVIEW_DIR)


if __name__ == "__main__":
    main()
