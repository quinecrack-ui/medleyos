# Comprobaciones en la máquina virtual (fase 1)

Lo que no se puede comprobar desde la nube. Hazlo con la ISO de la variante general (`medleyos.iso`) en virt-manager, siguiendo el README. Apunta al lado de cada punto si va bien o qué falla.

## Instalación y arranque

- [ ] La ISO arranca en modo UEFI y el instalador se abre.
- [ ] El instalador deja crear usuario y contraseña, e instala sin errores.
- [ ] Tras reiniciar, arranca hasta la pantalla de inicio de sesión (SDDM) y entra en Plasma.
- [ ] La sesión es Wayland: `echo $XDG_SESSION_TYPE` dice `wayland`.

## Imagen y firma

- [ ] `sudo bootc status` muestra `ghcr.io/quinecrack-ui/medleyos` como imagen en uso.
- [ ] `sudo bootc upgrade` funciona (aunque diga que no hay nada nuevo).
- [ ] Anota si `bootc status` indica que la imagen se comprueba con firma. Si no, prueba el paso de `--enforce-container-sigpolicy` del README y anota si funciona.
- [ ] `sudo bootc rollback` y reiniciar arranca la versión anterior (solo si ya hay dos versiones; si no, déjalo para dentro de unos días).

## Antitrampas (en la máquina virtual)

- [ ] `cat /proc/cmdline` incluye `lockdown=integrity iommu.passthrough=0 intel_iommu=on sysctl.kernel.kexec_load_disabled=1`.
- [ ] `cat /sys/kernel/security/lsm` incluye `bpf`.
- [ ] `sudo medleyos-check-anticheat` se ejecuta y da un resultado por cada requisito. En la máquina virtual fallarán Secure Boot, TPM o IOMMU si no los has activado en virt-manager: es normal. Pega aquí la salida.
- [ ] "Instalar Epic Games Launcher" del menú descarga el lanzador, aparece "Epic Games Launcher" en el menú y se abre.

## Identidad

- [ ] `cat /etc/os-release` muestra `NAME="MedleyOS"` y `PRETTY_NAME="MedleyOS (Fedora 45, KDE Plasma)"`.
- [ ] Preferencias del sistema > Información del sistema muestra "MedleyOS" y el logo de las cuatro teselas.
- [ ] El botón del menú de aplicaciones del panel muestra el logo.

## Tema (con el usuario recién creado, sin tocar nada antes)

- [ ] Colores oscuros con acento verde azulado (selecciones, botones activos).
- [ ] Un solo panel flotante abajo con: menú, Firefox, Dolphin, Steam, Bottles, Discover y Konsole fijados, bandeja, reloj y mostrar escritorio.
- [ ] El fondo es el mosaico de hexágonos.
- [ ] La pantalla de bloqueo (Meta+L) muestra el mismo fondo.
- [ ] Preferencias del sistema > Colores y temas > Tema global muestra "MedleyOS" seleccionado, con su vista previa.
- [ ] Crea un segundo usuario (Preferencias del sistema > Usuarios), entra con él y comprueba que también recibe el tema.

Si el tema no se aplica, ejecuta esto y pega la salida en el hilo:

```bash
grep -r -i -E "LookAndFeelPackage|ColorScheme" /etc/xdg /usr/etc/xdg /usr/share/kde-settings 2>/dev/null
echo "$XDG_CONFIG_DIRS"
```

## Apps

- [ ] En los primeros minutos sale una notificación de que se están instalando Flatpaks, y otra al terminar.
- [ ] Después están en el menú: Firefox, Steam, Bottles, Flatseal y ProtonPlus. `flatpak list --app` las muestra.
- [ ] Firefox abre una página web.
- [ ] Bottles se abre y deja crear una botella de tipo "Aplicación" (no hace falta instalar nada en ella).
- [ ] Steam se abre e inicia sesión (en la máquina virtual los juegos irán lentos o no arrancarán: es normal).
- [ ] `waydroid --version` responde. No hace falta inicializarlo: eso es la fase 2.
- [ ] `distrobox --version` responde.
- [ ] Discover se abre y muestra apps de Flathub.

## En el PC real (después de la máquina virtual)

Con la ISO de la variante Nvidia (`medleyos-nvidia.iso`) y siguiendo la sección del README sobre la EFI del NVMe:

- [ ] Antes de instalar, guarda `efi-nvme-antes.txt` como dice el README.
- [ ] Tras instalar, el `diff` de la EFI del NVMe no muestra cambios.
- [ ] Ubuntu y Windows siguen arrancando como antes.
- [ ] MedleyOS arranca desde el menú de arranque de la placa (F11).
- [ ] Antes de instalar: activa en la BIOS CSM desactivado, fTPM, IOMMU y Secure Boot como dice el README, y comprueba que Ubuntu y Windows siguen arrancando.
- [ ] En el primer arranque sale la pantalla de MokManager y acepta la contraseña `universalblue`.
- [ ] `sudo medleyos-check-anticheat` pasa todas las comprobaciones. Si falla "Solo MOK conocidas", pega la salida antes de tocar nada.
- [ ] Fortnite se instala desde el Epic Games Launcher y entra en una partida normal (no en torneos, que Epic no admite en Linux).
- [ ] `nvidia-smi` muestra la RTX 4060 Ti.
- [ ] Un juego ligero de Steam con Proton arranca y va fluido.
