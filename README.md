# MedleyOS

*NotSoAmbitiOS*

MedleyOS es un sistema operativo libre basado en Fedora Atomic con KDE Plasma 6 en Wayland. La idea es que en un mismo escritorio se abran apps de Linux, de Windows y de Android, cada una en su ventana. Para Windows usa Steam con Proton, Bottles (Wine) y, más adelante, WinBoat; para Android, Waydroid; para Linux, Flatpak con Flathub.

Las decisiones tomadas hasta ahora y su motivo están en [docs/decisiones.md](docs/decisiones.md), y las fases del proyecto en [docs/hoja-de-ruta.md](docs/hoja-de-ruta.md).

Hay dos variantes de la imagen:

| Imagen | Para qué equipos |
| --- | --- |
| `ghcr.io/quinecrack-ui/medleyos` | Gráficos AMD o Intel, y máquinas virtuales |
| `ghcr.io/quinecrack-ui/medleyos-nvidia` | Tarjetas Nvidia RTX 20 o posteriores y GTX 16 (driver `nvidia-open`) |

## Cómo está hecho

El sistema no se instala paquete a paquete como un Linux clásico. Es una imagen de contenedor que GitHub Actions compila entera cada día, y el equipo descarga y arranca la imagen completa. Por eso una actualización no puede quedarse a medias y siempre se puede volver a la versión anterior.

La herramienta que construye la imagen es [BlueBuild](https://blue-build.org). Lee una receta en YAML y la convierte en un Containerfile. Las piezas del repositorio son estas:

| Ruta | Qué contiene |
| --- | --- |
| `recipes/recipe.yml` | Receta de la variante general: imagen base y lista de módulos |
| `recipes/recipe-nvidia.yml` | Receta de la variante Nvidia: lo mismo más el driver |
| `recipes/common/system.yml` | Módulos comunes: archivos, paquetes RPM, `os-release` y tema |
| `recipes/common/flatpaks.yml` | Apps Flatpak que se instalan en el primer arranque |
| `files/system/` | Archivos que se copian tal cual a la raíz de la imagen |
| `files/scripts/apply-theme-defaults.py` | Script que se ejecuta al compilar y deja el tema MedleyOS como predeterminado |
| `files/system/usr/lib/bootc/kargs.d/` | Parámetros del kernel que pide Easy Anti-Cheat Linux v2 |
| `files/system/usr/bin/medleyos-*` | Órdenes propias: comprobar los requisitos de antitrampas e instalar el Epic Games Launcher |
| `tools/generate_wallpaper.py` | Genera el fondo de pantalla y las vistas previas del tema |
| `.github/workflows/build.yml` | Flujo de GitHub Actions que compila y firma las dos variantes |
| `cosign.pub` | Clave pública para comprobar la firma de las imágenes |

La base es `ghcr.io/ublue-os/kinoite-main:45`, de Universal Blue: Fedora Kinoite 45 (KDE Plasma 6.8) con códecs y algunos ajustes. Sobre ella la receta añade:

- Waydroid y Distrobox como paquetes RPM, porque necesitan integrarse con el kernel y con los contenedores del sistema.
- Firefox, Steam, Bottles, Flatseal y ProtonPlus como Flatpak, que se instalan solos en el primer arranque. En [docs/decisiones.md](docs/decisiones.md) está por qué cada uno.
- La identidad del sistema en `/etc/os-release` y el logo.
- Los parámetros del kernel que exige Easy Anti-Cheat Linux v2 y las órdenes para comprobar el equipo e instalar el Epic Games Launcher (sección [Juegos con antitrampas](#juegos-con-antitrampas-easy-anti-cheat)).
- El tema global de Plasma "MedleyOS": esquema de colores propio, iconos y cursor Breeze, panel flotante abajo y un fondo de mosaico de hexágonos generado por código.

### El tema

El tema global (Look and Feel) está en `files/system/usr/share/plasma/look-and-feel/org.medleyos.desktop/`:

- `contents/defaults` dice qué colores, iconos, cursor y decoración de ventanas usa.
- `contents/layouts/org.kde.plasma.desktop-layout.js` crea el panel y pone el fondo la primera vez que un usuario inicia sesión.

El esquema de colores está en `files/system/usr/share/color-schemes/MedleyOSDark.colors` y el fondo en `files/system/usr/share/wallpapers/MedleyOS/`. Al compilar, `files/scripts/apply-theme-defaults.py` escribe esos valores en `/etc/xdg`, que es donde KDE busca la configuración del sistema. Un usuario nuevo los hereda; si los cambia, lo suyo se guarda en `~/.config` y tiene prioridad.

Para cambiar el fondo, edita los parámetros del principio de `tools/generate_wallpaper.py` (semilla, colores, tamaño de los hexágonos) y ejecútalo desde la raíz del repositorio:

```bash
sudo apt install python3-pil
python3 tools/generate_wallpaper.py
```

Después haz commit de las imágenes que genera. La compilación de la imagen no ejecuta el script.

## Compilar

No hace falta compilar en tu equipo. Cada push a una rama y cada pull request lanzan el flujo `bluebuild` en GitHub Actions, que compila las dos variantes. Además se compila todos los días a las 06:00 UTC para recoger las actualizaciones de Fedora y de Universal Blue.

- En un pull request, la imagen se compila para comprobar que no hay errores y se publica con una etiqueta del PR.
- En `main`, las imágenes se firman con cosign y se publican en `ghcr.io/quinecrack-ui/medleyos` y `ghcr.io/quinecrack-ui/medleyos-nvidia`.

El resultado se ve en la pestaña Actions del repositorio. Si un paso falla, el registro de ese paso dice qué módulo falló y por qué.

Para comprobar la receta antes de subir nada:

```bash
cargo install blue-build --locked
bluebuild validate recipes/recipe.yml
bluebuild validate recipes/recipe-nvidia.yml
```

### La firma de las imágenes

Las imágenes se firman con [cosign](https://github.com/sigstore/cosign). La clave privada vive solo en el secreto `SIGNING_SECRET` del repositorio y en tu equipo; la pública es `cosign.pub`, en la raíz. Nunca subas la clave privada (`cosign.key`): el `.gitignore` ya la excluye.

Para comprobar a mano que una imagen publicada está firmada con nuestra clave:

```bash
cosign verify --key cosign.pub ghcr.io/quinecrack-ui/medleyos
```

## Generar la ISO

La ISO se genera en tu Ubuntu a partir de la imagen ya publicada en GitHub. Necesitas Podman (o Docker) y la herramienta `bluebuild`:

```bash
sudo apt install podman cargo
cargo install blue-build --locked
```

Para que la imagen se pueda descargar sin credenciales, el paquete tiene que ser público: en GitHub, Packages > medleyos > Package settings > Change visibility > Public. Repite con `medleyos-nvidia`.

Variante general (la que usarás en la máquina virtual):

```bash
sudo ~/.cargo/bin/bluebuild generate-iso --iso-name medleyos.iso \
  image ghcr.io/quinecrack-ui/medleyos:latest
```

Variante Nvidia (la de tu PC con la RTX 4060 Ti):

```bash
sudo ~/.cargo/bin/bluebuild generate-iso --iso-name medleyos-nvidia.iso \
  --secure-boot-url https://github.com/ublue-os/akmods/raw/main/certs/public_key.der \
  image ghcr.io/quinecrack-ui/medleyos-nvidia:latest
```

La ISO aparece en la carpeta desde la que ejecutas el comando. Pesa varios GB y tarda un rato. El instalador es Anaconda: pide usuario y contraseña antes de instalar.

Sobre `--secure-boot-url`: el driver de Nvidia es un módulo del kernel firmado con la clave de Universal Blue, no con la de Fedora. La ISO deja preparada la inscripción de esa clave como MOK (Machine Owner Key): la primera vez que arranques el sistema instalado aparecerá una pantalla azul de MokManager; elige "Enroll MOK" y escribe la contraseña `universalblue`. La clave de esa URL es la misma que la ISO usa por defecto (comprobado el 19-12-2026: las dos son "Universal Blue, ublue kernel"), y Universal Blue está en la lista de claves que Epic reconoce. La variante general usa el kernel de Fedora sin módulos extra y no necesita esa clave.

Importante para la variante Nvidia: MedleyOS arranca con `lockdown=integrity` para cumplir los requisitos de Easy Anti-Cheat. Con lockdown, el kernel solo carga módulos firmados con claves en las que confía, y con Secure Boot desactivado no confía en las MOK. Por tanto, si Secure Boot está desactivado o no registraste la clave, el driver de Nvidia no carga y no habrá imagen en pantalla. Activa Secure Boot antes de instalar (sección [Juegos con antitrampas](#juegos-con-antitrampas-easy-anti-cheat)). Si aun así te quedas sin imagen, en el menú de GRUB pulsa `e` sobre la entrada de MedleyOS, borra `lockdown=integrity` de la línea que empieza por `linux`, pulsa Ctrl+X, y arregla Secure Boot desde ahí.

## Probar en una máquina virtual

Todas las pruebas se hacen primero en una máquina virtual en tu Ubuntu. Recomiendo virt-manager porque deja elegir el firmware UEFI, que es como arrancará el PC de verdad.

```bash
sudo apt install virt-manager
sudo usermod -aG libvirt "$USER"   # cierra sesión y vuelve a entrar
```

1. En virt-manager, Archivo > Nueva máquina virtual > Medio de instalación local, y elige `medleyos.iso`. Si no detecta el sistema, escribe "Fedora 45" (o el Fedora más reciente de la lista).
2. Memoria: 8 GB. CPU: 4. Disco: 64 GB.
3. Marca "Personalizar la configuración antes de instalar". En Vista general, Firmware: elige la opción UEFI (`OVMF_CODE_4M.fd` o similar, sin "secboot" para empezar). En Vídeo, modelo Virtio.
4. Inicia la instalación, elige el disco virtual, crea tu usuario y reinicia.

En la máquina virtual no hay aceleración 3D, así que Steam y Waydroid van lentos o no arrancan del todo. Lo que importa en esta fase es que el sistema arranque, que el tema se vea bien y que las apps estén instaladas. La lista de lo que hay que comprobar está en [docs/comprobaciones-vm.md](docs/comprobaciones-vm.md).

## Instalar en el disco duro sin tocar la EFI del NVMe

Tu PC tiene tres discos y la partición EFI del NVMe la comparten Ubuntu y Windows. MedleyOS no debe escribir en ella. La forma de conseguirlo es que el instalador solo vea como destino el disco duro de 1 TB, cree allí su propia partición EFI, y que arranques MedleyOS desde el menú de arranque de la placa (F11 en las placas ASRock).

Antes de instalar, desde Ubuntu:

1. Haz una copia de la partición EFI del NVMe y anota su estado, para poder comprobar después que no ha cambiado:

    ```bash
    sudo tar -czf ~/efi-nvme-copia.tar.gz -C /boot/efi .
    sudo find /boot/efi -type f -exec sha256sum {} + | sort -k2 > ~/efi-nvme-antes.txt
    ```

2. Identifica el disco duro por tamaño y modelo, para no confundirlo en el instalador:

    ```bash
    lsblk -o NAME,SIZE,MODEL,FSTYPE,LABEL
    ```

    El disco duro es el de 1 TB que tiene una partición NTFS con la etiqueta `Datos`. El NVMe aparece como `nvme0n1`.

3. Si quieres el máximo de seguridad, desconecta físicamente el SSD de Windows (cable SATA) mientras instalas. El NVMe es más incómodo de quitar; con seleccionar bien el disco basta.

Durante la instalación, en Anaconda:

1. En "Destino de la instalación", marca solo el disco duro de 1 TB. Desmarca el NVMe y el SSD si aparecen marcados.
2. Elige que el instalador reclame el espacio y borra la partición `Datos` (está vacía). Con particionado automático, Anaconda crea en ese mismo disco su propia partición EFI, `/boot` y la partición del sistema.
3. Si el instalador muestra "Resumen del disco completo y gestor de arranque", comprueba que el dispositivo de arranque es el disco duro y no el NVMe.
4. Antes de pulsar "Comenzar la instalación", revisa el resumen: todas las particiones nuevas tienen que estar en el disco duro (`sda` o `sdb`, nunca `nvme0n1`).

El instalador también añade una entrada de arranque en la memoria de la placa (la NVRAM de UEFI). Eso no escribe en la partición EFI del NVMe. Puede cambiar el orden de arranque; si después la placa arranca MedleyOS por defecto, en la BIOS (F2) vuelve a poner Ubuntu primero en "Boot Option Priorities".

Después de instalar, arranca Ubuntu y comprueba que la EFI del NVMe está igual:

```bash
sudo find /boot/efi -type f -exec sha256sum {} + | sort -k2 > ~/efi-nvme-despues.txt
diff ~/efi-nvme-antes.txt ~/efi-nvme-despues.txt && echo "La EFI del NVMe no ha cambiado"
```

Para arrancar MedleyOS, pulsa F11 al encender y elige el disco duro.

## Actualizar y volver a la versión anterior

Comprobar qué versión está en uso y cuál hay preparada:

```bash
sudo bootc status
```

Actualizar a la última imagen publicada (se aplica al reiniciar):

```bash
sudo bootc upgrade
systemctl reboot
```

El sistema guarda la versión anterior. Si una actualización da problemas, puedes elegirla en el menú de GRUB al arrancar, o dejarla como predeterminada:

```bash
sudo bootc rollback
systemctl reboot
```

Para quedarte en una compilación concreta, cambia a su etiqueta. Las etiquetas disponibles están en la página del paquete en GitHub (Packages > medleyos):

```bash
sudo bootc switch ghcr.io/quinecrack-ui/medleyos:ETIQUETA
```

Para pasar de la variante general a la de Nvidia, o al revés, se usa el mismo comando con la otra imagen.

Si instalaste desde una ISO generada antes de tener la firma, o cambias de imagen a mano, la primera vez el cambio se hace sin exigir firma, y después ya con ella:

```bash
sudo bootc switch ghcr.io/quinecrack-ui/medleyos:latest
systemctl reboot
sudo bootc switch --enforce-container-sigpolicy ghcr.io/quinecrack-ui/medleyos:latest
systemctl reboot
```

## Juegos con antitrampas (Easy Anti-Cheat)

Desde el 2 de diciembre de 2026, Easy Anti-Cheat tiene una versión para Linux (EAC Linux v2) con la que Fortnite funciona en beta, a través del Epic Games Launcher y Proton. No usa un módulo del kernel; a cambio, exige que el sistema arranque de una forma comprobable. Los requisitos, según el [anuncio de Epic](https://onlineservices.epicgames.com/news/introducing-easy-anti-cheat-linux-v2):

| Requisito | Quién lo pone |
| --- | --- |
| Kernel y módulos firmados con claves que Epic reconoce (también el driver de Nvidia) | MedleyOS: kernel de Fedora y driver de Universal Blue, las dos en la lista de Epic |
| Todas las MOK inscritas en el firmware deben ser conocidas | Tú: no inscribas claves propias (ver abajo) |
| Secure Boot activado, arrancando solo con claves conocidas | Tú, en la BIOS |
| TPM 2.0 activado | Tú, en la BIOS (fTPM en AMD) |
| Arranque medido | MedleyOS: GRUB lo hace por defecto |
| IOMMU activado en la BIOS, y en el kernel sin modo de paso | Tú en la BIOS; MedleyOS pone `iommu.passthrough=0` e `intel_iommu=on` |
| Lockdown del kernel en modo integrity | MedleyOS: `lockdown=integrity` |
| kexec desactivado | MedleyOS: `sysctl.kernel.kexec_load_disabled=1` |
| LSM de BPF activo | Kernel de Fedora (compruébalo con la orden de abajo) |

Los parámetros del kernel están en `files/system/usr/lib/bootc/kargs.d/10-medleyos-anticheat.toml` y son los mismos que usa Bazzite. Tienen un coste: `lockdown=integrity` desactiva la hibernación y bloquea herramientas que escriben en `/dev/mem` o en registros de la CPU, como las de undervolt y algunos controles de ventiladores.

Para comprobar el equipo, abre "Comprobar requisitos de antitrampas" en el menú, o ejecuta:

```bash
sudo medleyos-check-anticheat
```

Para instalar el Epic Games Launcher, abre "Instalar Epic Games Launcher" en el menú. Descarga la AppImage oficial desde [launcher.epicgames.com](https://launcher.epicgames.com/) a `~/Applications` y la añade al menú. No viene dentro de la imagen porque es software propietario de Epic.

Fortnite en Linux no admite torneos: Epic dice que los torneos tienen requisitos de integridad especiales que todavía no cumple ningún Linux.

### Qué activar en la BIOS de la ASRock A520M-HVS

Entra en la BIOS pulsando F2 o Supr al encender. Los nombres de los menús pueden cambiar un poco según la versión de la BIOS; estos son los de las placas ASRock AM4 según las [preguntas frecuentes de ASRock](https://www.asrock.com/support/faq.asp?k=key+bios). Si un menú no coincide, busca el nombre de la opción.

1. CSM desactivado: Boot > CSM > Disabled. Todos tus sistemas tienen que arrancar en modo UEFI. Ubuntu y Windows 10/11 instalados en discos GPT ya lo hacen; compruébalo antes en Windows con `msinfo32` ("Modo de BIOS: UEFI") y en Ubuntu con `ls /sys/firmware/efi`.
2. TPM 2.0 (fTPM): Advanced > CPU Configuration > AMD fTPM switch > AMD CPU fTPM. Si existe Advanced > Trusted Computing > Security Device Support, ponlo en Enabled.
3. IOMMU: Advanced > AMD CBS > NBIO Common Options > IOMMU > Enabled. En algunas versiones está en Advanced > AMD CBS > IOMMU. Activa también Advanced > CPU Configuration > SVM Mode.
4. Secure Boot: Security > Secure Boot. Si "Secure Boot Mode" está en Custom y no hay claves, entra en Key Management > Install default Secure Boot keys. Después pon Secure Boot en Enabled. Guarda con F10 y comprueba al volver que el estado dice "Active".

Las claves por defecto incluyen las de Microsoft, que firman el cargador (shim) de Ubuntu, Fedora y MedleyOS, y el de Windows. Los tres sistemas siguen arrancando.

Ojo con Ubuntu: la lista de MOK es del firmware y la comparten todos los sistemas del PC. Si Ubuntu usa el driver de Nvidia compilado con DKMS, al activar Secure Boot te pedirá inscribir una MOK propia de tu equipo. Esa clave no está en la lista de Epic y hará que EAC falle también en MedleyOS. Antes de activar Secure Boot, mira en Ubuntu qué paquete de Nvidia usas (`dpkg -l | grep -E "linux-modules-nvidia|nvidia-dkms"`): con `linux-modules-nvidia-*`, que firma Canonical, no hace falta MOK; con `nvidia-dkms-*`, cambia a la versión firmada desde "Software y actualizaciones" > "Controladores adicionales" antes de seguir. `medleyos-check-anticheat` lista las MOK que Epic no reconoce.

### Juegos cuyo antitrampas no funciona en Linux

Los antitrampas que dependen de un driver de kernel de Windows no tienen vía en Linux, y MedleyOS no va a intentar esquivarlos: solo los habilita el estudio de cada juego. Son, entre otros, Riot Vanguard (Valorant), Ricochet (Call of Duty), FACEIT y EA Javelin. Para esos juegos, la fase 2 añadirá un aviso basado en el rastreador [Are We Anti-Cheat Yet](https://areweanticheatyet.com/) y una opción de "reiniciar en Windows".

## Qué funciona y qué no

- Juegos de Windows: Steam con Proton. Fortnite y otros juegos con Easy Anti-Cheat Linux v2: ver la sección anterior.
- Programas de Windows: Bottles. Para lo que Wine no aguante, WinBoat llegará en la fase 2.
- Android: Waydroid está instalado, pero se configura en la fase 2. Con el driver propietario de Nvidia, Waydroid funciona sin aceleración gráfica (renderizado por software), así que va más lento que en AMD o Intel.
- Mac: fuera de la primera versión.

## Licencias

El código y los archivos propios de este repositorio (recetas, scripts, tema, logo y fondo) están bajo la licencia Apache 2.0, la misma de la plantilla de BlueBuild de la que parte. `medleyos-check-anticheat` está adaptado de `ujust check-anticheat` de [Bazzite](https://github.com/ublue-os/bazzite), también Apache 2.0. Cada componente instalado conserva su propia licencia. La imagen no incluye nada de Windows ni programas de pago: cada usuario pone su propia licencia de Windows si usa WinBoat.
