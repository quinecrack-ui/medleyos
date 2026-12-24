# Testing checklist (phase 1)

What cannot be checked in CI. Use the standard edition ISO (`medleyos.iso`) in a virtual machine with UEFI firmware, as described in the README. Note next to each item whether it works or what fails.

## Installation and boot

- [ ] The ISO boots in UEFI mode and the installer opens.
- [ ] The installer lets you create a user and password, and installs without errors.
- [ ] While the system starts, the screen shows the MedleyOS logo with a spinner below (the firmware logo may appear for a moment before it). The same screen appears when restarting and shutting down.
- [ ] After rebooting, the system reaches the login screen (SDDM) and logs into Plasma.
- [ ] The session is Wayland: `echo $XDG_SESSION_TYPE` prints `wayland`.

## Image and signature

- [ ] `sudo bootc status` shows `ghcr.io/quinecrack-ui/medleyos` as the booted image.
- [ ] `sudo bootc upgrade` works (even if it says there is nothing new).
- [ ] Note whether `bootc status` says the image is verified with a signature. If not, try the `--enforce-container-sigpolicy` step from the README and note whether it works.
- [ ] `sudo bootc rollback` and a reboot start the previous version (only once there are two versions; otherwise try again a few days later).

## Updates

- [ ] `systemctl is-enabled rpm-ostreed-automatic.timer` prints `disabled`. A system installed from an older ISO must print it too after updating.
- [ ] System Settings > System shows "MedleyOS Updates", and opening it does not start any download.
- [ ] With no update available, "Look for Updates" ends in "MedleyOS is up to date."
- [ ] With an update available (for example, after `sudo bootc rollback` and a restart, or from an older ISO), a dialog offers "Update" and "Later". "Later" installs nothing, and the page keeps a message with an "Update" button.
- [ ] "Update" asks for the password and shows a progress bar. Closing System Settings does not stop it: opening the page again shows it is still running.
- [ ] When it finishes, a dialog offers "Restart Now" and "Restart Later". After restarting, "Look for Updates" says the system is up to date.
- [ ] Cancelling the password prompt installs nothing. Without a network connection, the page shows an error.
- [ ] With the system language set to Spanish, the page is in Spanish.

## Anti-cheat

- [ ] On a fresh install, `cat /proc/cmdline` does not include `lockdown=integrity`, and `sudo medleyos-anticheat status` says "off".
- [ ] System Settings > Security & Privacy shows "Anti-Cheat", and searching "Anti-Cheat" in the app menu finds it. The switch is gray.
- [ ] Turning the switch on asks for the password, the switch turns teal, and a "Restart Required" dialog offers "Restart Now" and "Restart Later". "Restart Later" closes it and leaves a reminder at the top of the page. In a virtual machine with the Nvidia edition and Secure Boot off, the switch is disabled and a warning explains why: that is expected.
- [ ] Cancelling the password prompt puts the switch back where it was.
- [ ] With the system language set to Spanish, the page is in Spanish ("Antitrampas").
- [ ] After a reboot, `cat /proc/cmdline` includes `lockdown=integrity iommu.passthrough=0 intel_iommu=on sysctl.kernel.kexec_load_disabled=1`, and `sudo medleyos-anticheat status` says "on".
- [ ] Turning the switch off shows the same dialog; "Restart Now" logs out and restarts, and the arguments are gone. `sudo medleyos-anticheat disable` in a terminal does the same. Turn them back on before the next checks.
- [ ] `cat /sys/kernel/security/lsm` includes `bpf`.
- [ ] `sudo medleyos-check-anticheat` runs and prints a result for each requirement. In a virtual machine, Secure Boot, TPM or IOMMU fail unless you enabled them for the VM: that is expected. Paste the output in your report.
- [ ] "Install Epic Games Launcher" in the menu downloads the launcher, "Epic Games Launcher" appears in the menu, and it opens.

## Identity

- [ ] `cat /etc/os-release` shows `NAME="MedleyOS"` and `PRETTY_NAME="MedleyOS (Fedora 45, KDE Plasma)"`.
- [ ] System Settings > About this System shows "MedleyOS" and the four-tile logo.
- [ ] The application menu button in the panel shows the logo.

## Theme (with a newly created user, before changing anything)

- [ ] Dark colors with a teal accent (selections, active buttons).
- [ ] A single floating panel at the bottom with: menu, Firefox, Dolphin, Steam, Bottles, Discover and Konsole pinned, system tray, clock and show desktop.
- [ ] The wallpaper is the hexagon mosaic.
- [ ] The lock screen (Meta+L) shows the same wallpaper.
- [ ] System Settings > Colors & Themes > Global Theme shows "MedleyOS" selected, with its preview.
- [ ] Create a second user (System Settings > Users), log in as that user and check that it gets the theme too.

If the theme is not applied, run this and attach the output to your report:

```bash
grep -r -i -E "LookAndFeelPackage|ColorScheme" /etc/xdg /usr/etc/xdg /usr/share/kde-settings 2>/dev/null
echo "$XDG_CONFIG_DIRS"
```

## Apps

- [ ] Within the first minutes, a notification says Flatpaks are being installed, and another one when they finish.
- [ ] Afterwards, Firefox, Steam, Bottles, Flatseal and ProtonPlus are in the menu. `flatpak list --app` lists them.
- [ ] Firefox opens a web page.
- [ ] Bottles opens and lets you create an "Application" bottle (nothing needs to be installed in it).
- [ ] Steam opens and signs in (in a virtual machine games are slow or do not start: that is expected).
- [ ] `waydroid --version` responds. It does not need to be initialized: that is phase 2.
- [ ] `distrobox --version` responds.
- [ ] Discover opens and shows apps from Flathub.

## On real hardware (after the virtual machine)

Use the edition that matches your graphics card, and follow the README sections "Firmware settings" and "Installing alongside other operating systems".

- [ ] If other systems are installed, save `efi-before.txt` as the README describes before installing.
- [ ] After installing, the `diff` of the other EFI partition shows no changes.
- [ ] The other operating systems still boot as before.
- [ ] MedleyOS boots from the firmware boot menu.
- [ ] Nvidia edition: on first boot, the MokManager screen appears and accepts the password `universalblue`.
- [ ] `sudo medleyos-anticheat enable` and a reboot, then `sudo medleyos-check-anticheat` passes every check. If "Only well-known MOKs" fails, attach the output before changing anything.
- [ ] An EAC Linux v2 game (for example Fortnite, from the Epic Games Launcher) starts a regular match. Tournaments are not supported on Linux.
- [ ] Nvidia edition: `nvidia-smi` shows the graphics card.
- [ ] A light Steam game with Proton starts and runs smoothly.
