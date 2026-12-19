# Decisiones

Cada decisión lleva su fecha, su motivo y lo que habría que tocar para cambiarla. Las más recientes van al final de cada sección.

## Nombre e identidad

### Nombre: MedleyOS (19-12-2026)

Lo eligió Joaquín. El repositorio y las imágenes usan `medleyos` en minúsculas; el lema del README es "NotSoAmbitiOS". Un "medley" es una mezcla de piezas distintas, y el logo y el fondo (teselas de colores en un mosaico) salen de esa idea.

Dónde aparece el nombre, por si cambia: `name` en las dos recetas, las propiedades `NAME`, `PRETTY_NAME`, `VARIANT_ID` y `DEFAULT_HOSTNAME` en `recipes/common/system.yml`, el id del tema (`org.medleyos.desktop`, carpeta y `metadata.json`), el esquema `MedleyOSDark`, la carpeta del fondo y el logo (`medleyos-logo`). `grep -ri medley` los encuentra todos.

### `ID` en os-release se queda como `fedora` (19-12-2026)

Solo cambiamos el nombre visible. La documentación del módulo `os-release` de BlueBuild avisa de que cambiar `ID` rompe la instalación desde COPR, y herramientas como Distrobox o el propio instalador miran ese campo.

### Logo (19-12-2026)

Cuatro cuadrados redondeados girados 45 grados, como cuatro teselas: verde azulado, azul, ámbar y blanco. Es un SVG escrito a mano en `files/system/usr/share/icons/hicolor/scalable/apps/medleyos-logo.svg`. Se usa en el menú de aplicaciones y en Información del sistema (por `LOGO=medleyos-logo` en os-release).

## Imagen base

### `ghcr.io/ublue-os/kinoite-main`, Fedora 45 (19-12-2026)

Es la imagen de Universal Blue con KDE Plasma que la plantilla de BlueBuild da por buena. El 19-12-2026 publica las etiquetas `43`, `44`, `45` y `latest`. Fedora 45 trae Plasma 6.8, la primera versión solo Wayland, que es lo que queríamos.

Fijo `image-version: 45` en vez de `latest` para que el salto a Fedora 46 sea un cambio que hacemos a propósito, probado en la máquina virtual, y no algo que llega solo con la compilación diaria.

Descartada: Aurora (`ghcr.io/ublue-os/aurora`). Es la distribución KDE acabada de Universal Blue, con su marca, sus apps y sus ajustes. Partir de ella supondría quitar mucho de lo que trae.

Aviso: desde el 14-12-2026, `kinoite-main` se construye sobre las imágenes de vista previa de Fedora Remix y ya no trae Firefox ni fondos de Fedora (lo dice el README de [ublue-os/main](https://github.com/ublue-os/main)). Es un cambio de hace cinco días. Si rompe algo, la salida es fijar una etiqueta con fecha anterior.

### Variante Nvidia con el módulo `akmods` (19-12-2026)

Universal Blue dejó de publicar `kinoite-nvidia` el 7-11-2026. Su recomendación es partir de `kinoite-main` y añadir el driver con su instalador de [ublue-os/akmods](https://github.com/ublue-os/akmods). El módulo `akmods` de BlueBuild hace exactamente eso con `nvidia-driver: nvidia-open`. Comprobé que existe la imagen `ghcr.io/ublue-os/akmods-nvidia-open:main-45` de la que tira.

Elijo `nvidia-open` (módulos abiertos del kernel) porque es el que Nvidia recomienda desde la serie RTX 20 y el único que soporta la serie RTX 50. La RTX 4060 Ti lo admite. Las tarjetas anteriores a la serie 16 no funcionarían con esta variante.

Las dos recetas comparten todo lo demás a través de `recipes/common/`. El encargo hablaba de un único `recipes/recipe.yml`; con dos variantes hacen falta dos recetas, y separar lo común evita que se desincronicen.

Descartada: `ghcr.io/blue-build/base-images/fedora-kinoite-nvidia-open`, que ya trae el driver. Funciona, pero no es de Universal Blue y firma los módulos del kernel con otra clave distinta.

## Apps

### Flatpak para las apps de usuario, RPM solo para lo que toca el sistema (19-12-2026)

Las apps Flatpak se actualizan por su cuenta, sin recompilar la imagen, y no pueden romper el sistema base. Se instalan con el módulo `default-flatpaks` (v2) en el primer arranque, para todos los usuarios (ámbito `system`). Si alguien borra una, vuelve en el siguiente arranque; para evitarlo está la orden `bluebuild-flatpak-manager`.

| App | Formato | Por qué |
| --- | --- | --- |
| Firefox (`org.mozilla.firefox`) | Flatpak | Navegador. La base dejó de incluirlo el 14-12-2026 y lo publica la propia Mozilla en Flathub |
| Steam (`com.valvesoftware.Steam`) | Flatpak | Juegos de Windows con Proton. El Flatpak evita añadir el repositorio RPM Fusion a la imagen |
| Bottles (`com.usebottles.bottles`) | Flatpak | Programas de Windows con Wine. Flatpak es la única forma de instalación que mantienen sus desarrolladores |
| Flatseal (`com.github.tchx84.Flatseal`) | Flatpak | Ajustar permisos de cada Flatpak, por ejemplo dar a Bottles acceso a otro disco |
| ProtonPlus (`com.vysp3r.ProtonPlus`) | Flatpak | Instalar versiones de Proton y Wine que Steam y Bottles no traen, como Proton-GE, que arregla muchos juegos. Añadida por mí |
| Waydroid | RPM | Necesita el módulo binder del kernel, LXC y un servicio del sistema; no puede ir en Flatpak |
| Distrobox | RPM | Contenedores de Ubuntu y Fedora para los .deb y .rpm de la fase 3. Si la base ya lo trae, la línea no cambia nada |

Discover (la tienda de KDE) ya viene en la base y es la forma de instalar más apps de Flathub.

Pendiente de probar: los mandos con Steam en Flatpak necesitan reglas udev. Fedora las incluye en `steam-devices`, que está en RPM Fusion. Si un mando no funciona en el PC, se añade en una fase posterior.

## Tema

### Tema global propio sobre Breeze (19-12-2026)

El tema "MedleyOS" reutiliza el estilo de widgets, la decoración de ventanas, los iconos (Breeze oscuro) y el cursor (Breeze) que ya trae Plasma, y pone encima un esquema de colores, un panel y un fondo propios. Así no hay que mantener iconos ni cursores, que es mucho trabajo, y todo sigue siendo tan personalizable como en cualquier Plasma.

Colores (esquema `MedleyOSDark`):

| Uso | Color |
| --- | --- |
| Fondo de ventana | `#1c2128` |
| Fondo de vistas y listas | `#15191e` |
| Acento y selección | `#1fa89a` (verde azulado) |
| Segundo acento | `#e5a83b` (ámbar) |
| Texto | `#e6e8eb` |

Un tema oscuro con un acento verde azulado se distingue a primera vista de Breeze (azul) y no recuerda a Windows ni a FlowOS.

### Panel: uno solo, flotante, abajo (19-12-2026)

De izquierda a derecha: menú de aplicaciones con el logo, barra de tareas de solo iconos con Firefox, Dolphin, Steam, Bottles, Discover y Konsole fijados, bandeja del sistema, reloj y botón de mostrar escritorio. Es la disposición que conoce cualquiera que venga de Windows o de Plasma, y la barra de solo iconos deja sitio cuando hay muchas apps abiertas de los tres mundos. En monitores ultrapanorámicos el panel no pasa del ancho de uno 21:9.

Está en `contents/layouts/org.kde.plasma.desktop-layout.js` del tema.

### Fondo generado por código (19-12-2026)

Mosaico de hexágonos con un degradado de gris azulado a verde oscuro y algunas teselas de acento. Lo genera `tools/generate_wallpaper.py` con Pillow, con semilla fija, en 3840x2160, 2560x1440 y 1920x1080. Las imágenes se suben al repositorio porque la compilación de la imagen no ejecuta el script.

### Cómo se aplica el tema a usuarios nuevos (19-12-2026)

El script `files/scripts/apply-theme-defaults.py` escribe al compilar los valores del tema en `/etc/xdg` (y en la carpeta de valores por defecto de Fedora, si existe) con `kwriteconfig6`. No reemplazo los archivos enteros para no borrar lo que ya pone la imagen base. Plasma lee la disposición del panel del tema global indicado en `LookAndFeelPackage`.

Riesgo: no lo he podido probar en un Plasma real desde la nube. Si en la máquina virtual el usuario nuevo no recibe el tema, el plan B es un arranque automático de un solo uso que ejecute `plasma-apply-lookandfeel -a org.medleyos.desktop` en el primer inicio de sesión.

## Antitrampas

### Requisitos de Easy Anti-Cheat Linux v2 de serie (19-12-2026)

Es un requisito del encargo desde la fase 1. Comprobado el 19-12-2026 en el [anuncio de Epic](https://onlineservices.epicgames.com/news/introducing-easy-anti-cheat-linux-v2) y en el de [Fortnite en Linux](https://onlineservices.epicgames.com/news/eac-linux-v2-brings-fortnite-to-linux-in-beta): kernel y módulos firmados con claves conocidas, todas las MOK conocidas, Secure Boot, TPM 2.0, arranque medido, IOMMU sin modo de paso, lockdown en modo integrity, kexec desactivado y LSM de BPF. Universal Blue y Fedora están en la lista de claves de Epic.

Qué hace MedleyOS:

- Kernel: el de Fedora que trae `kinoite-main`, firmado por Fedora. Driver de Nvidia: el de Universal Blue (módulo `akmods`), firmado con la clave "Universal Blue, ublue kernel". Comprobé que la clave que la ISO inscribe por defecto (la de Bazzite) y la de `ublue-os/akmods` son el mismo certificado (SHA-256 `4E:5C:68:47:…:70:D1`). No compilamos kernel ni añadimos módulos propios.
- Parámetros del kernel en `/usr/lib/bootc/kargs.d/10-medleyos-anticheat.toml`: `lockdown=integrity`, `iommu.passthrough=0`, `intel_iommu=on` y `sysctl.kernel.kexec_load_disabled=1`. Son los que pone Bazzite con `ujust check-anticheat --set-kargs`, incluido `intel_iommu=on` también en AMD, porque EAC lo pide en la línea de órdenes.
- No pongo `lsm=`: ese parámetro sustituye la lista entera de LSM del kernel, y Bazzite tampoco lo toca salvo que falte bpf. Hay que comprobar en la máquina virtual que `/sys/kernel/security/lsm` incluye `bpf`.
- `medleyos-check-anticheat` comprueba todo lo anterior. Está adaptado de `ujust check-anticheat` de Bazzite (Apache 2.0), sin depender de `ujust`.
- Epic Games Launcher: Epic publica una AppImage oficial para Fedora 43 o posterior. No la meto en la imagen porque es software propietario y su licencia no permite redistribuirla; una entrada del menú la descarga de Epic.

Riesgo asumido: Bazzite deja estos parámetros como opción que activa el usuario, y nosotros los ponemos de serie. En la variante Nvidia, con Secure Boot desactivado el kernel no confía en las MOK y lockdown impide cargar el driver de Nvidia: el equipo arranca sin imagen. El README pide activar Secure Boot antes de instalar y explica cómo quitar `lockdown=integrity` desde GRUB si pasa. En la variante general no hay ese problema, porque no lleva módulos fuera del kernel de Fedora. Además, lockdown desactiva la hibernación y herramientas de undervolt.

Si el riesgo resulta excesivo, la alternativa es la de Bazzite: quitar el archivo de `kargs.d` y ofrecer una orden que los añada con `rpm-ostree kargs`.

## Licencia

### Apache 2.0 para todo lo propio (19-12-2026)

Es la licencia de la plantilla de BlueBuild de la que parte el repositorio. La uso también para el tema, el logo y el fondo, para no mezclar licencias en un proyecto pequeño.

## Construcción

### Acción de GitHub `blue-build/github-action@v1.14` (19-12-2026)

La plantilla traía la v1.13; la última publicada el 19-12-2026 es la v1.14.2. Uso `v1.14` para recibir correcciones dentro de esa versión.
