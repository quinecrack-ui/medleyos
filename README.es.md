# MedleyOS

*NotSoAmbitiOS*

Sí, he creado esto con IA. Solamente quería un OS que tuviera todo lo que necesitara sin tener que cambiar de un OS a otro. Espero que no me critiquen mucho.

Traducción al español de [README.md](README.md). Si las dos versiones no coinciden, la inglesa es la de referencia.

> [!WARNING]
> MedleyOS está en una fase temprana y una parte importante de lo previsto todavía no está implementada. No lo instales esperando el sistema terminado.
>
> Lo que hay hoy es Fedora Atomic con KDE Plasma, el tema de MedleyOS, Steam y Bottles preinstalados, archivos de Windows, Android y Linux que se abren con doble clic, y un asistente que prepara las apps de Android, WinBoat y los juegos con Easy Anti-Cheat. Abrir archivos es nuevo y se ha probado con pocos programas. El soporte para programas de Windows que dibujan en el escritorio, como Rainmeter, es aún más reciente: de momento solo ha pasado pruebas automáticas, no se ha usado en un ordenador real. Se ha usado en muy pocos ordenadores reales, así que pruébalo antes en una [máquina virtual](#probar-en-una-máquina-virtual). La [hoja de ruta](docs/roadmap.md), en inglés, detalla lo que añadirá cada fase.

> [!WARNING]
> Los virus hechos para Windows y Android también pueden afectarte en MedleyOS: pueden robar, cifrar o borrar tus archivos. Ningún antivirus viene activado. Abre solo programas de confianza y lee [Virus y malware](#virus-y-malware).

MedleyOS es un sistema operativo libre y de código abierto basado en Fedora Atomic, con KDE Plasma 6 en Wayland. El objetivo es un solo escritorio donde las apps de Linux, Windows y Android se abren unas junto a otras, cada una en su ventana:

- Apps de Linux: Flatpak, con Flathub como fuente principal.
- Juegos de Windows: Steam con Proton.
- Programas de Windows: Bottles (Wine), y WinBoat para los programas que Wine no puede ejecutar.
- Apps de Android: Waydroid.

Un doble clic abre un archivo de Windows, Android o Linux con lo que corresponde (ver [Abrir archivos de Windows, Android y Linux](#abrir-archivos-de-windows-android-y-linux)).

El sistema se puede personalizar igual que cualquier otro escritorio KDE Plasma. Las apps de macOS quedan fuera de la primera versión.

La hoja de ruta del proyecto y el motivo de cada decisión están en [`docs/`](docs/), en inglés.

## Ediciones

| Imagen | Para |
| --- | --- |
| `ghcr.io/quinecrack-ui/medleyos` | Gráficos AMD o Intel, y máquinas virtuales |
| `ghcr.io/quinecrack-ui/medleyos-nvidia` | Nvidia GeForce serie RTX 20 o posterior y serie GTX 16 (driver `nvidia-open`) |

Las tarjetas Nvidia más antiguas (serie GTX 10 y anteriores) no funcionan con la edición Nvidia.

## Cómo funciona

MedleyOS no se instala paquete a paquete como una distribución de Linux tradicional. Es una imagen de contenedor que GitHub Actions compila entera cada día; tu equipo descarga y arranca la imagen completa. Una actualización no puede quedarse a medias, y siempre puedes volver a la versión anterior.

La imagen se construye con [BlueBuild](https://blue-build.org), que convierte una receta YAML en un Containerfile. La base es `ghcr.io/ublue-os/kinoite-main:45` de [Universal Blue](https://universal-blue.org): Fedora Kinoite 45 (KDE Plasma 6.8) con códecs y algunas correcciones. Encima, MedleyOS añade:

- Un asistente que se abre en el primer inicio de sesión y prepara lo que necesita una decisión del usuario (ver [Asistente de primer arranque](#asistente-de-primer-arranque)).
- Waydroid, Distrobox y Docker como paquetes del sistema, porque necesitan integrarse con el kernel y los contenedores. Docker está apagado hasta que lo pidas.
- Un complemento de Plasma que reproduce fondos de Wallpaper Engine (ver [Wallpaper Engine](#wallpaper-engine)).
- Firefox, Steam, Bottles, Flatseal y ProtonPlus como Flatpak, que se instalan solos en el primer arranque.
- Soporte opcional para Easy Anti-Cheat Linux v2: una orden que activa los ajustes del kernel que exige (desactivados por defecto, porque quitan la hibernación y las herramientas de undervolt), una orden que comprueba si tu equipo cumple sus requisitos y un acceso directo para instalar el Epic Games Launcher oficial (ver [Juegos con antitrampas](#juegos-con-antitrampas)).
- La identidad de MedleyOS (`/etc/os-release` y logo) y su tema global: esquemas de colores propios, oscuro y claro, iconos propios (Breeze para lo que no cubren), cursor Breeze, una barra arriba, un dock abajo, un menú de aplicaciones con una zona para Linux, otra para Windows y otra para Android, y un fondo de mosaico. Los iconos y el fondo se generan por código.

### Estructura del repositorio

| Ruta | Contenido |
| --- | --- |
| `recipes/recipe.yml` | Receta de la edición general |
| `recipes/recipe-nvidia.yml` | Receta de la edición Nvidia: lo mismo más el driver |
| `recipes/common/` | Módulos comunes a las dos ediciones |
| `files/system/` | Archivos que se copian tal cual a la raíz de la imagen |
| `files/scripts/apply-theme-defaults.py` | Script que se ejecuta al compilar y hace que el tema de MedleyOS sea el predeterminado para usuarios nuevos |
| `files/system/usr/bin/medleyos-open`, `files/system/usr/lib/medleyos/launcher/` | El lanzador que abre archivos de Windows, Android y Linux, y sus módulos |
| `files/scripts/set-file-associations.py` | Script de compilación que hace que el lanzador abra esos archivos por defecto |
| `files/src/kcm_medleyos_*/`, `files/src/common/` | Código de las páginas de MedleyOS de Preferencias del sistema (C++ y QML) y de lo que comparten, que se compilan en una etapa aparte (`recipes/common/stages.yml`, `files/scripts/build-kcms.sh`) |
| `files/src/medleyos_welcome/` | Código del asistente de primer arranque (C++ y QML), que se compila en la misma etapa |
| `files/src/plasmoid_medleyos_*/` | Elementos de los paneles: el menú de aplicaciones, el nombre de la aplicación en uso y el aviso de una versión más nueva |
| `files/scripts/build-mosaic.sh`, `files/scripts/mosaic/` | Compilan en su propia etapa el dock con marcas de color y los botones de las ventanas, que son los de KDE con un parche |
| `files/src/medleyos_bridge/`, `files/scripts/build-windows-bridge.sh`, `files/system/usr/lib/medleyos/bridge/` | El puente para programas de Windows que dibujan en el escritorio: la parte que se ejecuta en Wine (C), que se compila en su propia etapa, y la que informa a KWin de sus ventanas (Python). `files/system/usr/share/kwin/scripts/medleyos-bridge/` mantiene los fondos en su sitio |
| `files/scripts/build-wallpaper-engine.sh`, `check-wallpaper-engine.sh`, `wallpaper-engine-*.patch` | Compilan en su propia etapa el complemento de Wallpaper Engine para Plasma, con los cambios de MedleyOS, y comprueban que se puede cargar |
| `files/scripts/make-wallpaper-engine-view.py`, `add-live-wallpapers.py` | Hacen que el tipo de fondo "Imagen" de Plasma muestre los fondos de Wallpaper Engine |
| `files/scripts/configure-services.sh` | Script de compilación que deja Docker apagado, activa el aviso de actualizaciones y comprueba que están los programas que necesitan las órdenes |
| `files/scripts/update-anticheat-list.py` | Actualiza la lista de juegos con antitrampas, en cada compilación o a mano |
| `files/scripts/disable-plasma-welcome.sh` | Script de compilación que impide que el Centro de bienvenida de Plasma se abra solo, porque MedleyOS tiene su propio asistente |
| `files/scripts/disable-automatic-updates.sh` | Script que se ejecuta al compilar y desactiva las actualizaciones automáticas del sistema que trae la imagen base |
| `files/system/usr/bin/medleyos-*` | Órdenes de MedleyOS: aspecto, Android, WinBoat, Wallpaper Engine, actualizaciones del sistema, antitrampas, juegos que no funcionan, el lanzador, antivirus, aislamiento de los programas de Windows y copias, programas de Windows que dibujan en el escritorio, reiniciar en Windows e instalador del Epic Games Launcher. Cada una se explica con `--help` |
| `tests/` | Pruebas de la lógica de esas órdenes y de las traducciones |
| `files/scripts/set-boot-splash.sh`, `check-boot-splash.sh` | Scripts que se ejecutan al compilar: ponen la pantalla de arranque de MedleyOS y comprueban que está en el initramfs |
| `tools/generate_window_buttons.py` | Genera los botones de ventana para las aplicaciones que dibujan los suyos |
| `tools/generate_boot_logo.py` | Genera el logo de la pantalla de arranque |
| `tools/generate_wallpaper.py` | Genera el fondo de pantalla y las vistas previas del tema |
| `.github/workflows/build.yml` | Flujo de GitHub Actions que compila y firma las dos ediciones |
| `.github/workflows/checks.yml` | Comprobaciones rápidas: shellcheck, las pruebas y el formato de los archivos del sistema |
| `.github/workflows/bridge.yml` | Prueba ese puente con el Wine de Bottles y con KWin |
| `.github/workflows/build-iso.yml` | Flujo que se lanza a mano y crea las ISO de instalación |
| `iso/medleyos-branding.tmpl` | Plantilla de Lorax que pone el nombre de MedleyOS en el instalador |
| `cosign.pub` | Clave pública para verificar las firmas de las imágenes |

### Tema

El tema global (Look and Feel) está en `files/system/usr/share/plasma/look-and-feel/org.medleyos.desktop/`. `contents/defaults` fija colores, iconos, cursor y decoración de ventanas, y `contents/layouts/org.kde.plasma.desktop-layout.js` crea la barra y el dock y pone el fondo la primera vez que un usuario inicia sesión. Al compilar, `apply-theme-defaults.py` escribe los mismos valores en `/etc/xdg`, donde KDE lee los valores predeterminados del sistema. Los usuarios nuevos los heredan; lo que cada usuario cambie se guarda en su `~/.config` y tiene prioridad.

Las actualizaciones no cambian el escritorio de las cuentas que ya existen, porque Plasma guarda el panel y el fondo en la carpeta de cada usuario en el primer inicio de sesión. En una cuenta que ya tenía MedleyOS, abre Preferencias del sistema > Apariencia y barra y pulsa «Usar Mosaico». Conserva tu fondo y guarda tus paneles, y la misma página los recupera. Cada uno de los dos escritorios recuerda los ajustes de sus paneles. Los iconos y los botones de las ventanas sí llegan con la actualización, salvo que hubieras elegido otros.

El menú de aplicaciones tiene una zona para las de Linux, otra para las de Windows y otra para las de Android. En cada una van primero tus favoritos: haz clic derecho en una aplicación para añadirla o quitarla. Para buscar, empieza a escribir. En el dock, una pieza azul marca las aplicaciones de Windows y una ámbar las de Android. Si prefieres el menú de Plasma, o si ya tenías MedleyOS antes de este menú, cámbialo con el interruptor de Preferencias del sistema > Apariencia y barra, o con `medleyos-appearance menu plasma` y `medleyos-appearance menu medleyos`. Los botones de las ventanas son la decoración llamada MedleyOS en Preferencias del sistema > Colores y temas > Decoración de ventanas, donde puedes elegir otras.

Con Mosaico, Firefox, los navegadores derivados de él y las aplicaciones GTK (las de GNOME, Bottles) también tienen esos botones, aunque dibujan los suyos. Cierra y abre la aplicación para verlos. Algunas, como Steam, Epic Games Launcher, Chromium o VSCodium, no dejan que otros cambien sus botones. Se desactiva con un interruptor en Preferencias del sistema > Apariencia y barra, o con `medleyos-window-buttons off`. `medleyos-window-buttons --help` dice qué archivos cambia.

Para aplicar el tema completo a una cuenta que viene de otro sistema Fedora Atomic, ejecuta esto con ese usuario, sin `sudo`. Sustituye los paneles y el fondo, y no los guarda:

```bash
plasma-apply-lookandfeel -a org.medleyos.desktop --resetLayout
```

La pantalla de arranque es el tema de Plymouth de `files/system/usr/share/plymouth/themes/medleyos/`. `tools/generate_boot_logo.py` genera su logo, y `files/scripts/set-boot-splash.sh` lo pone como predeterminado al compilar la imagen.

Para cambiar el fondo, edita los parámetros del principio de `tools/generate_mosaic_wallpaper.py` (semilla, colores, tamaño de las teselas) y ejecútalo desde la raíz del repositorio. Necesita Pillow. `tools/generate_icons.py` dibuja los iconos y no necesita nada más:

```bash
python3 tools/generate_mosaic_wallpaper.py
python3 tools/generate_icons.py
```

Haz commit de las imágenes generadas. La compilación de la imagen no ejecuta este script.

## Compilación

No hace falta compilar nada en local. Cada push y cada pull request ejecuta el flujo `bluebuild` en GitHub Actions, que compila las dos ediciones. También se ejecuta cada día a las 06:00 UTC para recoger las actualizaciones de Fedora y Universal Blue. Las compilaciones de `main` se firman con cosign y se publican en GitHub Container Registry.

Para validar las recetas antes de subir cambios:

```bash
cargo install blue-build --locked
bluebuild validate recipes/recipe.yml
bluebuild validate recipes/recipe-nvidia.yml
```

### Firma de las imágenes

Las imágenes se firman con [cosign](https://github.com/sigstore/cosign). La clave privada solo está en el secreto del repositorio `SIGNING_SECRET`; la pública es `cosign.pub`. No subas nunca la clave privada (`cosign.key`); `.gitignore` ya la excluye. Para verificar una imagen publicada:

```bash
cosign verify --key cosign.pub ghcr.io/quinecrack-ui/medleyos
```

La firma de imágenes con cosign no tiene nada que ver con Secure Boot.

## Crear la ISO de instalación

La ISO se crea a partir de una imagen publicada, así que los paquetes de las imágenes en GitHub tienen que ser públicos.

Descarga las ISO ya creadas desde la página [Releases](https://github.com/quinecrack-ui/medleyos/releases) del repositorio. Cada release se llama `iso-AAAAMMDD-N` y tiene las ISO de las dos ediciones: `medleyos.iso` (general) y `medleyos-nvidia.iso` (Nvidia). GitHub no acepta archivos de 2 GiB o más en una release, así que cada ISO está dividida en partes que se juntan después de descargarlas. Cuando las notas de la release enlacen también a las ISO enteras en SourceForge, puedes descargar esas y saltarte el apartado siguiente.

### Juntar las partes

1. Descarga de una misma release todas las partes de tu edición (`medleyos.iso.part01`, `medleyos.iso.part02` y siguientes) y su suma de comprobación (`medleyos.iso-CHECKSUM`) en la misma carpeta, sin archivos de otras releases. Los ejemplos usan la carpeta Descargas.
2. Comprueba que tienes espacio libre: al juntarlas hace falta otra vez lo que ocupa la ISO, unos 6 GB en la edición general y 9 GB en la edición Nvidia. El disco no puede ser FAT32, que no admite archivos de más de 4 GB.
3. Junta las partes y comprueba el resultado con las órdenes de tu sistema.

Las órdenes son para la edición general. Para la edición Nvidia, escribe `medleyos-nvidia.iso` en lugar de `medleyos.iso` en todas. Las notas de cada release tienen las órdenes exactas para sus archivos.

Linux, en una terminal (si tu carpeta se llama `Downloads`, cambia el nombre en la primera orden):

```bash
cd ~/Descargas
cat medleyos.iso.part* > medleyos.iso
sha256sum -c medleyos.iso-CHECKSUM
```

macOS, en la aplicación Terminal (la carpeta se llama `Downloads` aunque el Finder muestre "Descargas"):

```bash
cd ~/Downloads
cat medleyos.iso.part* > medleyos.iso
shasum -a 256 -c medleyos.iso-CHECKSUM
```

En Linux y macOS, la última orden tiene que responder `medleyos.iso: OK` (o `La suma coincide`, según el idioma).

Windows, en el símbolo del sistema (busca `cmd` en el menú Inicio; estas órdenes no funcionan en PowerShell):

```bat
cd /d "%USERPROFILE%\Downloads"
copy /b medleyos.iso.part01+medleyos.iso.part02+medleyos.iso.part03+medleyos.iso.part04 medleyos.iso
certutil -hashfile medleyos.iso SHA256
type medleyos.iso-CHECKSUM
```

Escribe todas las partes que hayas descargado, en orden; el número de partes puede cambiar de una release a otra, y la edición Nvidia tiene más. El código largo que muestra `certutil` tiene que ser igual al que aparece al principio de la última línea.

Si la comprobación falla, falta una parte o alguna no se descargó entera: compara el tamaño de cada una con el que aparece en la página de la release y vuelve a descargarla. Si es correcta, puedes borrar las partes.

### Publicar una release

Los mantenedores publican una release nueva con el flujo `build-iso`: en la pestaña Actions, elige "build-iso" y "Run workflow". Crea las ISO de las dos ediciones, las guarda como artefactos de la ejecución durante 7 días y publica una release con las ISO en partes. Para volver a publicar las ISO de una ejecución anterior sin crearlas de nuevo, escribe su identificador en `from_run`; así se actualiza la release de esa ejecución. El texto que escribas en `notice` sale como advertencia al principio de las notas. El instalador de estas ISO muestra el nombre de MedleyOS.

El flujo también sube las ISO enteras a SourceForge y las enlaza en las notas de la release si existen tres ajustes del repositorio (Settings > Secrets and variables > Actions): el secreto `SOURCEFORGE_SSH_KEY`, una clave SSH privada cuya clave pública esté añadida a la cuenta de SourceForge, y las variables `SOURCEFORGE_USER` y `SOURCEFORGE_PROJECT` (el nombre corto del proyecto). Si faltan o SourceForge no está disponible, la release solo tiene las partes.

### Crear una ISO en tu equipo

Si prefieres crear la ISO en tu equipo, necesitas Podman (o Docker) y la herramienta `bluebuild`. El instalador de una ISO creada así dice que instala Fedora, porque `bluebuild generate-iso` no puede aplicar la plantilla con la marca de MedleyOS (`iso/medleyos-branding.tmpl`). El sistema instalado es MedleyOS en los dos casos. En Fedora, `sudo dnf install podman cargo`; en Debian o Ubuntu, `sudo apt install podman cargo`. Después:

```bash
cargo install blue-build --locked
```

Edición general:

```bash
sudo ~/.cargo/bin/bluebuild generate-iso --iso-name medleyos.iso \
  image ghcr.io/quinecrack-ui/medleyos:latest
```

Edición Nvidia:

```bash
sudo ~/.cargo/bin/bluebuild generate-iso --iso-name medleyos-nvidia.iso \
  image ghcr.io/quinecrack-ui/medleyos-nvidia:latest
```

La ISO se guarda en la carpeta actual. Ocupa varios GB y tarda un rato. El instalador es Anaconda, que pide un nombre de usuario y una contraseña antes de instalar.

### Secure Boot y el driver de Nvidia

El driver de Nvidia es un módulo del kernel firmado con la clave de Universal Blue, no con la de Fedora. La ISO deja esa clave preparada para inscribirla como MOK (Machine Owner Key). En el primer arranque después de instalar aparece una pantalla azul de MokManager: elige "Enroll MOK" y escribe la contraseña `universalblue`. La clave de Universal Blue es una de las que Epic acepta para Easy Anti-Cheat. La edición general usa el kernel de Fedora sin módulos añadidos y no necesita esta clave.

Importante para la edición Nvidia si activas el soporte de antitrampas: añade `lockdown=integrity` a los parámetros del kernel (ver [Juegos con antitrampas](#juegos-con-antitrampas)). Con lockdown, el kernel solo carga módulos firmados con claves en las que confía, y con Secure Boot desactivado no tiene en cuenta las MOK inscritas. Si Secure Boot está desactivado, o la clave no se inscribió, el driver de Nvidia no se carga y puedes quedarte con la pantalla en negro o sin sesión gráfica. `medleyos-anticheat enable` se niega a seguir en la edición Nvidia si Secure Boot está desactivado, pero el problema puede aparecer igual si desactivas Secure Boot después o se borra la clave. Sin el soporte de antitrampas, que es lo predeterminado, el driver de Nvidia se carga con Secure Boot activado o sin él.

Si te pasa, prueba esto en orden. Los tres primeros pasos no necesitan el menú de arranque.

1. Activa Secure Boot en la configuración del firmware y reinicia. Es la causa más habitual, y basta con esto si la clave ya estaba inscrita.
2. Si Secure Boot está activado pero la pantalla azul de MokManager no apareció, o la saltaste, la clave no está inscrita. Cambia a una consola de texto con Ctrl+Alt+F3 (la consola no necesita el driver de Nvidia), inicia sesión y vuelve a preparar la clave:

    ```bash
    sudo mokutil --import /etc/pki/akmods/certs/akmods-ublue.der
    systemctl reboot
    ```

    `mokutil` pide una contraseña; usa `universalblue` o cualquiera que vayas a recordar. En el siguiente arranque aparece MokManager: elige "Enroll MOK" y escribe esa contraseña.
3. Si no puedes usar Secure Boot, desactiva el soporte de antitrampas desde la consola de texto y reinicia (el interruptor de Preferencias del sistema necesita el escritorio, así que aquí usa la orden). Los juegos con Easy Anti-Cheat Linux v2 no funcionarán hasta que lo vuelvas a activar:

    ```bash
    sudo medleyos-anticheat disable
    systemctl reboot
    ```

4. Si ni siquiera funciona la consola de texto, usa el menú de arranque. MedleyOS arranca con GRUB, que esconde su menú si el arranque anterior fue bien: mantén pulsada Mayúsculas, o pulsa Esc varias veces, justo después del logo del firmware para que aparezca. Elige la entrada de MedleyOS, pulsa `e`, borra `lockdown=integrity` de la línea que empieza por `linux` y pulsa Ctrl+X para arrancar una vez sin él. También puedes elegir la entrada de debajo, que es la versión de antes de activar el soporte de antitrampas. Después sigue el paso 2 o el 3.

## Probar en una máquina virtual

Prueba cada compilación nueva primero en una máquina virtual. virt-manager va bien porque deja elegir firmware UEFI, que es como arranca un equipo real.

1. Instala virt-manager y añade tu usuario al grupo `libvirt` (cierra sesión y vuelve a entrar).
2. Crea una máquina virtual nueva con `medleyos.iso`. Si no detecta el sistema, elige la versión más reciente de Fedora.
3. Dale al menos 8 GB de RAM, 4 CPU y un disco de 64 GB.
4. Antes de arrancarla, elige firmware UEFI (por ejemplo `OVMF_CODE_4M.fd`) y el modelo de vídeo Virtio.

Las máquinas virtuales no suelen tener aceleración 3D, así que los juegos de Steam y Waydroid irán lentos o no arrancarán. Lo que importa es que el sistema arranque, el tema se vea bien y las apps estén instaladas. La lista completa de comprobaciones está en [docs/testing.md](docs/testing.md).

## Instalar junto a otros sistemas operativos

MedleyOS puede compartir equipo con Windows u otro Linux. Lo más seguro es instalarlo en un disco propio y no tocar la partición del sistema EFI de los demás sistemas:

1. Haz copia de lo que te importe. Apunta el tamaño y el modelo del disco donde vas a instalar (`lsblk -o NAME,SIZE,MODEL,FSTYPE,LABEL` desde Linux, Administración de discos en Windows) para reconocerlo en el instalador.
2. Si quieres, guarda desde tu Linux actual una lista de sumas de comprobación de la partición EFI que ya existe, para verificarla después:

    ```bash
    sudo find /boot/efi -type f -exec sha256sum {} + | sort -k2 > ~/efi-before.txt
    ```

3. En Anaconda, en "Installation Destination", selecciona solo el disco de destino y quita la selección de todos los demás. Con el particionado automático, Anaconda crea una partición EFI nueva en ese disco.
4. Si el instalador muestra "Full disk summary and boot loader", comprueba que el dispositivo de arranque es el disco de destino.
5. Antes de empezar la instalación, revisa el resumen: todas las particiones nuevas tienen que estar en el disco de destino.

Para más seguridad, desconecta los otros discos durante la instalación.

El instalador también añade una entrada de arranque al firmware (NVRAM de UEFI). Eso no escribe en ninguna partición EFI, pero puede cambiar el orden de arranque; si hace falta, vuelve a ponerlo como estaba en el firmware. Elige qué sistema arrancar desde el menú de arranque del firmware (suele ser F8, F11 o F12 al encender). Para comprobar que la otra partición EFI no ha cambiado:

```bash
sudo find /boot/efi -type f -exec sha256sum {} + | sort -k2 > ~/efi-after.txt
diff ~/efi-before.txt ~/efi-after.txt && echo "EFI partition unchanged"
```

## Abrir archivos de Windows, Android y Linux

Un doble clic en uno de estos archivos, o abrirlo desde las descargas del navegador, lo abre sin menús ni preguntas:

| Archivo | Qué pasa |
| --- | --- |
| `.exe`, `.msi` | Se ejecuta con Wine, en una botella de Bottles llamada "MedleyOS" que comparten todos estos programas |
| `.apk` | Se instala en Waydroid y se abre en su ventana |
| `.deb` | Se instala en un contenedor de Ubuntu 26.04 y se abre |
| `.rpm` | Se instala en un contenedor de Fedora, con la misma versión que MedleyOS, y se abre |
| `.AppImage` | Se ejecuta directamente |
| `.flatpak`, `.flatpakref` | Se instala para tu usuario y se abre |

El primer archivo de cada tipo tarda varios minutos, porque hay que descargar y preparar la botella, Android o el contenedor. Las notificaciones de Plasma muestran el progreso. Después se usa siempre lo mismo.

Si un `.exe` es un instalador, usa su ventana como en Windows. Cuando termina, el programa está en el menú de aplicaciones, y esa entrada abre el programa y no otra vez el instalador. Un programa portable se ejecuta y no deja nada en el menú.

El menú de aplicaciones tiene una sección para lo que instalas de cada sistema: Linux, Windows y Android. Las aplicaciones de Linux están también en la sección de su tema, como Internet u Oficina.

Si un archivo no puede funcionar en este ordenador, una notificación dice por qué. Cuando un programa de Windows falla con Wine y WinBoat está preparado, la notificación ofrece abrirlo ahí. Solo hay una pregunta: cuando el nombre de un programa se hace pasar por un documento, como `factura.pdf.exe`.

Para desinstalar, haz clic derecho en la aplicación en el menú de aplicaciones > Desinstalar, o abre Preferencias del sistema > Aplicaciones instaladas. Esa página también borra la botella o los contenedores cuando ninguna aplicación los usa. Las aplicaciones Flatpak solo tienen el botón en esa página y en Discover.

Con el clic derecho en el archivo:

- Abrir con > Otra aplicación, para elegir la aplicación de cualquier tipo de archivo. "Abrir" la usa esta vez, y "Seleccionar como predeterminada y abrir" también a partir de entonces, incluidas las descargas del navegador.
- Abrir con > WinBoat, para los programas de Windows que Wine no abre, o Abrir con > Bottles, para elegir otra botella.
- Instalar en el sistema, solo para archivos `.rpm`. El paquete pasa a formar parte del sistema en vez de un contenedor. Hay que reiniciar, las actualizaciones tardan más y pueden bloquearse si choca con una versión nueva de MedleyOS, y si trae un módulo del kernel Easy Anti-Cheat deja de funcionar. Con un paquete añadido así, actualiza desde Preferencias del sistema o con `medleyos-update`: `bootc upgrade` no funciona.

Qué tener en cuenta:

- Abrir un archivo de internet lo ejecuta, igual que en Windows. Los programas pueden leer y cambiar tus archivos: los de Windows, la carpeta del archivo y tus Documentos, Descargas, Escritorio, Imágenes, Música y Vídeos; los de archivos `.deb`, `.rpm` y AppImage, toda tu carpeta personal. Abre solo archivos de confianza y lee [Virus y malware](#virus-y-malware).
- Los programas de archivos `.deb` y `.rpm` no se actualizan solos. Para actualizar uno, abre su archivo más nuevo.
- Si un instalador tiene varios archivos, guárdalos en una carpeta propia. Un `.exe` o `.msi` que está directamente en tu carpeta personal no ve los archivos que tiene al lado.
- Algunos programas de Windows necesitan drivers o servicios de Windows y no funcionan en Wine.

Todo se puede hacer también en una terminal, con `medleyos-open ARCHIVO`; `medleyos-open --help` explica el resto. Lo que muestran los programas queda en `~/.local/state/medleyos/open.log`.

### Programas de Windows que dibujan en el escritorio

Algunos programas de Windows dibujan en el propio escritorio: fondos animados, widgets como los de Rainmeter y barras pegadas a un borde de la pantalla. MedleyOS los reconoce al abrirlos y les da lo que esperan de Windows. No hay que configurar nada.

- Un fondo tapa el tuyo mientras su programa está abierto, y también los iconos y widgets de Plasma. Al cerrarlo vuelve a verse el que tenías. Si abres dos, se ve el último. Para Wallpaper Engine, ver [su sección](#wallpaper-engine).
- Las barras se colocan junto a la barra superior y el dock, sin taparlos, y las ventanas maximizadas les dejan el sitio libre.
- Los widgets quedan por encima del fondo y por debajo de las ventanas. Si usas escritorios virtuales, los widgets y las barras están en el que los abriste.

Abre estos programas con doble clic o desde el menú de aplicaciones, no desde la ventana de Bottles. Para desactivarlo, usa Preferencias del sistema > Programas de Windows, o `medleyos-bridge disable`. Para verlo funcionar sin instalar nada, ejecuta `medleyos-bridge test wallpaper`, `medleyos-bridge test widget` o `medleyos-bridge test bar`: cada una abre un programa pequeño durante un minuto.

Lo que se sabe de dos programas conocidos, con el Wine que instala Bottles hoy:

- Rainmeter: utiliza la versión 4.5, de su [página de versiones](https://github.com/rainmeter/rainmeter/releases). Las skins con texto, barras y formas funcionan. Las imágenes no aparecen, y una skin que tiene una imagen de fondo no se ve: es el caso del reloj, los discos y el sistema del primer inicio. La versión 5 se cierra sola. En los dos casos son partes que le faltan a Wine.
- Lively Wallpaper: sus fondos de vídeo funcionan, pero su ventana se cierra sola por la misma razón, así que de momento no hay una forma cómoda de elegir uno.

Otros programas cambian la barra de tareas de Windows por dentro, o controlan las ventanas y el teclado de todo el sistema. Esos no pueden funcionar aquí, pero Plasma tiene casi todo lo que hacen:

| Programa de Windows | Qué usar en MedleyOS |
| --- | --- |
| StartAllBack, ExplorerPatcher | Clic derecho en un panel > Mostrar la configuración del panel: su borde, tamaño, alineación y elementos. Clic derecho en el botón del menú > Mostrar alternativas, para otros menús de aplicaciones. El aspecto con una sola barra abajo está en Preferencias del sistema > Apariencia y barra |
| TranslucentTB | La opacidad del panel, en esa misma configuración |
| Windhawk | Widgets, efectos del escritorio y scripts de ventanas con "Obtener novedades", en Preferencias del sistema y en la lista de widgets |
| FancyZones (PowerToys) | Los mosaicos de Plasma: Meta+T para editarlos, y mantener Mayús mientras mueves una ventana para colocarla en uno |
| AutoHotkey | Preferencias del sistema > Atajos de teclado, para abrir programas o ejecutar órdenes con una tecla. Para textos que se completan al escribir, [Espanso](https://espanso.org). Un script de AutoHotkey abierto con Wine solo funciona en las ventanas de los programas de Windows |

## Virus y malware

Los virus hechos para Windows y Android pueden hacer daño en MedleyOS. Son programas, y MedleyOS ejecuta programas de los dos sistemas. No comprueba los archivos que abres. Tiene un [antivirus opcional](#protección-que-puedes-activar), que solo reconoce una parte de los virus. A qué llega un programa malicioso depende de con qué se ejecuta:

| Programa | A qué puede llegar |
| --- | --- |
| `.exe` o `.msi` abierto con doble clic (Bottles) | Puede leer, cambiar, cifrar o borrar la carpeta del archivo y tus Documentos, Descargas, Escritorio, Imágenes, Música y Vídeos. También llega a los demás programas de Windows de la botella "MedleyOS" y a lo que guardan, como contraseñas |
| Juego de Windows en Steam (Proton) | La carpeta de Steam, con sus juegos y su sesión, y los discos y memorias USB montados en `/mnt`, `/media` o `/run/media`. Puede leer Imágenes y Música, pero no cambiarlas |
| Programa de Windows en WinBoat | Ese Windows y todo lo que contiene. La carpeta de un archivo abierto con "Abrir con > WinBoat", mientras su programa está abierto. Si al preparar WinBoat activaste compartir la carpeta personal, también toda tu carpeta personal |
| App de Android (Waydroid) | Lo que guardes en Android y los permisos que des a la app. Waydroid no comparte tu carpeta personal con Android |
| `.deb`, `.rpm` o AppImage | Toda tu carpeta personal. Son programas de Linux, y en Linux también hay malware |

Todos pueden usar internet y tu red local, así que pueden enviar fuera lo que lean.

Un virus de Windows o Android normalmente no daña MedleyOS en sí: el sistema es de solo lectura y estos programas no se ejecutan como administrador. Hay excepciones. Un programa puede aprovechar un fallo de seguridad para salir de donde se ejecuta, porque Wine no está hecho para contener malware y Android comparte el kernel del sistema. Con Docker activado para WinBoat, un programa `.deb`, `.rpm` o AppImage puede convertirse en administrador sin tu contraseña. Un programa de Windows en WinBoat que pueda escribir en toda tu carpeta personal también puede dejar en ella algo que se ejecute después como programa de Linux.

Para reducir el riesgo:

- Descarga los programas de la página de su autor, y las apps de Android de una tienda de confianza. Evita los cracks y los juegos o apps modificados.
- Guarda una copia de tus archivos en un disco que no esté siempre conectado. Volver a una versión anterior de MedleyOS no recupera tus archivos.
- Si abres programas que no conoces bien, activa las opciones del apartado siguiente, y analiza cada archivo antes de abrirlo.
- Deja sin activar en WinBoat la opción de compartir la carpeta personal si no la necesitas. "Abrir con > WinBoat" funciona sin ella.
- Actualiza MedleyOS y tus apps, porque las actualizaciones corrigen fallos de seguridad.

Si crees que has abierto un virus, desconecta el ordenador de internet y cierra el programa. No basta con desinstalarlo. Si es un programa de Windows, desinstala todos los programas de la botella y borra la botella en Preferencias del sistema > Aplicaciones instaladas. Si es una app de Android, desinstálala. Si el programa podía llegar a toda tu carpeta personal, copia tus documentos y reinstala el sistema. En todos los casos, cambia desde otro dispositivo las contraseñas que haya podido leer y recupera los archivos dañados de tu copia.

### Protección que puedes activar

En Preferencias del sistema > Protección contra virus, y en un paso del asistente de primer arranque, puedes activar un antivirus, el aislamiento de los programas de Windows y copias automáticas. Todo viene desactivado, y mientras lo está no hay nada en marcha.

El antivirus usa [ClamAV](https://www.clamav.net), que es libre y de código abierto. Reconoce menos virus que los antivirus de pago, así que "No se han encontrado virus conocidos" no significa que un archivo sea seguro.

- Clic derecho en un archivo o carpeta en Dolphin > Analizar en busca de virus.
- Una vez al día, a las 13:00 o a la hora que elijas, analiza los archivos de tu carpeta personal que han cambiado y, una vez a la semana, todos. Puedes desactivarlo o pulsar "Analizar ahora". Deja fuera Steam, Android, los contenedores, las cachés, la música, los vídeos, las imágenes y los archivos de datos de algunos juegos. Solo te avisa si encuentra algo.
- Actualiza su lista de virus cada 2 días, o con la frecuencia que elijas.
- Nunca borra ni mueve un archivo por su cuenta. En Preferencias del sistema eliges qué hacer con cada uno: moverlo a la cuarentena, donde no se puede abrir, ignorarlo o borrarlo.

Tú eliges cómo funciona ClamAV. Las dos formas encuentran los mismos virus y tardan más o menos lo mismo en analizar todos tus archivos:

| | Ahorrar memoria (`clamscan`), de serie | Analizar al instante (`clamd`) |
|---|---|---|
| Memoria | Cerca de 1 GB durante un análisis, nada el resto del tiempo | Cerca de 1 GB todo el tiempo, desde dos minutos después de encender el ordenador |
| Analizar un archivo pequeño | Unos 6 segundos, más con un disco duro | Menos de un segundo |
| Conviene | En ordenadores con poca memoria, o si analizas pocos archivos a mano | En ordenadores con memoria de sobra, si analizas archivos a mano a menudo |

ClamAV no comprueba los archivos al abrirlos ni mira dentro de los que pasan de 400 MB. Activar el antivirus descarga unos 110 MB. Si el ordenador estaba apagado a la hora elegida, el análisis se hace después de iniciar sesión, cuando el ordenador lleva diez minutos encendido.

El aislamiento limita los programas que abres con doble clic. Solo pueden cambiar su propio espacio y la carpeta "Windows" de tu carpeta personal, que ven como la unidad W:. Pon ahí los documentos que quieras abrir con ellos y los programas portables que guardan archivos a su lado. Pueden seguir leyendo la carpeta del archivo que abras y usando internet. Los juegos de Steam y WinBoat no cambian.

Algunos programas, como 7-Zip, sirven de poco sin tus documentos. En la página Protección contra virus, "Abrir lista" muestra todos los programas de Windows, también los instalados desde Bottles, con un interruptor para aislar cada uno. Los que se instalaron juntos, como los de PuTTY, cambian a la vez. Los que no están aislados encuentran tus carpetas personales en la unidad H:, sin tener que buscarlas dentro de Z:. MedleyOS hace para él una copia de las carpetas de Windows, que los programas aislados no pueden cambiar; con Btrfs ocupa poco al principio. Si ya había un virus, también se copia. Un programa que vuelvas a instalar, o que abras sin instalar, está aislado. Las botellas que hayas creado tú no se copian: todos los programas de la botella cambian a la vez y solo funcionan de forma normal si los abres desde el menú de aplicaciones. Desde la ventana de Bottles nunca tienen acceso a tus documentos, salvo que se lo hayas dado a Bottles.

Las copias automáticas te permiten recuperar los archivos que un virus haya dañado. MedleyOS copia las carpetas personales de todos los usuarios una vez al día y guarda cada copia una semana. En la página puedes cambiar cada cuánto se hacen, cuánto duran y qué parte del disco tiene que estar libre para hacer una nueva (5 %), y borrar copias a mano. Todo eso pide la contraseña de administrador, para que un virus no pueda hacerlo. Para recuperar un archivo, abre una copia en Preferencias del sistema y arrastra el archivo a tu carpeta. Las copias son instantáneas de Btrfs: al principio no ocupan espacio, pero lo que cambies o borres sigue ocupándolo hasta que sus copias caduquen. Quedan fuera los juegos, los contenedores, Android, Bottles y Steam, y también la carpeta `Games`. Necesitan el sistema de archivos Btrfs, que el instalador usa por defecto. Están en el mismo disco, así que no sustituyen a una copia de seguridad en otro, y no impiden que un virus lea tus archivos.

En una terminal, usa `medleyos-antivirus` y `medleyos-protection`. Cada una se explica con `--help`.

## MedleyOS en Preferencias del sistema

Lo que añade MedleyOS está al principio de Preferencias del sistema, en cuatro grupos. Empieza por Resumen: tiene un interruptor para cada función opcional.

| Página | Qué hace |
| --- | --- |
| **MedleyOS** | |
| Resumen | Muestra la versión, cambia entre colores oscuros y claros, y activa y desactiva las funciones de las demás páginas |
| Apariencia y barra | Colores, el escritorio Mosaico, sus botones de ventana en todas las aplicaciones, su barra superior y su dock (fondo, visibilidad, tamaño) y su menú de aplicaciones |
| Iconos de aplicaciones | Da a tus aplicaciones iconos con el estilo de MedleyOS (ver [Iconos de las aplicaciones](#iconos-de-las-aplicaciones)) |
| Wallpaper Engine | Activa o desactiva los fondos elegidos en Wallpaper Engine |
| Actualizaciones de MedleyOS | Busca actualizaciones del sistema, las instala y vuelve a versiones anteriores |
| **Aplicaciones** | |
| Aplicaciones instaladas | Muestra lo que has instalado abriendo un archivo, y lo desinstala |
| Programas de Windows | Abre Bottles, activa o desactiva los [programas que dibujan en el escritorio](#programas-de-windows-que-dibujan-en-el-escritorio), activa o desactiva Docker y descarga o quita WinBoat |
| Aplicaciones de Android | Descarga Android, con o sin las aplicaciones de Google, y activa el traductor de aplicaciones ARM |
| **Juegos** | |
| Juegos | Muestra tus juegos de Steam que no funcionan en Linux y reinicia en Windows |
| Antitrampas | Activa los ajustes del kernel de Easy Anti-Cheat |
| **Seguridad** | |
| Protección contra virus | Activa un antivirus, el aislamiento de los programas de Windows y copias automáticas de tus archivos (ver [Protección que puedes activar](#protección-que-puedes-activar)) |
| Acceso remoto | Permite usar este ordenador desde otro (ver [Usar el ordenador desde otro](#usar-el-ordenador-desde-otro)) |

### Iconos de las aplicaciones

Iconos de aplicaciones, en Preferencias del sistema o en el menú, muestra las aplicaciones de tu menú: de Linux, de Windows y de Android. Elige una y dale un icono nuevo de una de estas tres formas:

- Generar: dibuja en tu ordenador tres iconos (o 6, 9 o 12, si lo prefieres) a partir del logo que ya tiene la aplicación. El logo no se redibuja ni cambia de color; cambian el fondo, la luz y la sombra.
- Diseñar el mío: dibuja el icono con el color de fondo que elijas, y lo ves mientras cambias el tamaño del logo, su sombra y el relieve del fondo.
- Buscar en internet: busca el logo en Iconify, Flathub y Papirus y muestra lo que encuentra, con su origen y su licencia, sobre el mismo fondo. Puedes cambiar las palabras. Solo se conecta al pulsar el botón y solo envía esas palabras.

«Generar para todas» da un icono de una vez a las aplicaciones que no tienen ninguno elegido, y después puedes cambiarlos uno a uno. «Usar su icono de siempre» vuelve al original, y el interruptor lo hace con todas sin perder lo que elegiste. Las aplicaciones no se modifican. Los logos son de sus propietarios. Discover muestra siempre los iconos originales.

En una terminal, `medleyos-icons` hace lo mismo.

## Asistente de primer arranque

La primera vez que cada usuario inicia sesión se abre el Asistente de MedleyOS. Todos los pasos son opcionales, no se instala ni se cambia nada que no elijas, y puedes volver a abrirlo desde el menú de aplicaciones. Funciona sin conexión, salvo las descargas, que se pueden dejar para más tarde.

| Paso | Qué hace | Desde una terminal |
| --- | --- | --- |
| Aspecto | Colores oscuros o claros y, si no usas el escritorio Mosaico, panel abajo o arriba | `medleyos-appearance theme light`, `medleyos-appearance panel top`, `medleyos-appearance desktop mosaic` |
| Aplicaciones de Android | Descarga Android para Waydroid (más de 1 GB), con o sin las apps de Google | `sudo medleyos-android setup [--google]` |
| Programas de Windows que Wine no abre | Activa Docker y descarga WinBoat | `sudo medleyos-winboat enable-docker`, `medleyos-winboat install` |
| Protección contra virus | Activa un antivirus, el aislamiento de los programas de Windows y copias automáticas de tus archivos | `medleyos-antivirus enable`, `medleyos-protection isolate on`, `sudo medleyos-protection copies on` |
| Juegos con Easy Anti-Cheat | Activa los ajustes que necesitan esos juegos y, tras reiniciar, explica qué más falta | `sudo medleyos-anticheat enable`, `sudo medleyos-check-anticheat` |
| Juegos que no funcionan en Linux | Avisa sobre los juegos de Steam que tienes instalados y permite reiniciar en Windows | `medleyos-games`, `sudo medleyos-windows next` |

### Android

Waydroid no puede usar tarjetas gráficas Nvidia, ni la mayoría de las virtuales de las máquinas virtuales. Si el ordenador no tiene otra, el asistente lo configura para dibujar con el procesador: las apps sencillas funcionan, pero los juegos y el vídeo van lentos. Si también hay gráficos AMD o Intel, usa esos.

Cada app de Android aparece en el menú de aplicaciones y se abre en su propia ventana. Una app maximizada oculta las demás apps de Android, y sigue maximizada la próxima vez. Para ver varias a la vez, pulsa F11 o vuelve a pulsar su botón de maximizar, y arrastra sus bordes para agrandarla. Para instalar un archivo `.apk`, haz doble clic en él. En una máquina virtual, o sin aceleración gráfica, puede que los juegos 3D no arranquen.

Android rechaza las apps hechas solo para procesadores ARM y dice que no son compatibles con el teléfono, porque un PC tiene otro tipo de procesador. Para instalarlas, abre Preferencias del sistema > Aplicaciones de Android y activa "Aplicaciones para procesadores ARM de 64 bits". Descarga [Teto](https://github.com/denialwm/teto), un traductor de código abierto. Es experimental: sirve para las apps ARM de 64 bits, no para las que son solo de 32, algunas no funcionan y van más lentas que las demás. Si Android deja de arrancar, desactívalo. Las apps y los datos se conservan. En una terminal, `sudo medleyos-android arm on` y `arm off` hacen lo mismo.

Para tener Play Store, o para quitarla, usa el interruptor "Aplicaciones de Google" de Preferencias del sistema > Aplicaciones de Android. Android se descarga de nuevo (más de 1 GB) y se cierran las aplicaciones de Android que estén abiertas. Tus aplicaciones y sus datos se conservan, pero, si las desactivas, las que necesitan las aplicaciones de Google dejan de funcionar y se quitan Play Store y su sesión.

Con las apps de Google, Play Store te pide la primera vez que registres el dispositivo con tu cuenta de Google. La [documentación de Waydroid](https://docs.waydro.id/faq/google-play-certification), en inglés, explica cómo.

### WinBoat

[WinBoat](https://github.com/TibixDev/winboat) ejecuta un Windows real en una máquina virtual y muestra sus programas como ventanas del escritorio. Está en beta. Prueba antes con Bottles, que es más ligero. WinBoat necesita la virtualización del procesador activada en el firmware (ver [Ajustes del firmware](#ajustes-del-firmware)), 4 GB de memoria (mejor 8 GB o más) y 32 GB de disco.

MedleyOS no incluye nada de Windows. WinBoat descarga Windows de Microsoft, y necesitas tu propia licencia.

WinBoat usa Docker, que en MedleyOS viene apagado. Al activarlo, tu usuario entra en el grupo `docker`, y cualquier programa que ejecutes podría aprovecharlo para convertirse en administrador sin tu contraseña. Si dejas de usar WinBoat, apágalo en Preferencias del sistema > Programas de Windows, o con `sudo medleyos-winboat disable-docker`.

## Wallpaper Engine

MedleyOS incluye un complemento de Plasma que reproduce fondos de [Wallpaper Engine](https://store.steampowered.com/app/431960/Wallpaper_Engine/). Wallpaper Engine es un programa de pago que compras en Steam. El fondo se elige en su propia ventana, y el escritorio lo muestra:

1. Instala Wallpaper Engine en Steam. Si Steam no te deja instalarlo, activa Proton para él: Propiedades > Compatibilidad.
2. Suscríbete a los fondos que te gusten en su Workshop, en la página de Wallpaper Engine en Steam, y espera a que Steam los descargue.
3. Abre Wallpaper Engine desde Steam y elige un fondo. El escritorio cambia a ese fondo. Uno de escena tarda más la primera vez, porque hay que compilar sus shaders.

No hay que configurar nada. Sin Wallpaper Engine, el escritorio usa los fondos normales de Plasma y nada de esto se ejecuta. Para volver a uno de ellos, haz clic derecho en el escritorio > Escritorio y fondo de pantalla y elige la imagen. El tipo de fondo es siempre "Imagen". El escritorio muestra el último fondo que hayas elegido, en Plasma o en Wallpaper Engine. Entre las imágenes de Plasma hay una llamada "Wallpaper Engine", que vuelve al último fondo elegido en ese programa.

Con Proton, Wallpaper Engine no guarda el fondo que eliges, así que MedleyOS modifica tu copia: añade una línea a `ui/dist/index.html` y un pequeño script que guarda la elección. Cuando Steam actualiza Wallpaper Engine, MedleyOS los vuelve a añadir; si el programa estaba abierto, ciérralo y ábrelo otra vez. Si no lo quieres, desactívalo en Preferencias del sistema > Wallpaper Engine, o ejecuta `medleyos-wallpaper-engine disable`: quita el cambio y el escritorio vuelve a una imagen normal. `medleyos-wallpaper-engine enable` lo vuelve a activar, y `medleyos-wallpaper-engine status` muestra cómo está.

El complemento tiene además su propio tipo de fondo en Plasma, "Wallpaper Engine for Kde". No lo necesitas, pero tiene opciones como el sonido o los fotogramas por segundo, y el siguiente fondo que elijas en Wallpaper Engine las usa. Si la lista está vacía, usa el botón de carpeta para elegir la biblioteca de Steam, que es la carpeta que contiene `steamapps`. Con el Steam que instala MedleyOS es `~/.var/app/com.valvesoftware.Steam/.local/share/Steam`.

Funcionan los fondos de vídeo, web y escena 2D, con algunas excepciones. Los de escena necesitan que Wallpaper Engine esté instalado, porque usan sus archivos, y un controlador gráfico con Vulkan que pueda compartir memoria con OpenGL: en una máquina virtual pueden quedarse en negro. La pantalla de bloqueo no los reproduce.

Algunos fondos de escena pueden cerrar el escritorio de Plasma. Si el panel y el fondo desaparecen y no vuelven, pulsa Ctrl+Alt+F3, inicia sesión y quita el fondo elegido:

```bash
systemctl --user stop plasma-plasmashell.service
sed -i '/^\(MedleyosLive\|WallpaperSource\|FollowSteamUser\)=/d' ~/.config/plasma-org.kde.plasma.desktop-appletsrc
systemctl --user start plasma-plasmashell.service
```

Vuelve al escritorio con Ctrl+Alt+F1 o Ctrl+Alt+F2.

## Actualizar y volver atrás

MedleyOS no instala actualizaciones del sistema por su cuenta. Abre Preferencias del sistema > Actualizaciones de MedleyOS y pulsa "Buscar actualizaciones". Si hay una, elige "Actualizar" para instalarla o "Más tarde" para dejarla para otro momento. La versión nueva se usa a partir del siguiente reinicio. Cuando hay una actualización te avisa una notificación, como mucho una vez cada tres días. El aviso solo mira: no descarga ni instala nada. No dejes las actualizaciones para mucho después, porque incluyen correcciones de seguridad. Las aplicaciones Flatpak, como Firefox y Steam, sí se actualizan solas.

Lo mismo desde una terminal:

```bash
medleyos-update check
sudo medleyos-update install
```

El resto de este apartado usa `bootc`, la herramienta que gestiona la imagen del sistema.

Cada actualización tiene un número, como v2.20. Sale en Actualizaciones de MedleyOS, en el menú de arranque y en el título de las releases. El primer número es la fase de la [hoja de ruta](docs/roadmap.md) y el segundo sube con cada actualización.

Ver la versión en uso y la que está preparada:

```bash
sudo bootc status
```

Actualizar a la última imagen publicada (se aplica al reiniciar):

```bash
sudo bootc upgrade
systemctl reboot
```

La versión anterior se conserva. Si una actualización da problemas, abre Actualizaciones de MedleyOS, pulsa "Usar esta versión" junto a la anterior en "Versiones instaladas" y reinicia. Si el escritorio no arranca, elígela en el menú de GRUB al arrancar, donde lleva la etiqueta "(Versión anterior)". Desde una terminal:

```bash
medleyos-update versions
sudo medleyos-update rollback
systemctl reboot
```

Tus archivos y aplicaciones se conservan. Los ajustes del sistema que están en `/etc`, como las redes wifi, las impresoras y las cuentas de usuario, vuelven a estar como la última vez que usaste esa versión.

En el disco solo queda la versión anterior, porque cada una ocupa varios gigabytes. La lista muestra también las más antiguas que ha tenido este ordenador, y "Usar esta versión" las vuelve a descargar de GitHub y comprueba su firma. En ese caso los ajustes de `/etc` se quedan como están ahora. En una terminal, usa el nombre que muestra `medleyos-update versions`:

```bash
sudo medleyos-update rollback sha256:...
```

A una versión antigua le faltan las correcciones de seguridad posteriores. "Buscar actualizaciones" te devuelve a la más nueva.

Mientras usas una versión antigua y la más nueva está en el disco, un icono a la izquierda de la hora te pregunta cuál de las dos debe arrancar el ordenador.

Para quedarte en una compilación concreta, cambia a su etiqueta. Las etiquetas disponibles están en la página del paquete en GitHub (Packages > medleyos):

```bash
sudo bootc switch ghcr.io/quinecrack-ui/medleyos:ETIQUETA
```

La misma orden con la otra imagen sirve para pasar de la edición general a la Nvidia y al revés.

Para pasar a MedleyOS un sistema Fedora Atomic que ya tengas, cambia primero sin exigir la firma, reinicia y vuelve a cambiar exigiéndola:

```bash
sudo bootc switch ghcr.io/quinecrack-ui/medleyos:latest
systemctl reboot
sudo bootc switch --enforce-container-sigpolicy ghcr.io/quinecrack-ui/medleyos:latest
systemctl reboot
```

## Usar el ordenador desde otro

Puedes usar este ordenador desde cualquier sitio, por ejemplo desde un portátil durante un viaje. En una instalación nueva está apagado. Prepáralo delante del ordenador, y pruébalo, antes de necesitarlo:

1. Activa el interruptor de Preferencias del sistema > Acceso remoto, o ejecuta `sudo medleyos-remote on`. La primera vez te da un enlace: ábrelo e inicia sesión en [Tailscale](https://tailscale.com), o crea una cuenta, que es gratuita para uso personal. Al final muestra la dirección del ordenador.
2. En el otro ordenador, instala Tailscale e inicia sesión con la misma cuenta.
3. Conéctate a esa dirección con un cliente de escritorio remoto (RDP), con el nombre y la contraseña de tu cuenta de MedleyOS. La pantalla aparece bloqueada y se desbloquea con la misma contraseña.

Tailscale es una red privada entre tus propios dispositivos. El escritorio remoto y SSH no responden en ninguna otra red, ni siquiera en la de casa, y no hay que abrir nada en el router. Quien entre en tu cuenta de Tailscale puede probar contraseñas, así que activa la verificación en dos pasos en la cuenta que uses y pon una buena contraseña.

Mientras está activado, el ordenador inicia sesión solo al arrancar, porque el escritorio remoto únicamente funciona dentro de una sesión, y después bloquea la pantalla. No se suspende. No lo apagues ni lo reinicies en Windows desde lejos: solo alguien que esté delante podría recuperarlo. Reiniciar no es problema; espera unos minutos y vuelve a conectarte.

Si la imagen se congela, algo que puede pasarle a KRdp con algunos clientes, ejecuta `medleyos-remote repair` por SSH (`ssh USUARIO@DIRECCIÓN`) y vuelve a conectarte.

**Las versiones nuevas se prueban antes.** Después de una actualización, MedleyOS pregunta si todo funciona. Si nadie responde en 20 minutos, el ordenador se reinicia con la versión que tenía. También vuelve atrás si se apaga y se enciende antes de la respuesta. Se puede responder por SSH con `medleyos-remote keep`. Lo que no puede resolver solo es un ordenador que se cuelga al arrancar: hace falta alguien, o un enchufe inteligente, que corte la corriente y la devuelva, y el ajuste del firmware que enciende el equipo cuando vuelve la luz ("Restore on AC Power Loss" o parecido). Necesita una partición `/boot` en la que GRUB pueda escribir, como la ext4 que crea el instalador.

`medleyos-remote status` muestra la dirección, y `sudo medleyos-remote off`, o el mismo interruptor, lo deshace todo.

## Juegos con antitrampas

Desde el 2 de diciembre de 2026, Easy Anti-Cheat tiene versión para Linux (EAC Linux v2), y Fortnite funciona en Linux en beta con el Epic Games Launcher y Proton. EAC Linux v2 no usa un módulo del kernel; a cambio, exige un arranque verificable. Según el [anuncio de Epic](https://onlineservices.epicgames.com/news/introducing-easy-anti-cheat-linux-v2):

| Requisito | Quién lo cumple |
| --- | --- |
| Kernel y módulos del kernel firmados con una clave que Epic reconoce, incluido el driver de Nvidia | MedleyOS: kernel de Fedora y driver de Nvidia de Universal Blue, los dos en la lista de Epic |
| Todas las MOK inscritas tienen que ser claves conocidas | Tú: no inscribas claves propias |
| Secure Boot activado, arrancando solo con claves conocidas | Tú, en el firmware |
| TPM 2.0 activado | Tú, en el firmware (fTPM en AMD, PTT en Intel) |
| Arranque medido | MedleyOS: GRUB lo hace por defecto |
| IOMMU activado en el firmware y sin modo de paso en el kernel | Tú en el firmware; `medleyos-anticheat enable` pone `iommu.passthrough=0` e `intel_iommu=on` |
| Lockdown del kernel en modo integrity | `medleyos-anticheat enable`: `lockdown=integrity` |
| kexec desactivado | `medleyos-anticheat enable`: `sysctl.kernel.kexec_load_disabled=1` |
| LSM de BPF activo | Kernel de Fedora (compruébalo con la orden de abajo) |

### Activar y desactivar el soporte de antitrampas

MedleyOS arranca sin los parámetros del kernel que exige EAC Linux v2, porque tienen un coste que no debe pagar quien no juega a estos juegos: `lockdown=integrity` desactiva la hibernación y bloquea las herramientas que escriben en `/dev/mem` o en registros de la CPU, como las de undervolt y algunas de control de ventiladores. Los parámetros son los mismos que usa Bazzite.

Para activarlos o quitarlos, abre Preferencias del sistema > Antitrampas (o busca "Antitrampas" en el menú de aplicaciones) y usa el interruptor "Soporte para juegos con Easy Anti-Cheat". Está gris cuando está desactivado y turquesa cuando está activado. Pide tu contraseña y después ofrece reiniciar el ordenador ahora o más tarde: el cambio se aplica en el siguiente arranque. La página también tiene un botón que ejecuta la comprobación de requisitos de más abajo.

Desde una terminal, o desde la consola de texto si el ordenador no llega al escritorio, el mismo cambio es:

```bash
sudo medleyos-anticheat enable     # o: disable
systemctl reboot
```

`medleyos-anticheat status` muestra qué parámetros hay en este arranque y cuáles habrá en el siguiente. El cambio se mantiene al actualizar.

Si no se puede activar el soporte, el interruptor se queda gris y la página explica por qué. `enable` se detiene sin cambiar nada si Secure Boot está desactivado en la edición Nvidia, si hay módulos del kernel sin firmar cargados o si el IOMMU está apagado con un parámetro del kernel. También quita los parámetros que contradicen a los de EAC, como `iommu=pt`. `disable` deja `intel_iommu=on` si el sistema está preparado para pasar la tarjeta gráfica a una máquina virtual (VFIO).

### Comprobar tu equipo e instalar el Epic Games Launcher

Para comprobar tu equipo, abre "Check Anti-Cheat Requirements" en el menú de aplicaciones, o ejecuta:

```bash
sudo medleyos-check-anticheat
```

Para instalar el Epic Games Launcher, abre "Install Epic Games Launcher" en el menú de aplicaciones. Descarga la AppImage oficial de [launcher.epicgames.com](https://launcher.epicgames.com/) en `~/Applications` y la añade al menú. No viene en la imagen porque es software propietario.

Fortnite en Linux no admite torneos: según Epic, los torneos tienen requisitos de integridad especiales que todavía no se admiten.

### Ajustes del firmware

Entra en la configuración del firmware pulsando su tecla justo después de encender. Las más habituales son Supr o F2 en placas base de sobremesa, F2 en portátiles Dell y Lenovo IdeaPad, F10 en HP y F1 en Lenovo ThinkPad. Desde Windows también puedes ir a Configuración > Sistema > Recuperación > Inicio avanzado > Reiniciar ahora, y después Solucionar problemas > Opciones avanzadas > Configuración de firmware UEFI.

Hacen falta cuatro ajustes:

1. CSM (Compatibility Support Module, a veces "Legacy boot") desactivado. Todos los sistemas del equipo tienen que arrancar en modo UEFI. Compruébalo en Windows con `msinfo32` ("Modo de BIOS: UEFI") y en Linux con `ls /sys/firmware/efi`. Una instalación de Windows que arranca en modo heredado deja de arrancar al desactivar CSM; la herramienta `mbr2gpt` de Microsoft la convierte.
2. TPM 2.0 activado. En AMD es el TPM del firmware ("AMD fTPM", "Firmware TPM"); en Intel es "Intel PTT" ("Platform Trust Technology"). Algunas placas lo ponen en "Trusted Computing" o "Security Device Support".
3. IOMMU activado: "IOMMU" o "AMD-Vi" en AMD, "VT-d" en Intel. Activa también la virtualización de la CPU: "SVM Mode" en AMD, "Intel Virtualization Technology" (VT-x) en Intel.
4. Secure Boot activado, en modo estándar con las claves de fábrica. Si el firmware dice que no hay claves instaladas ("Setup Mode"), elige antes la opción de instalar o restaurar las claves predeterminadas.

Las claves predeterminadas incluyen las de Microsoft, que firman el cargador de arranque (shim) que usan MedleyOS, la mayoría de las distribuciones de Linux y Windows, así que los demás sistemas siguen arrancando.

Abajo están las ubicaciones habituales por fabricante. Cambian entre modelos y versiones del firmware: si un menú no está donde dice la tabla, busca el nombre del ajuste o consulta el manual de tu placa o portátil. Muchas placas base esconden estas opciones hasta que pasas a la vista avanzada (a menudo con F7). Los nombres de los menús se dejan en inglés, que es como suelen aparecer.

| Fabricante | CSM | TPM | IOMMU y virtualización | Secure Boot |
| --- | --- | --- | --- | --- |
| ASUS (sobremesa) | Boot > CSM > Launch CSM: Disabled | AMD: Advanced > AMD fTPM Configuration. Intel: Advanced > PCH-FW Configuration > PTT | AMD: Advanced > CPU Configuration > SVM Mode, y Advanced > AMD CBS > NBIO Common Options > IOMMU. Intel: Advanced > CPU Configuration > Intel Virtualization Technology, y Advanced > System Agent (SA) Configuration > VT-d | Boot > Secure Boot > OS Type: Windows UEFI mode; Key Management > Install Default Secure Boot keys |
| MSI (sobremesa) | Settings > Advanced > Windows OS Configuration > BIOS UEFI/CSM Mode: UEFI | Settings > Security > Trusted Computing > Security Device Support, y después AMD fTPM switch o PTT | OC > Advanced CPU Configuration > SVM Mode (AMD), u OC > CPU Features > Intel Virtualization Tech e Intel VT-D Tech (Intel). El IOMMU de AMD suele estar en OC o en Settings > Advanced > AMD CBS | Settings > Security > Secure Boot: Enabled; Secure Boot Mode: Standard, o restaurar las claves de fábrica |
| Gigabyte (sobremesa) | Boot > CSM Support: Disabled | Settings > Miscellaneous > AMD CPU fTPM, o Intel Platform Trust Technology (PTT) | Tweaker > Advanced CPU Settings > SVM Mode (AMD); Settings > Miscellaneous > IOMMU (AMD) o VT-d (Intel) | Boot > Secure Boot: Enabled; Restore Factory Keys si lo pide |
| ASRock (sobremesa) | Boot > CSM: Disabled | Security > AMD fTPM switch, o Intel Platform Trust Technology | Advanced > CPU Configuration > SVM Mode (AMD) o Intel Virtualization Technology; Advanced > AMD CBS > NBIO Common Options > IOMMU (AMD), o Advanced > Chipset Configuration > VT-d (Intel) | Security > Secure Boot: Enabled; Secure Boot Mode: Standard; Install default Secure Boot keys si no hay claves |
| Dell (portátiles y sobremesa) | Boot Configuration > Enable Legacy Option ROMs: desactivado (los modelos recientes son solo UEFI) | Security > TPM 2.0 Security: activado | Virtualization Support > Enable Intel Virtualization Technology y VT for Direct I/O | Boot Configuration > Secure Boot: activado |
| HP (portátiles y sobremesa) | Advanced > Secure Boot Configuration > Legacy Support: Disabled | Security > TPM Embedded Security / TPM State: activado | Advanced > System Options > Virtualization Technology (VT-x) y VT-d | Advanced > Secure Boot Configuration > Secure Boot: Enabled |
| Lenovo ThinkPad y ThinkCentre | Startup > UEFI/Legacy Boot: UEFI Only | Security > Security Chip: activado | Security > Virtualization > Intel Virtualization Technology e Intel VT-d Feature (AMD: AMD-V y AMD IOMMU) | Security > Secure Boot: On |
| Lenovo IdeaPad, Legion y Yoga | Normalmente solo UEFI | Security > Intel PTT o AMD fTPM (suele venir activado) | Configuration > Intel Virtual Technology o AMD SVM Technology | Security > Secure Boot: Enabled |

Los portátiles suelen venir con el TPM y Secure Boot ya activados, y algunos no muestran el ajuste de IOMMU porque siempre está activo.

Para comprobar el resultado desde cualquier Linux (también desde la sesión en vivo del instalador de MedleyOS):

```bash
mokutil --sb-state                              # "SecureBoot enabled"
cat /sys/class/tpm/tpm0/tpm_version_major       # "2"
ls /sys/class/iommu                             # no está vacío si el IOMMU está activo
```

En MedleyOS, `sudo medleyos-check-anticheat` lo comprueba todo de una vez.

La lista de MOK es del firmware y la comparten todos los sistemas operativos del equipo. Si otro Linux inscribe una MOK propia (por ejemplo, para un driver de Nvidia compilado con DKMS), esa clave no está en la lista de Epic y EAC fallará también en MedleyOS. `medleyos-check-anticheat` muestra las MOK que Epic no reconoce.

### Juegos cuyo antitrampas no funciona en Linux

Los antitrampas que dependen de un driver del kernel de Windows no pueden funcionar en Linux, y MedleyOS no intentará esquivarlos; solo el estudio de cada juego puede activar el soporte para Linux. Entre ellos están Riot Vanguard (Valorant), Ricochet (Call of Duty), FACEIT y EA Javelin.

El paso "Juegos que no funcionan en Linux" del [asistente](#asistente-de-primer-arranque), o `medleyos-games` en una terminal, compara los juegos de Steam que tienes instalados con la lista de [Are We Anti-Cheat Yet](https://areweanticheatyet.com/) y te dice cuáles no van a funcionar. La lista está en el sistema, así que funciona sin conexión. Se actualiza con MedleyOS.

Si además tienes Windows instalado, el mismo paso permite reiniciar en él. Le pide al firmware que arranque Windows una vez (`efibootmgr --bootnext`); el reinicio siguiente vuelve al sistema habitual. Cambia una variable del firmware y no escribe en ningún disco ni partición EFI. Desde una terminal:

```bash
sudo medleyos-windows next     # o bien: cancel
systemctl reboot
```

## Qué funciona y qué no

- Juegos de Windows: Steam con Proton. Para Fortnite y otros juegos con EAC Linux v2, ver la sección anterior.
- Programas de Windows: Bottles, y WinBoat para los que Wine no puede ejecutar (ver [WinBoat](#winboat)). Un archivo `.exe` se abre con doble clic.
- Android: Waydroid, que se prepara desde el asistente. Con el driver propietario de Nvidia, Waydroid funciona sin aceleración gráfica (renderizado por software), así que va más lento que con gráficos AMD o Intel.
- Apps de macOS: fuera de la primera versión.

## Windows, juegos y otro software de pago

MedleyOS no incluye Windows, componentes de Windows, juegos ni ningún programa de pago. Casi todo lo que lleva es software libre y de código abierto. Las excepciones son componentes propietarios gratuitos cuya licencia lo permite: la parte de espacio de usuario del driver de Nvidia en la edición Nvidia, y Steam, que se instala desde Flathub en el primer arranque.

Las licencias de lo que ejecutes en MedleyOS son responsabilidad tuya. Eso incluye una licencia de Windows si usas Windows en WinBoat o en una máquina virtual, los juegos que compres en Steam, Epic o cualquier otra tienda, y los programas de pago de Windows que ejecutes con Bottles o Wine. Asegúrate de que tu uso cumple los términos de licencia de cada producto. Lo mismo vale para el software propietario que MedleyOS solo te ayuda a descargar, como el Epic Games Launcher, que se descarga de Epic con sus propias condiciones, o las apps de Google para Waydroid.

## Licencia

El código y los recursos de este repositorio (recetas, scripts, tema, logo y fondo) tienen licencia Apache 2.0, la misma que la plantilla de BlueBuild de la que parte. `medleyos-check-anticheat` y `medleyos-anticheat` están adaptados de `ujust check-anticheat` de [Bazzite](https://github.com/ublue-os/bazzite), también con licencia Apache 2.0. La lista de juegos con antitrampas procede de [Are We Anti-Cheat Yet](https://github.com/AreWeAntiCheatYet/AreWeAntiCheatYet) (licencia MIT), y el complemento de fondos se compila a partir de [RainyPixel/wallpaper-engine-kde-plugin](https://github.com/RainyPixel/wallpaper-engine-kde-plugin) (GPL 2.0). Cada componente instalado mantiene su propia licencia. La imagen no contiene componentes de Windows ni software de pago (ver la sección anterior).

Las contribuciones son bienvenidas: ver [CONTRIBUTING.md](CONTRIBUTING.md), en inglés.
