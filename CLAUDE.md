# CLAUDE.md

Context for future Claude sessions in this repository.

## Project

MedleyOS (repository and image: `medleyos`; tagline: "NotSoAmbitiOS") is a free and open source operating system based on Fedora Atomic, built with BlueBuild, with KDE Plasma 6 on Wayland (no X11 session). Goal: a single desktop where Linux apps (Flatpak/Flathub), Windows apps (Steam with Proton, Bottles with Wine, and WinBoat with Docker for what Wine cannot run) and Android apps (Waydroid) open side by side, each in its own window. It takes the idea of FlowOS (Velotic Studios), which is paid and closed source, without copying its name, logo or look. macOS is out of scope for the first version.

MedleyOS is meant for anyone, on any computer. Claude writes most of the code; the maintainers test and review. The documentation must be enough for someone to maintain each piece without Claude.

## Working rules

- Everything in the repository is in English: documentation, comments, docs file names and commit messages. `README.es.md` is the Spanish translation of `README.md`; update both together. Write clearly, without filler or emojis.
- Documentation is general, for any computer. Do not describe a specific person's hardware, disks or partitions.
- Work on a branch and deliver through a pull request, with small commits. Never merge or push to `main`: the maintainer does that after reviewing.
- Check current documentation for image names, BlueBuild modules and package names before using them.
- Validate with `bluebuild validate recipes/recipe.yml` and `recipes/recipe-nvidia.yml`, and check the GitHub Actions result on the PR.
- Record each decision and its reason in `docs/decisions.md`. Report blockers in the pull request, not in the repository.
- Never generate keys or commit secrets. The cosign private key is in the `SIGNING_SECRET` repository secret; the public key is `cosign.pub`.
- Respect each component's license. No Windows components, Wallpaper Engine or paid software in the image. Windows licenses and paid games are each user's responsibility.
- Installing MedleyOS must never write to another operating system's EFI system partition. The documented install path uses a separate disk with its own EFI partition. Test every change in a virtual machine first.

## Layout

- `recipes/recipe.yml` (standard edition) and `recipes/recipe-nvidia.yml` (Nvidia edition, `akmods` module with `nvidia-open`). Shared modules are in `recipes/common/`.
- Base: `ghcr.io/ublue-os/kinoite-main`, `image-version: 45` (Plasma 6.8).
- `files/system/` is copied to the image root: logo, global theme `org.medleyos.desktop`, color scheme `MedleyOSDark`, wallpapers `MedleyOSMosaic` (default) and `MedleyOS`, icon themes `MedleyOS` and `MedleyOS-Light`.
- Mosaic desktop: the layout file of the global theme (top bar and dock) is used at the first login and by `medleyos-appearance desktop mosaic`. `files/src/plasmoid_medleyos_activeapp/` is the widget with the name of the app in use, and `files/src/plasmoid_medleyos_menu/` the application menu (Plasma's private `kicker` models: check it when Plasma changes version).
- `mosaic` stage: `build-mosaic.sh` compiles Plasma's task manager with `dock-marks.patch` and Breeze's window decoration, as `org.medleyos.decoration`, with `window-buttons.patch` (`files/scripts/mosaic/`). If a patch no longer applies, the build warns and leaves that part out: update the patch. The rule that tells Windows and Android apps by the name of their menu entry is in `code/origin.js` and in the dock patch.
- `files/scripts/apply-theme-defaults.py` writes the theme values to `/etc/xdg` at build time.
- `files/system/usr/bin/medleyos-open` and `files/system/usr/lib/medleyos/launcher/`: the universal launcher. `formats.py` reads files without running them, `windows.py` uses Bottles and WinBoat, `android.py` Waydroid, `containers.py` Distrobox and rpm-ostree. Everything else (menu entries, right click menu, Installed Apps page) only calls the command. Its Spanish texts are in the catalog of `kcm_medleyos_apps`. When Bottles, Distrobox, Waydroid or WinBoat change version, check what `windows.py`, `containers.py` and `android.py` say about them. `files/system/usr/share/mime/packages/medleyos.xml` and `files/scripts/set-file-associations.py` make it the default application.
- `files/src/kcm_medleyos_*/`: the pages of the four MedleyOS groups in System Settings (`files/system/usr/share/systemsettings/categories/`), built in the `kcms` stage (`recipes/common/stages.yml`). They only call `medleyos-*` commands; keep the logic there. Anti-Cheat and MedleyOS Updates have their own C++; `kcm_medleyos_summary` has a switch for each optional feature (add new ones there too); the others are only QML on top of `files/src/common/` (`page.cmake`), which also has the `Command` class that the assistant uses.
- `medleyos-icons` and `files/system/usr/lib/medleyos/icons/`: icons of the installed apps in the Mosaic style, chosen by the user in the App Icons page. `draw.py` never redraws or recolors a logo; `theme.py` writes the user theme `medleyos-apps`, which inherits from the one in use; `search.py` is the only part that uses the internet, only when asked. Logos of others never go in the image. `files/system/usr/libexec/medleyos-discover` opens Discover with the theme that ours inherits from, so that it does not mix both styles.
- `files/src/medleyos_welcome/`: the first-boot assistant (`medleyos-welcome`), built in the same stage. It is only a front end: each step reads `medleyos-* --machine` (`key=value` lines) and runs the same commands, with `pkexec` and a polkit action when they need root. Spanish catalog in `po/es/`.
- `wallpaper-engine` stage: builds the Wallpaper Engine plugin for Plasma from a fixed commit (`files/scripts/build-wallpaper-engine.sh`). Update the commit when Plasma changes version. `wallpaper-engine-follow.patch` and `medleyos-wallpaper-engine` go together: the command, started by `medleyos-wallpaper-engine.path`, makes Wallpaper Engine save the chosen wallpaper and shows it in the "Image" wallpaper type of Plasma, which `add-live-wallpapers.py` and `MedleyosLiveWallpaper.qml` extend with a copy of the plugin's `main.qml` (`make-wallpaper-engine-view.py`). The user configures nothing and never changes the wallpaper type. The patch is for those who use the plugin's own type. `wallpaper-engine-scenes.patch` fixes slow scene wallpapers and their missing particles, and `wallpaper-engine-placeholder.patch` the wrong image shown while a scene loads; drop each one when the plugin fixes it.
- `open-with` stage: `build-open-with.sh` compiles `xdg-desktop-portal-kde` with `open-with-default.patch` (downloads open with the default app; "Set as Default and Open"). If the patch no longer applies, the build warns and keeps Fedora's program: update the patch.
- Sections of the application menu: `files/system/etc/xdg/menus/applications-merged/medleyos.menu` and `SECTIONS` in `launcher/desktop.py`.
- WinBoat's version and SHA-256 are in `files/system/usr/bin/medleyos-winboat`. Docker is in the image but off.
- `tests/`: tests of the commands and translations (`python3 -m unittest discover -s tests`), run by `.github/workflows/checks.yml` with shellcheck and file validators.
- `tests/android-arm.sh`, run by `android-arm.yml`, starts a real Android and opens an ARM app with the translator of `medleyos-android arm`. Run it when Waydroid's image or the translator changes.
- Version numbers (v2.20): `recipes/phase` has the phase, `build.yml` calculates the number with `tools/next_version.py` from the `v*` tags, and `set-version.sh` writes it to os-release. When a phase is finished and the next one merged, change `recipes/phase`. See `docs/decisions.md`.
- System updates are installed only when the user asks: `files/scripts/disable-automatic-updates.sh` turns off the base image's timer. `medleyos-update-notify` only tells the user that there is one. `medleyos-update rollback` goes back to a version installed before, downloading it if it is no longer on the disk; do not delete old images from GHCR. While an older version runs and a newer one is on the disk, `medleyos-version-icon` (once at login) puts the widget `files/src/plasmoid_medleyos_version/` next to the clock.
- Background services must do nothing when they are not needed: `recipes/common/background.yml` and the drop-ins in `files/system/usr/lib/systemd/` limit those of the base image. The commands they use are in `files/system/usr/libexec/`.
- `medleyos-antivirus`: optional, off by default. It runs ClamAV (`install-antivirus.sh`) as the user, never as root, from `medleyos-antivirus-*.timer`, the right click menu or the Virus Protection page. `clamscan` is the default; `medleyos-antivirus-clamd.service` runs only if the user chooses `clamd`.
- `medleyos-protection`: optional, off by default. It isolates the Windows programs (`permissions()` in `launcher/windows.py`) and copies the home folders with Btrfs snapshots, from `medleyos-protection-copy.timer`. When Bottles, Steam, WinBoat or Waydroid change what they can reach, update "Viruses and malware" in both READMEs.
- Remote access (`medleyos-remote`) is off until the user turns it on. While it is on, `files/system/usr/libexec/medleyos-trial-boot` makes GRUB start each new version once and go back if the user does not confirm it.
- Boot splash: Plymouth theme `medleyos` in `files/system/usr/share/plymouth/themes/`, set by `files/scripts/set-boot-splash.sh`. It needs the `initramfs` module after it in both recipes.
- `tools/generate_icons.py` draws the icon themes (no `clipPath`, `mask` or `filter`: Qt ignores them), `tools/generate_mosaic_wallpaper.py` the wallpaper and `tools/generate_boot_logo.py` the boot logo; their images are committed.
- Easy Anti-Cheat Linux v2 is a requirement from phase 1: Fedora kernel and Universal Blue Nvidia driver (keys Epic recognizes), kernel arguments that are opt-in through `medleyos-anticheat enable` (no `kargs.d` file, see `docs/decisions.md`), `medleyos-check-anticheat` and `medleyos-install-epic-launcher`. Do not build a custom kernel or add custom kernel modules, and do not ask users to enroll any MOK other than Universal Blue's. Cosign image signing is unrelated to Secure Boot. Anti-cheat systems that depend on a Windows kernel driver (Vanguard, Ricochet, FACEIT, Javelin) are not to be bypassed.
- Phases and status: `docs/roadmap.md`. Decisions: `docs/decisions.md`. Manual checks: `docs/testing.md`. Contributor guide: `CONTRIBUTING.md`.

## Phase 4, keep in mind

The desktop bridge for Windows apps (Wallpaper Engine, Lively Wallpaper, Rainmeter) is debugged locally, with Claude Code in a terminal on a test machine. Technical summary and KWin status in `docs/roadmap.md`.
