#!/usr/bin/env python3
"""Hace que el tema MedleyOS sea el predeterminado para los usuarios nuevos.

Se ejecuta al compilar la imagen (módulo script de BlueBuild).

Cómo funciona: KDE lee su configuración por capas. Primero las carpetas del
sistema (XDG_CONFIG_DIRS, normalmente /etc/xdg) y encima la del usuario
(~/.config). Un usuario nuevo no tiene nada en ~/.config, así que ve lo que
pongamos aquí. Si luego cambia algo, se guarda en su ~/.config y manda lo suyo.

Fedora guarda además sus propios valores por defecto en
/usr/share/kde-settings/kde-profile/default/xdg. Si esa carpeta existe,
escribimos también en ella para que la marca de Fedora no tape la nuestra.

Usamos kwriteconfig6 (de KDE) en vez de copiar archivos enteros para no
borrar los valores que ya trae la imagen base en esos mismos archivos.
"""

import re
import subprocess
from pathlib import Path

LOOK_AND_FEEL = "org.medleyos.desktop"
COLOR_SCHEME_NAME = "MedleyOSDark"
COLOR_SCHEME_FILE = Path("/usr/share/color-schemes/MedleyOSDark.colors")
WALLPAPER_URL = "file:///usr/share/wallpapers/MedleyOS/"

TARGET_DIRS = [Path("/etc/xdg"),
               Path("/usr/share/kde-settings/kde-profile/default/xdg")]

# (archivo, [grupos anidados], clave, valor)
DEFAULTS = [
    ("kdeglobals", ["KDE"], "LookAndFeelPackage", LOOK_AND_FEEL),
    ("kdeglobals", ["KDE"], "widgetStyle", "Breeze"),
    ("kdeglobals", ["General"], "ColorScheme", COLOR_SCHEME_NAME),
    ("kdeglobals", ["Icons"], "Theme", "breeze-dark"),
    ("kcminputrc", ["Mouse"], "cursorTheme", "breeze_cursors"),
    ("kwinrc", ["org.kde.kdecoration2"], "library", "org.kde.breeze"),
    ("kwinrc", ["org.kde.kdecoration2"], "theme", "Breeze"),
    ("plasmarc", ["Theme"], "name", "default"),
    # Fondo por defecto para escritorios que se creen después del primer
    # inicio de sesión (por ejemplo, al conectar otro monitor).
    ("plasmarc", ["Wallpapers"], "defaultWallpaperTheme", "MedleyOS"),
    ("kscreenlockerrc", ["Greeter", "Wallpaper", "org.kde.image", "General"],
     "Image", WALLPAPER_URL),
    ("ksplashrc", ["KSplash"], "Theme", "org.kde.Breeze"),
]


def write(directory, file_name, groups, key, value):
    command = ["kwriteconfig6", "--file", str(directory / file_name)]
    for group in groups:
        command += ["--group", group]
    command += ["--key", key, value]
    subprocess.run(command, check=True)


def color_scheme_entries():
    """Lee el .colors y devuelve (grupos, clave, valor) de cada color.

    Plasma copia los colores del esquema dentro de kdeglobals; con solo
    poner el nombre del esquema no basta. Copiamos los grupos de colores
    y [WM]; [General] y [KDE] del esquema no hacen falta.
    """
    entries = []
    groups = None
    for raw_line in COLOR_SCHEME_FILE.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("["):
            # "[Colors:Header][Inactive]" -> ["Colors:Header", "Inactive"]
            groups = re.findall(r"\[([^\]]+)\]", line)
            continue
        if groups is None or groups[0] in ("General", "KDE"):
            continue
        key, value = line.split("=", 1)
        entries.append((groups, key, value))
    return entries


def main():
    colors = color_scheme_entries()
    for directory in TARGET_DIRS:
        if not directory.is_dir():
            print(f"{directory} no existe en esta imagen; se omite")
            continue
        for file_name, groups, key, value in DEFAULTS:
            write(directory, file_name, groups, key, value)
        for groups, key, value in colors:
            write(directory, "kdeglobals", groups, key, value)
        print(f"Tema MedleyOS escrito como predeterminado en {directory}")


if __name__ == "__main__":
    main()
