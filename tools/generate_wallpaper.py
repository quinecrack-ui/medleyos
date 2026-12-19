#!/usr/bin/env python3
"""Genera el fondo de pantalla de MedleyOS y las vistas previas del tema.

El fondo es un mosaico de hexágonos con un degradado oscuro y algunas
teselas de color de acento. Todo sale de este script: no hay imágenes de
terceros. La semilla es fija, así que dos ejecuciones dan el mismo resultado.

Uso (desde la raíz del repositorio):
    python3 tools/generate_wallpaper.py

Necesita Pillow (en Ubuntu: sudo apt install python3-pil).
Escribe las imágenes en files/system/usr/share/... y hay que hacer commit
de ellas: la imagen del sistema no ejecuta este script al compilar.
"""

import math
import random
from pathlib import Path

from PIL import Image, ImageDraw

SEED = 2026
WIDTH, HEIGHT = 3840, 2160
SUPERSAMPLE = 2          # se dibuja al doble y se reduce para suavizar bordes
HEX_RADIUS = 92          # radio del hexágono en píxeles de la imagen final
GAP = 5                  # separación entre teselas

# Paleta (la misma que MedleyOSDark.colors).
GAP_COLOR = (13, 16, 20)
GRADIENT_START = (20, 26, 34)    # arriba a la izquierda
GRADIENT_END = (18, 58, 60)      # abajo a la derecha
ACCENTS = [
    ((31, 168, 154), 0.55),      # verde azulado, el más frecuente
    ((59, 130, 196), 0.30),      # azul
    ((229, 168, 59), 0.15),      # ámbar, el más escaso
]

ROOT = Path(__file__).resolve().parent.parent
WALLPAPER_DIR = ROOT / "files/system/usr/share/wallpapers/MedleyOS/contents/images"
PREVIEW_DIR = (ROOT / "files/system/usr/share/plasma/look-and-feel/"
               "org.medleyos.desktop/contents/previews")
OUTPUT_SIZES = [(3840, 2160), (2560, 1440), (1920, 1080)]


def lerp(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def hexagon(cx, cy, radius):
    """Vértices de un hexágono con la punta hacia arriba."""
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
    # Posición normalizada en la diagonal: 0 arriba a la izquierda, 1 abajo a la derecha.
    t = min(1.0, max(0.0, (x / WIDTH) * 0.6 + (y / HEIGHT) * 0.4))
    base = lerp(GRADIENT_START, GRADIENT_END, t)

    # Las teselas de acento se concentran en una banda que cruza la imagen
    # en diagonal, más hacia la derecha, para dejar libre la zona de iconos.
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
    print("Imágenes generadas en", WALLPAPER_DIR, "y", PREVIEW_DIR)


if __name__ == "__main__":
    main()
