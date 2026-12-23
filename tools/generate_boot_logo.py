#!/usr/bin/env python3
"""Generates the logo of the boot splash (Plymouth theme "medleyos").

It is the MedleyOS logo (medleyos-logo.svg: four rounded tiles rotated 45
degrees) with the name below. If the SVG changes, change TILES here too.

Usage (from the repository root):
    python3 tools/generate_boot_logo.py

Requires Pillow and the Noto Sans font (Fedora: google-noto-sans-fonts,
Debian and Ubuntu: fonts-noto-core). Commit the image it writes, because the
image build does not run this script.
"""

import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = "Noto Sans:style=Bold"
TEXT = "MedleyOS"
TEXT_COLOR = (230, 232, 235)
TEXT_SIZE = 34
MARK_SIZE = 150          # logo width and height in pixels
TEXT_GAP = 14            # space between the logo and the name
SUPERSAMPLE = 8          # draw larger and downscale to smooth the edges

# Tiles of the SVG, in its 128x128 coordinates: (x, y, color).
TILES = [
    (22, 22, (31, 168, 154)),    # teal
    (66, 22, (59, 130, 196)),    # blue
    (22, 66, (229, 168, 59)),    # amber
    (66, 66, (230, 232, 235)),   # white
]
TILE_SIZE, TILE_RADIUS, VIEW_BOX = 40, 7, 128

OUTPUT = (Path(__file__).resolve().parent.parent
          / "files/system/usr/share/plymouth/themes/medleyos/watermark.png")


def draw_mark():
    """The four tiles, cropped to their edges and MARK_SIZE pixels wide."""
    scale = MARK_SIZE * SUPERSAMPLE / VIEW_BOX
    mark = None
    for x, y, color in TILES:
        # One transparent layer per tile, filled with the tile's own color,
        # so that rotating does not leave dark edges.
        layer = Image.new("RGBA", (round(VIEW_BOX * scale),) * 2, color + (0,))
        box = [round(v * scale) for v in (x, y, x + TILE_SIZE, y + TILE_SIZE)]
        ImageDraw.Draw(layer).rounded_rectangle(
            box, radius=round(TILE_RADIUS * scale), fill=color + (255,))
        # Pillow rotates counterclockwise and SVG clockwise.
        layer = layer.rotate(-45, resample=Image.Resampling.BICUBIC,
                             fillcolor=color + (0,))
        mark = layer if mark is None else Image.alpha_composite(mark, layer)
    mark = mark.crop(mark.getbbox())
    return mark.resize((MARK_SIZE, MARK_SIZE), Image.Resampling.LANCZOS)


def draw_text():
    font_file = subprocess.run(["fc-match", "-f", "%{file}", FONT],
                               check=True, capture_output=True, text=True).stdout
    font = ImageFont.truetype(font_file, TEXT_SIZE)
    left, top, right, bottom = font.getbbox(TEXT)
    image = Image.new("RGBA", (right - left, bottom - top), TEXT_COLOR + (0,))
    ImageDraw.Draw(image).text((-left, -top), TEXT, font=font, fill=TEXT_COLOR)
    return image


def main():
    mark, text = draw_mark(), draw_text()
    width = max(mark.width, text.width)
    logo = Image.new("RGBA", (width, mark.height + TEXT_GAP + text.height), (0, 0, 0, 0))
    logo.paste(mark, ((width - mark.width) // 2, 0))
    logo.paste(text, ((width - text.width) // 2, mark.height + TEXT_GAP))
    logo.save(OUTPUT)
    print(f"{OUTPUT}: {logo.width}x{logo.height}")


if __name__ == "__main__":
    main()
