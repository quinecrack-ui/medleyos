# Hoja de ruta

## Fase 1: una base que compila y arranca

Estado: en curso (rama `fase-1-base`).

- Repositorio a partir de la plantilla de BlueBuild, con las imágenes firmadas con cosign.
- Dos variantes: general (`medleyos`) y Nvidia (`medleyos-nvidia`).
- Identidad de MedleyOS: `os-release` y logo.
- Tema global de Plasma propio aplicado a los usuarios nuevos: colores, panel, iconos, cursor y fondo generado por código.
- Apps preinstaladas: Firefox, Steam, Bottles, Flatseal, ProtonPlus y Waydroid.
- Requisitos de Easy Anti-Cheat Linux v2 que dependen del sistema: kernel y driver de Nvidia firmados por Fedora y Universal Blue, parámetros del kernel, `medleyos-check-anticheat` y acceso directo para instalar el Epic Games Launcher.
- README con compilación, ISO, máquina virtual, instalación sin tocar la EFI del NVMe, actualización y vuelta atrás.

Terminada cuando el pull request está abierto, la receta pasa `bluebuild validate`, el último flujo de GitHub Actions del PR termina sin errores y Joaquín ha hecho las comprobaciones de [comprobaciones-vm.md](comprobaciones-vm.md).

## Fase 2: asistente de primer arranque

Un asistente que se abre la primera vez que el usuario inicia sesión y le deja:

- Configurar Waydroid (descargar la imagen de Android con `waydroid init`, con o sin Google Apps).
- Instalar Docker y WinBoat si los pide.
- Elegir el aspecto (tema claro u oscuro, panel abajo o arriba).
- Juegos con antitrampas que no funcionan en Linux (Riot Vanguard en Valorant, Ricochet en Call of Duty, FACEIT, EA Javelin): un aviso por juego basado en el rastreador [Are We Anti-Cheat Yet](https://areweanticheatyet.com/), y una opción de "reiniciar en Windows" que arranque una sola vez la entrada Windows Boot Manager del firmware con `efibootmgr --bootnext`. Esa orden cambia una variable del firmware (BootNext) y no escribe en ninguna partición EFI. No se intentará esquivar ningún antitrampas.

Cosas a decidir al empezar:

- Ejecutar `medleyos-check-anticheat` desde el asistente y guiar al usuario por lo que falle.

- Docker en un sistema atómico: o va en la imagen desactivado por defecto y el asistente lo activa, o se añade con `rpm-ostree install` (más lento y rompe la idea de imagen única). Lo primero es lo que hace Bluefin DX.
- WinBoat: comprobar en su README de ese momento si sigue sin admitir Podman ni contenedores sin root.
- Waydroid con Nvidia funciona sin aceleración gráfica. El asistente debe avisarlo y configurar el renderizado por software en ese caso.
- Herramienta para el asistente: BlueBuild tiene un módulo `yafti`; valorar también una app Qt/QML propia para que encaje con Plasma.

## Fase 3: lanzador universal

Un programa registrado como manejador de tipos de archivo (entradas `.desktop` con `MimeType=` y `xdg-mime`):

| Archivo | Se abre con |
| --- | --- |
| `.exe`, `.msi` | Bottles (o Wine directamente) |
| `.apk` | Waydroid (`waydroid app install`) |
| `.deb` | Contenedor de Ubuntu con Distrobox |
| `.rpm` | Contenedor de Fedora con Distrobox |
| AppImage | Directamente, con permiso de ejecución |
| `.flatpakref`, `.flatpak` | Flatpak |

Antes de diseñarlo hay que estudiar blendOS, que ya instala APK, DEB y RPM con doble clic usando contenedores, y aprovechar lo que sirva: cómo registra los tipos de archivo, cómo crea y reutiliza los contenedores y cómo exporta al menú las apps instaladas dentro de ellos. Comprobar su licencia antes de reutilizar código.

## Fase 4: puente de escritorio para apps de Windows

Objetivo: que funcionen apps de Windows que dibujan en el escritorio (fondos animados como Wallpaper Engine y Lively Wallpaper, widgets de Rainmeter, barras ancladas a un borde, superposiciones) sin convertir Plasma en un escritorio tipo Windows. Se depura con Claude Code en la terminal de un equipo de pruebas, no en la nube.

Tres grupos de apps:

1. Las que dibujan en una capa del escritorio. Tienen puente general: implementar en Wine las piezas de Explorer que usan (la ventana `Progman`, el mensaje no documentado `0x052C` que crea la ventana `WorkerW`, la función `SHAppBarMessage`) y convertirlas en capas del escritorio de Plasma.
2. Las que modifican Explorer por dentro (StartAllBack, ExplorerPatcher, TranslucentTB, mods de Windhawk). No hay puente posible; solo un equivalente nativo en Plasma.
3. Las que controlan otras ventanas o todo el teclado (FancyZones, AutoHotkey). Wayland las limita a propósito; se resuelven en KWin (scripts) o con los portales.

Plan técnico:

- Wine usa por defecto su driver de X11 a través de XWayland. Su driver de Wayland se espera que madure hacia Wine 12, a principios de 2027. El puente empieza por X11 y pasa a layer-shell cuando el driver de Wayland esté listo.
- Estado de KWin comprobado el 19-12-2026 en su código fuente (`src/rulesettings.kcfg`): no hay regla de ventana para forzar el tipo de ventana; el tipo solo sirve para filtrar a qué ventanas se aplica una regla. Sí hay una regla `layer` que puede poner una ventana en la capa del escritorio (`desktop`), pero solo cambia el apilamiento, no el resto del comportamiento. Por tanto, el tipo hay que marcarlo desde Wine (`_NET_WM_WINDOW_TYPE_DESKTOP` o `_DOCK` en X11) o con un script de KWin. La documentación de usuario de KWin todavía describe la regla antigua, pero está desactualizada.
- Proyectos existentes a estudiar antes de escribir nada: wallpiper (capa de traducción para Wallpaper Engine con Proton, MIT, temprano), wallpaper-engine-kde-plugin (Plasma 6) y linux-wallpaperengine. Si mejoramos alguno, los cambios se envían al proyecto original.
- Pruebas solo con apps gratuitas: Lively Wallpaper y Rainmeter.
- WinBoat no sirve aquí: esas apps cambiarían el escritorio del Windows oculto, no el nuestro.

## Más adelante

- Mac: Darling solo abre apps gráficas muy sencillas. Se reconsidera si cambia.
- Logo definitivo y tema de SDDM (pantalla de inicio de sesión).
