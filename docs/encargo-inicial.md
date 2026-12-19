Vamos a crear desde cero un sistema operativo propio basado en Linux. Soy Joaquín, estudiante, y lo haré contigo y quizá con un compañero de clase. Tú escribirás casi todo el código y trabajarás sin mí delante; yo pruebo en mis equipos y reviso lo que hagas. Explica cada pieza en la documentación lo justo para que la entienda y pueda mantenerla sin ti.

El sistema se llama MedleyOS. El repositorio y la imagen usan `medleyos` en minúsculas. Como lema para el README puedes usar "NotSoAmbitiOS".

## Qué queremos conseguir

Un sistema gratuito y de código abierto en la línea de FlowOS (de Velotic Studios): un solo escritorio donde se abren apps de Linux, Windows y Android, cada una en su ventana, y que sea tan personalizable como un Linux normal. FlowOS es de pago y cerrado, y lo que hace es empaquetar piezas libres (Wine, Proton, Waydroid, Darling) con un escritorio propio. Nosotros haremos lo mismo con piezas libres, sin copiar su nombre, su logo ni su aspecto.

## Decisiones ya tomadas

- Base: Fedora Atomic construida con BlueBuild. El sistema entero se describe en `recipes/recipe.yml`, GitHub Actions compila y firma la imagen, y la ISO instalable se genera con `bluebuild generate-iso`.
- Escritorio: KDE Plasma 6 en Wayland, sin sesión X11 (Plasma 6.8 deja solo Wayland). Parte de una imagen base de Universal Blue con KDE; comprueba cuál conviene y su nombre exacto hoy. Si Universal Blue lo permite, haz dos variantes: una general y otra con el driver de Nvidia.
- Programas de Windows: Steam con Proton para juegos y Bottles (Wine) para programas. Para lo que Wine no aguante, WinBoat: Windows real en una máquina virtual gestionada con Docker, con cada programa en su propia ventana mediante FreeRDP y RemoteApp. Su README dice que no admite Podman ni contenedores sin root, así que hará falta Docker. La licencia de Windows la pone cada usuario: la imagen no lleva nada de Windows.
- Android: Waydroid. Hasta donde sabemos, con los drivers propietarios de Nvidia funciona sin aceleración gráfica; tenlo en cuenta en la documentación.
- Mac: fuera de la primera versión. Darling solo abre apps gráficas muy sencillas.
- Linux: Flatpak con Flathub como vía principal.
- Juegos con antitrampas: ver la sección siguiente. Es un requisito desde la fase 1.

## Juegos con antitrampas

Easy Anti-Cheat Linux v2 está disponible desde el 2 de diciembre de 2026 y con él Fortnite funciona en Linux en beta, a través del Epic Games Launcher y Proton. No usa módulo de kernel: exige Secure Boot con claves reconocidas por Epic (Universal Blue está en su lista, y también todas las MOK inscritas deben ser reconocidas), kernel y módulos firmados con esas claves (incluido el driver de Nvidia), TPM 2.0 con arranque medido, IOMMU activado sin passthrough, `lockdown=integrity`, kexec desactivado y el LSM de BPF activo. Comprueba la lista exacta y actual en la documentación de Epic antes de aplicarla.

MedleyOS tiene que cumplirlo de serie:
- Usa el kernel y los módulos firmados de Universal Blue, también los de Nvidia. No compiles un kernel propio, no añadas módulos de kernel propios y no pidas al usuario que inscriba ninguna MOK que no sea de Universal Blue. La firma con cosign de la imagen no tiene nada que ver con Secure Boot; no la confundas.
- Deja configurados los parámetros del kernel que pide Epic y preinstala o facilita el Epic Games Launcher para Linux.
- Explica en el README cómo activar Secure Boot, el TPM (fTPM en AMD) e IOMMU en la placa ASRock A520M-HVS.
- Fortnite no admite torneos en Linux; dilo en la documentación.

Los antitrampas que dependen de un driver de kernel de Windows (Riot Vanguard en Valorant, Ricochet en Call of Duty, FACEIT, EA Javelin) no tienen vía en Linux y no se van a intentar esquivar: solo los habilita el estudio de cada juego. Para esos, en la fase 2: un aviso por juego basado en el rastreador Are We Anti-Cheat Yet y una opción de "reiniciar en Windows" que arranque una sola vez la entrada Windows Boot Manager del firmware (por ejemplo con `efibootmgr --bootnext`, que cambia una variable del firmware y no escribe en ninguna partición EFI).

## Mi equipo de pruebas

PC con placa ASRock A520M-HVS, Ryzen 5 4600G, 32 GB de RAM y Nvidia RTX 4060 Ti de 8 GB. Discos: NVMe de 1 TB con Ubuntu 26.04 y COSMIC (mi sistema principal), SSD de 256 GB con Windows y un disco duro de 1 TB vacío (una partición NTFS llamada Datos), que es donde instalaremos el sistema.

La partición EFI del NVMe la comparten Ubuntu y Windows, y ya tuve que rehacerla una vez con bcdboot. El sistema nuevo no debe escribir nunca en ella. Al instalar en el disco duro se selecciona solo ese disco, para que el instalador cree allí su propia EFI, y se arranca desde el menú de arranque de la placa. Antes de llegar a eso, todas las pruebas se hacen en una máquina virtual en mi Ubuntu (GNOME Boxes o virt-manager).

## Hoja de ruta

Fase 1, la de esta sesión: una base que compila y arranca.
- Repositorio a partir de la plantilla de BlueBuild, con la imagen firmada con cosign.
- La identidad mínima de MedleyOS: el nombre en os-release y un logo sencillo.
- Un tema global de Plasma propio (Look and Feel) aplicado por defecto a los usuarios nuevos: colores, disposición del panel, iconos, cursor y un fondo de pantalla original generado por código.
- Apps preinstaladas: Steam, Bottles, Flatseal, un navegador y Waydroid, más lo que consideres necesario, explicando por qué.
- Un README en español que explique cómo compilar, generar la ISO, probarla en la máquina virtual, instalarla en el disco duro sin tocar la EFI del NVMe, y cómo actualizar y volver a la versión anterior.
- Un CLAUDE.md con este contexto resumido para futuras sesiones y un `docs/hoja-de-ruta.md` con las fases.

Fase 2: un asistente de primer arranque que configure Waydroid, instale WinBoat y Docker si el usuario lo pide y le deje elegir el aspecto.

Fase 3: un lanzador universal registrado como manejador de tipos de archivo. Abre los .exe y .msi con Bottles o Wine, los .apk con Waydroid, los .deb en un contenedor de Ubuntu con Distrobox, los .rpm en uno de Fedora, y además AppImage y Flatpak. Antes de diseñarlo, estudia blendOS, que ya instala APK, DEB y RPM con doble clic usando contenedores, y aprovecha lo que sirva.

Fase 4: el puente para apps de Windows que dependen del escritorio de Windows (sección siguiente).

## El puente de escritorio (fase 4, tenlo presente desde el principio)

Quiero que funcionen apps de Windows como Wallpaper Engine que dependen del escritorio de Windows, sin convertir Plasma en un escritorio tipo Windows. Esto es lo que sabemos:

- Hay tres grupos. El primero son las apps que dibujan en una capa del escritorio: fondos animados como Wallpaper Engine y Lively Wallpaper, widgets como los de Rainmeter, barras ancladas a un borde y superposiciones. Estas admiten un puente general: implementar en Wine las piezas de Explorer que usan (la ventana Progman, el mensaje no documentado 0x052C que crea la ventana WorkerW, la función SHAppBarMessage) y convertirlas en capas del escritorio de Plasma. El segundo son las apps que modifican Explorer por dentro (StartAllBack, ExplorerPatcher, TranslucentTB, mods de Windhawk): no tienen puente posible, solo un equivalente nativo en Plasma. El tercero son las apps que controlan otras ventanas o todo el teclado (FancyZones, AutoHotkey): Wayland las limita a propósito, así que hay que resolverlas en KWin o con los portales.
- Wine usa por defecto su driver de X11 a través de XWayland. Su driver de Wayland es más nuevo y se espera que madure hacia Wine 12, a principios de 2027. El puente se empieza por el lado de X11 y se pasa a layer-shell cuando el driver de Wayland esté listo.
- KWin quitó en 2024 la regla de ventana que forzaba el tipo de ventana, así que no podemos depender de reglas de ventana: habrá que marcar el tipo desde Wine o con un script de KWin. Comprueba cómo está esto hoy.
- Proyectos que ya existen: wallpiper (capa de traducción para Wallpaper Engine con Proton, licencia MIT, todavía temprano), wallpaper-engine-kde-plugin (Plasma 6) y linux-wallpaperengine. Si mejoramos alguno, enviamos los cambios al proyecto original.
- Las pruebas se hacen con apps gratuitas: Lively Wallpaper y Rainmeter.
- WinBoat no sirve para esto, porque esas apps cambiarían el escritorio del Windows oculto, no el nuestro.

Esta fase se depurará con Claude Code en la terminal de un equipo de pruebas, no en la nube.

## Cómo quiero que trabajes

- Trabajas solo, sin mí delante. No me esperes para decidir: elige tú los colores y la disposición del panel, y apunta cada decisión con su motivo en `docs/decisiones.md`, para que pueda cambiarla después.
- Estamos en diciembre de 2026. Antes de usar nombres de imágenes, módulos de BlueBuild o paquetes, compruébalos en la documentación actual; no te fíes de lo que recuerdes.
- Trabaja en una rama y abre un pull request, con commits pequeños y mensajes claros en español. No hagas merge a main ni subas nada directamente a main: eso lo hago yo cuando lo revise.
- Comprueba todo lo que puedas: `bluebuild validate` si consigues instalarlo, y el resultado de GitHub Actions en el pull request, con `gh` o con las herramientas de GitHub de la sesión. Si un flujo falla, lee el registro, corrige y vuelve a comprobar.
- El secreto SIGNING_SECRET ya está creado en el repositorio y `cosign.pub` ya está en la raíz. No generes claves nuevas ni subas nunca claves ni secretos.
- Si algo te bloquea de verdad (un permiso de GitHub, algo que solo puedo hacer yo), apúntalo en `docs/pendiente.md` y sigue con lo demás.
- Respeta la licencia de cada componente y no metas en la imagen nada de Windows, de Wallpaper Engine ni de otros programas de pago.
- La documentación y las explicaciones, en español, claras y sin relleno ni emojis. Los nombres de variables y de archivos de código, en inglés.

## La fase 1 está terminada cuando

- Hay un pull request abierto con todo el trabajo de la fase.
- La receta pasa la validación y el último flujo de GitHub Actions del pull request ha terminado sin errores.
- El README explica cómo generar la ISO, probarla en una máquina virtual e instalarla en el disco duro sin tocar la EFI del NVMe.
- La imagen cumple los requisitos de Easy Anti-Cheat Linux v2 que dependen del sistema, y el README explica lo que tengo que activar yo en la placa.
- CLAUDE.md, `docs/hoja-de-ruta.md` y `docs/decisiones.md` recogen este contexto y las decisiones tomadas.
- Al final de la sesión me has dejado una lista de lo que tengo que comprobar yo en la máquina virtual.
