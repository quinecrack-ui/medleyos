#!/usr/bin/env python3
"""Generates the image that stands for Wallpaper Engine in the wallpaper
settings: the MedleyOS wallpaper, darker, with a play symbol. It is not a logo
of Wallpaper Engine. Needs Pillow. The result is committed.
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance

SHARE = Path(__file__).resolve().parent.parent / "files/system/usr/share"
SOURCE = SHARE / "wallpapers/MedleyOS/contents/images/1920x1080.png"
RESULT = SHARE / "medleyos/wallpaper-engine-image/contents/images/1920x1080.png"


def main():
    image = ImageEnhance.Brightness(Image.open(SOURCE).convert("RGB")).enhance(0.45)
    scale = 4
    symbol = Image.new("L", (image.width * scale, image.height * scale))
    draw = ImageDraw.Draw(symbol)
    x, y, r = symbol.width / 2, symbol.height / 2, 200 * scale
    draw.ellipse((x - r, y - r, x + r, y + r), outline=255, width=22 * scale)
    draw.polygon([(x - r * 0.3, y - r * 0.5), (x - r * 0.3, y + r * 0.5), (x + r * 0.55, y)], fill=255)
    symbol = symbol.resize(image.size, Image.LANCZOS)
    image.paste((255, 255, 255), mask=symbol)
    image.save(RESULT, optimize=True)


if __name__ == "__main__":
    main()
