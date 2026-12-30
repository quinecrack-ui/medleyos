#!/usr/bin/env python3
"""Generates the "MedleyOSMosaic" wallpaper and the previews of the theme.

Large rounded tiles rotated 45 degrees, like those of the logo, in dark tones
with a few in the MedleyOS colors. Everything comes from this script: there
are no third-party images. The seed is fixed, so two runs give the same result.

Usage (from the repository root):
    python3 tools/generate_mosaic_wallpaper.py

Requires Pillow. Commit the images that it writes, because the image build
does not run this script. The older hexagon wallpaper is in
generate_wallpaper.py.
"""

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw

SEED = 49
WIDTH, HEIGHT = 3840, 2160
SUPERSAMPLE = 2          # draw at twice the size and downscale to smooth the edges
STEP = 400               # distance between tiles, in pixels of the final image
GAP = 27
RADIUS = 70

BACKGROUND = (18, 38, 43)
DARK = [(20, 44, 49), (22, 51, 58), (24, 60, 64), (21, 48, 58), (26, 68, 71)]
ACCENTS = [(0.035, (229, 168, 59)), (0.07, (59, 130, 196)), (0.14, (31, 168, 154))]

ROOT = Path(__file__).resolve().parent.parent
WALLPAPER_DIR = ROOT / "files/system/usr/share/wallpapers/MedleyOSMosaic/contents/images"
PREVIEW_DIR = (ROOT / "files/system/usr/share/plasma/look-and-feel/"
               "org.medleyos.desktop/contents/previews")
OUTPUT_SIZES = [(3840, 2160), (2560, 1440), (1920, 1080)]


def tile_color(rng):
    dark, value = rng.choice(DARK), rng.random()
    return next((color for limit, color in ACCENTS if value < limit), dark)


def render():
    rng = random.Random(SEED)
    # The grid is drawn straight, on a square that covers the image once it is
    # rotated, and then turned.
    side = math.ceil(math.hypot(WIDTH, HEIGHT) / STEP + 1) * STEP * SUPERSAMPLE
    step, gap, radius = (n * SUPERSAMPLE for n in (STEP, GAP, RADIUS))
    grid = Image.new("RGB", (side, side), BACKGROUND)
    draw = ImageDraw.Draw(grid)
    for x in range(0, side, step):
        for y in range(0, side, step):
            draw.rounded_rectangle((x + gap / 2, y + gap / 2, x + step - gap / 2, y + step - gap / 2),
                                   radius, fill=tile_color(rng))
    grid = grid.rotate(45, Image.BICUBIC, fillcolor=BACKGROUND)
    left, top = (side - WIDTH * SUPERSAMPLE) // 2, (side - HEIGHT * SUPERSAMPLE) // 2
    return grid.crop((left, top, left + WIDTH * SUPERSAMPLE, top + HEIGHT * SUPERSAMPLE)).resize(
        (WIDTH, HEIGHT), Image.LANCZOS)


def main():
    image = render()
    WALLPAPER_DIR.mkdir(parents=True, exist_ok=True)
    for size in OUTPUT_SIZES:
        image.resize(size, Image.LANCZOS).save(WALLPAPER_DIR / f"{size[0]}x{size[1]}.png", optimize=True)
    image.resize((640, 360), Image.LANCZOS).save(WALLPAPER_DIR.parent / "screenshot.png")
    image.resize((1920, 1080), Image.LANCZOS).save(PREVIEW_DIR / "fullscreenpreview.jpg", quality=88)
    image.resize((640, 360), Image.LANCZOS).save(PREVIEW_DIR / "preview.png")
    print("Images written to", WALLPAPER_DIR, "and", PREVIEW_DIR)


if __name__ == "__main__":
    main()
