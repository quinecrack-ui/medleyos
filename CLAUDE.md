# CLAUDE.md

Contexto para futuras sesiones de Claude en este repositorio.

## Proyecto

MedleyOS (repositorio e imagen: `medleyos`; lema: "NotSoAmbitiOS") es un sistema operativo libre basado en Fedora Atomic, construido con BlueBuild, con KDE Plasma 6 en Wayland (sin sesión X11). Objetivo: un solo escritorio donde se abren apps de Linux (Flatpak/Flathub), Windows (Steam con Proton, Bottles con Wine, y WinBoat con Docker para lo que Wine no aguante) y Android (Waydroid), cada una en su ventana. Se inspira en la idea de FlowOS (Velotic Studios), que es de pago y cerrado, sin copiar su nombre, su logo ni su aspecto. Mac queda fuera de la primera versión.

Lo lleva Joaquín, estudiante, quizá con un compañero de clase. Claude escribe casi todo el código; Joaquín prueba en sus equipos y revisa. La documentación debe bastar para que él mantenga cada pieza sin Claude.

## Reglas de trabajo

- Documentación y explicaciones en español, claras, sin relleno ni emojis. Nombres de variables y archivos de código en inglés.
- Trabajar en una rama y entregar por pull request, con commits pequeños y mensajes en español. Nunca merge ni push a `main`: lo hace Joaquín tras revisar.
- Comprobar en la documentación actual los nombres de imágenes, módulos de BlueBuild y paquetes antes de usarlos.
- Validar con `bluebuild validate recipes/recipe.yml` y `recipes/recipe-nvidia.yml`, y revisar el resultado de GitHub Actions en el PR.
- Apuntar cada decisión con su motivo en `docs/decisiones.md`, y los bloqueos en `docs/pendiente.md`.
- Nunca generar claves ni subir secretos. La clave privada de cosign está en el secreto `SIGNING_SECRET`; la pública es `cosign.pub`.
- Respetar la licencia de cada componente. Nada de Windows, Wallpaper Engine ni software de pago en la imagen.

## Estructura

- `recipes/recipe.yml` (variante general) y `recipes/recipe-nvidia.yml` (variante Nvidia, módulo `akmods` con `nvidia-open`). Lo común está en `recipes/common/`.
- Base: `ghcr.io/ublue-os/kinoite-main`, `image-version: 45` (Plasma 6.8).
- `files/system/` se copia a la raíz de la imagen: logo, tema global `org.medleyos.desktop`, esquema `MedleyOSDark`, fondo `MedleyOS`.
- `files/scripts/apply-theme-defaults.py` escribe los valores del tema en `/etc/xdg` al compilar.
- `tools/generate_wallpaper.py` genera el fondo; sus imágenes se suben al repositorio.
- Easy Anti-Cheat Linux v2 es requisito desde la fase 1: kernel de Fedora y driver de Nvidia de Universal Blue (claves que Epic reconoce), parámetros del kernel en `files/system/usr/lib/bootc/kargs.d/10-medleyos-anticheat.toml`, `medleyos-check-anticheat` y `medleyos-install-epic-launcher`. No compilar kernel ni añadir módulos de kernel propios, ni pedir inscribir MOK que no sean de Universal Blue. La firma cosign de la imagen no tiene nada que ver con Secure Boot. Los antitrampas con driver de kernel de Windows (Vanguard, Ricochet, FACEIT, Javelin) no se intentan esquivar.
- Fase 3: antes de diseñar el lanzador, estudiar blendOS (instala APK, DEB y RPM con doble clic usando contenedores).
- Encargo original de Joaquín: `docs/encargo-inicial.md`. Fases y estado: `docs/hoja-de-ruta.md`. Decisiones: `docs/decisiones.md`. Comprobaciones manuales: `docs/comprobaciones-vm.md`.

## Equipo de pruebas de Joaquín

PC con placa ASRock A520M-HVS, Ryzen 5 4600G, 32 GB de RAM y Nvidia RTX 4060 Ti de 8 GB. Discos: NVMe de 1 TB con Ubuntu 26.04 y COSMIC (sistema principal), SSD de 256 GB con Windows y un disco duro de 1 TB (partición NTFS vacía `Datos`) donde se instalará MedleyOS.

La partición EFI del NVMe la comparten Ubuntu y Windows y ya hubo que rehacerla una vez con bcdboot. MedleyOS no debe escribir nunca en ella: al instalar se selecciona solo el disco duro, el instalador crea allí su propia EFI y se arranca desde el menú de arranque de la placa. Todas las pruebas se hacen antes en una máquina virtual en Ubuntu (virt-manager o GNOME Boxes).

## Fase 4, tenerla presente

El puente de escritorio para apps de Windows (Wallpaper Engine, Lively Wallpaper, Rainmeter) se depura en local, con Claude Code en la terminal de un equipo de pruebas. Resumen técnico y estado de KWin en `docs/hoja-de-ruta.md`.
