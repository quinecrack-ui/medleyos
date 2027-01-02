# Testing checklist

The first sections are phase 1; [Phase 2](#phase-2) is at the end.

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
- [ ] "Update" asks for the password and shows a progress bar. During the update, changing to another page of System Settings is immediate. Coming back, or closing System Settings and opening the page again, shows it is still running, and at the end it offers to restart.
- [ ] When it finishes, a dialog offers "Restart Now" and "Restart Later". After restarting, "Look for Updates" says the system is up to date.
- [ ] Cancelling the password prompt installs nothing. Without a network connection, the page shows an error.
- [ ] After an update, "Installed Versions" lists the version in use and the previous one, each with its build date. On a new installation there is only one, and a text says that there is no previous version yet.
- [ ] "Use This Version" on the previous one explains what happens to the settings, asks for the password, and offers "Restart Now" and "Restart Later". After restarting, `sudo bootc status` shows the previous image as the booted one, and the page lists both versions.
- [ ] Before restarting, "Keep This Version" on the one in use undoes the choice. It also discards an installed update that is waiting for a restart.
- [ ] After two or more updates, the older versions are in the list too, as "Downloaded again if you choose it". Choosing one downloads it; after restarting, `rpm-ostree status` shows its digest and still the `latest` tag, and "Look for Updates" and "Update" go back to the newest version.
- [ ] Without a connection, choosing one of those shows an error and changes nothing.
- [ ] After going back, "Look for Updates" says that the newest version is already on the computer (if there is no newer one), and `systemctl --user start medleyos-update-notify.service` shows nothing. "Update" installs it again.
- [ ] Start the previous version from the boot menu (both versions must have this feature). An icon appears at the left of the clock. "Start the Newest One" needs no password and offers to restart; "Restart Later" removes the icon until the next login.
- [ ] With that icon in the panel, restart into the newest version. The panel is there after logging in, and the icon disappears by itself after a few seconds.
- [ ] In the same situation, "Keep the One in Use" asks for the password and removes the icon. After a restart, the older version starts without choosing it, and there is no icon.
- [ ] After "Use This Version" on the previous one and a restart, the icon appears. "Start the Newest One" asks for the password, and the newest one starts after the restart, without any icon.
- [ ] The page shows the number of the version in use, "MedleyOS v2.20", and each version in the list has its own. It matches the boot menu, `medleyos-update versions` and the newest `v*` tag of the repository.
- [ ] With the system language set to Spanish, the page is in Spanish.

## Boot time

Measure on the second boot of a version, because the first one does more work.

- [ ] `systemd-analyze blame | head` lists neither `system-flatpak-setup.service` nor `fedora-atomic-desktop-appstream-cache-refresh.service`, and there is no notification about installing Flatpaks.
- [ ] On the first boot after an update, `journalctl -b -u ldconfig` says that the list of libraries was copied from the image, and the service takes about a second.
- [ ] With Easy Anti-Cheat installed (`systemd-sysext status` lists `easyanticheat_eos`), `ldconfig` runs on the first boot of a version, and on the second one the journal says that nothing has changed. The game still starts.
- [ ] After removing Flatseal (`flatpak uninstall com.github.tchx84.Flatseal`) and restarting, it is installed again.
- [ ] `systemctl is-active waydroid-container` prints `inactive`. With Android set up, opening an Android app after a restart works, also on a system where Android was set up before this change.
- [ ] After 20 minutes, `systemctl status flatpak-system-update.service` shows that it ran without errors.
- [ ] Nvidia edition: the MedleyOS logo appears while the system starts, and the desktop works as before.

## Anti-cheat

- [ ] On a fresh install, `cat /proc/cmdline` does not include `lockdown=integrity`, and `sudo medleyos-anticheat status` says "off".
- [ ] System Settings > MedleyOS shows "Anti-Cheat", and searching "Anti-Cheat" in the app menu finds it. The switch is gray.
- [ ] Turning the switch on asks for the password, the switch turns teal, and a "Restart Required" dialog offers "Restart Now" and "Restart Later". "Restart Later" closes it and leaves a reminder at the top of the page. In a virtual machine with the Nvidia edition and Secure Boot off, the switch is disabled and a warning explains why: that is expected.
- [ ] Cancelling the password prompt puts the switch back where it was.
- [ ] With the system language set to Spanish, the page is in Spanish ("Antitrampas").
- [ ] After a reboot, `cat /proc/cmdline` includes `lockdown=integrity iommu.passthrough=0 intel_iommu=on sysctl.kernel.kexec_load_disabled=1`, and `sudo medleyos-anticheat status` says "on".
- [ ] Turning the switch off shows the same dialog; "Restart Now" logs out and restarts, and the arguments are gone. `sudo medleyos-anticheat disable` in a terminal does the same. Turn them back on before the next checks.
- [ ] `cat /sys/kernel/security/lsm` includes `bpf`.
- [ ] `sudo medleyos-check-anticheat` runs and prints a result for each requirement. In a virtual machine, Secure Boot, TPM or IOMMU fail unless you enabled them for the VM: that is expected. Paste the output in your report.
- [ ] "Install Epic Games Launcher" in the menu downloads the launcher, "Epic Games Launcher" appears in the menu with its own icon, and it opens. The icon is the same in the dock before opening it, while it is open and after closing it. With a launcher installed before, the icon changes after the first login.

## Identity

- [ ] `cat /etc/os-release` shows `NAME="MedleyOS"` and `PRETTY_NAME="MedleyOS"`.
- [ ] The newest entry of the boot menu starts with "MedleyOS", without "(Fedora 45, KDE Plasma)".
- [ ] With two versions installed and after one normal restart, the older one has "(Previous version)" in the boot menu, or "(Versión anterior)" if the system is in Spanish, and the newest has no label. `journalctl -b -1 -u medleyos-boot-labels` shows no error.
- [ ] Choose the older version in MedleyOS Updates and restart: it is now `ostree:0` and still has the label. Both entries start.
- [ ] System Settings > About this System shows "MedleyOS" and the four-tile logo.
- [ ] The application menu button in the panel shows the four-tile logo, not a hot dog, also for a user created before the update.

## Theme (with a newly created user, before changing anything)

- [ ] Dark colors with a teal accent (selections, active buttons).
- [ ] A bar at the top with the logo, the name of the app in use, the system tray and the clock with the date. The name changes with the window, and is "Desktop" without any.
- [ ] A dock at the bottom, in the middle, with: menu, Firefox, Dolphin, Steam, Bottles, Discover, Konsole and System Settings. It grows when other apps open.
- [ ] Close, minimize and maximize are at the left of each window, with the shape of tiles: white, teal and amber. Their symbols appear with the pointer on them, and they are gray in the windows that are not in use. GTK apps, such as Firefox, keep working buttons.
- [ ] The menu of the dock and the Meta key open a window with three areas. Typing searches, Enter opens the first result, and the arrows move between areas. A right click adds and takes out favorites, pins to the dock and uninstalls.
- [ ] The buttons at the bottom of the menu lock, log out, suspend, restart and shut down.
- [ ] With a Windows and an Android program installed, each one is in its area, and its icon in the dock has a blue or an amber tile, closed (if pinned) and open.
- [ ] The menu fits on a small screen (1366x768) and with a scale of 150 %.
- [ ] Folders, KDE's apps, the system tray and the MedleyOS pages of System Settings have the MedleyOS icons.
- [ ] The wallpaper has large rounded tiles.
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
- [ ] `waydroid --version` responds. Setting it up is in the Phase 2 section.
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

# Phase 2

`.github/workflows/checks.yml` already checks the logic of the commands. These checks are what it cannot see.

## Phase 2 in a virtual machine

Start with "Assistant", with a newly created user: it is what every user sees first, and the other sections depend on it.

### Assistant

- [ ] At the first login of a new user, "MedleyOS Assistant" opens by itself. The desktop behind it is complete (panel, wallpaper). The Welcome Center of Plasma does not open.
- [ ] "Skip Everything" closes it. After logging out and in again, it does not open.
- [ ] "MedleyOS Assistant" is in the application menu and opens it again. Opening it twice brings the same window to the front.
- [ ] With "Next" you can reach the last step without choosing anything. Afterwards, `systemctl is-enabled docker.socket` prints `disabled`, `rpm-ostree kargs` has no `lockdown=integrity`, and `medleyos-android status` says Android is not set up.
- [ ] With the system language set to Spanish, everything is in Spanish, including the password prompts.
- [ ] Without a network connection it opens the same, and the Android and WinBoat downloads show an error and "Try Again".

### Look

- [ ] "Light" changes the colors and icons at once, in open windows too. Text is readable in Dolphin, System Settings and the panel. "Dark" goes back. The wallpaper does not change.
- [ ] With the Mosaic desktop the step only asks for the colors. With another layout, "Top" moves the panel to the top and "Bottom" moves it back, with the same widgets.
- [ ] With the light colors, the four tiles of the logo can be seen in the bar and in the dock.
- [ ] After logging out and in, the choice is kept.
- [ ] System Settings > Global Theme shows "MedleyOS" and "MedleyOS Light".

### Android

- [ ] "Download and Set Up" asks for the password and shows the progress of two downloads. You can go to other steps meanwhile, and closing the window asks first.
- [ ] Without a network connection, the error talks about the connection. Disconnecting the network halfway ends in an error. "Try Again" with the network back finishes the setup.
- [ ] When it finishes, Waydroid opens from the application menu (slow in a virtual machine), shows the Android home screen without crash notifications, and Android has an internet connection. If it does not, note whether Docker was on, and attach `sudo firewall-cmd --get-zone-of-interface=waydroid0`.
- [ ] An Android app opened from the application menu has its own window, which can be moved and resized, and its own icon in the panel.
- [ ] Two Android apps that are not maximized are on the screen at the same time.
- [ ] With notifications of Android on the desktop, `waydroid session stop` removes them. When an Android app is opened again, also after a restart, the old ones do not come back, and new ones are shown.
- [ ] `sudo medleyos-android setup --google` changes to the version with Google Apps.
- [ ] An app that is only for 64-bit ARM (for example VLC's `arm64-v8a` APK) is rejected. After turning on the switch in System Settings > Android Apps, with an Android app open, Android starts, the app installs and opens, and the apps installed before still work.
- [ ] After turning it off, Android starts and the other apps still work. Closing the password prompt leaves the switch as it was. Without Android set up, the page offers to open the assistant.

### WinBoat

A virtual machine needs nested virtualization for this. Without it, "Processor virtualization" fails: that is expected, and only the first two checks can be done.

- [ ] "Turn On Docker" asks for the password, and the step says that a restart is needed. After it, `docker ps` works without `sudo` and `medleyos-winboat status` says "yes" to Docker and its permission.
- [ ] "Download WinBoat" shows the progress. WinBoat appears in the menu, with its icon, and opens. Its requirements page shows everything in green except what the virtual machine lacks.
- [ ] "Turn Off Docker", and after a restart `systemctl is-active docker.socket docker.service` prints `inactive` twice.

### Easy Anti-Cheat

- [ ] "Yes, Turn On the Support" asks for the password and offers a restart. After it, the assistant opens by itself on the check page, only once.
- [ ] "Check This Computer" lists every requirement in plain language, the ones that fail first, and says how to fix each one. In a virtual machine, Secure Boot, TPM and IOMMU can fail: that is expected.
- [ ] On the Nvidia edition with Secure Boot off, the step explains why it cannot be turned on and there is no button.
- [ ] The results match those of `sudo medleyos-check-anticheat`.

### Games that do not work

- [ ] Without Steam games, the page says so. `medleyos-games` in a terminal says the same.
- [ ] With an installed Steam game that is in the list as not working (Destiny 2 is free; starting its download is enough), the page shows it with the reason.
- [ ] In a virtual machine without Windows, "Restart into Windows" is not shown, and `medleyos-windows status` says there is no entry.

### Update notice

- [ ] `systemctl --user list-timers medleyos-update-notify.timer` shows the next run.
- [ ] With an older image booted that is not the previous version of the newest one (for example, from an older ISO), `systemctl --user start medleyos-update-notify.service` shows a notification. Its button opens MedleyOS Updates, and nothing is downloaded: `rpm-ostree status` does not change.
- [ ] Starting the service again shows nothing: there is at most one notice every three days. Deleting `~/.local/state/medleyos/last-update-notice` allows another one.

### Text to speech

- [ ] After logging in, `systemctl --user is-active speech-dispatcher.socket speech-dispatcher.service` prints `active` and `inactive`.
- [ ] Firefox does not say that Speech Dispatcher cannot be opened. In a long article, its reader view (F9) reads aloud with the headphones button. A few seconds after closing Firefox, the service is `inactive` again.

### Wallpaper Engine plugin

- [ ] Right click on the desktop > Desktop and Wallpaper > Wallpaper type lists "Wallpaper Engine for Kde". Choosing it does not close the panel or the desktop. Without Wallpaper Engine there is nothing to play; go back to "Image".
- [ ] Without Steam, `systemctl --user status medleyos-wallpaper-engine-sync` says that the condition was not met.
- [ ] With the normal wallpaper of MedleyOS, install Wallpaper Engine (paid, on Steam) and open it, without changing any setting. Choose a video wallpaper, a scene wallpaper and another video, one after the other. The desktop changes each time.
- [ ] Choose a normal image in the settings of Plasma: the desktop shows it, also after a restart. Choose a different wallpaper in Wallpaper Engine: the desktop changes to it. The wallpaper type is "Image" all the time.
- [ ] Choose the image "Wallpaper Engine" in the settings of Plasma: the last wallpaper of that program comes back. Choosing an image and then Cancel leaves the desktop as it was.
- [ ] `journalctl --user -b | grep 'ordering cycle'` prints nothing.
- [ ] In Steam, Properties > Installed Files > Verify restores the page. A few seconds later, `medleyos-wallpaper-engine status` says that the window saves the wallpaper.
- [ ] Choose a wallpaper with the type "Wallpaper Engine for Kde" too, and then another one in Wallpaper Engine: the type goes back to "Image". Scene wallpapers can stay black in a virtual machine.
- [ ] `medleyos-wallpaper-engine disable` leaves `ui/dist/index.html` without the `medleyos-selection.js` line, and the desktop no longer changes.

### Remote access

In a virtual machine use `medleyos-remote on` with a real Tailscale account, or try it on a computer you can reach.

- [ ] In a new installation, `medleyos-remote status` says it is off, and `systemctl is-enabled sshd tailscaled` prints `disabled` twice.
- [ ] `sudo medleyos-remote on` prints a link the first time and the address at the end. From another device in the same Tailscale account, the remote desktop and SSH work. From the home network address, neither answers.
- [ ] After a restart, without touching the computer, the remote desktop connects and shows the lock screen; the password unlocks it.
- [ ] After an update, a window asks whether the new version works. "Keep This Version" closes it, and the next restart stays in the new version.
- [ ] After another update, without answering, the computer restarts after 20 minutes into the version it had.
- [ ] After another update, cutting the power while it starts brings back the version it had.
- [ ] `sudo medleyos-remote off` brings back the login screen, sleep and the disabled services.

## Phase 2 on a real computer

These need specific hardware or programs. Do them after the virtual machine.

### With an Nvidia graphics card

- [ ] Without other graphics, the Android step warns that it will be slow, and after the setup Waydroid opens and draws correctly. `grep swiftshader /var/lib/waydroid/waydroid.cfg` finds a line.
- [ ] With integrated AMD or Intel graphics turned on as well, there is no warning, and `medleyos-android status --machine` prints `rendering=hardware`.
- [ ] Video, web and scene wallpapers from Wallpaper Engine play (see below).

### With Windows installed

Save the checksums of the Windows EFI partition first, as in the README section "Installing alongside other operating systems".

- [ ] The step "Games that do not work on Linux" shows "Restart into Windows". It asks for the password and restarts into Windows.
- [ ] Restarting from Windows comes back to the usual system.
- [ ] `sudo medleyos-windows next` followed by `sudo medleyos-windows cancel` leaves the next restart as it was.
- [ ] The checksums of the EFI partition have not changed.

### With WinBoat and a Windows license

- [ ] WinBoat installs Windows and opens a Windows program in its own window.
- [ ] With Docker on, Waydroid still has an internet connection.

### With Fortnite

- [ ] After "Yes, Turn On the Support" and the restart, every requirement passes, and the page offers to install the Epic Games Launcher.
- [ ] Fortnite starts a regular match.

### With a game controller

With "Allow using as pointer and keyboard" off in System Settings > Game Controller, which is the default, and the screen set to turn off after 1 minute in Power Management:

- [ ] With the controller connected, `systemctl --user list-units 'medleyos-controller-activity@*'` shows it running, also when it was connected before logging in. After disconnecting it, the list is empty.
- [ ] Play for 5 minutes using only the controller. The screen stays on.
- [ ] Leave the controller connected and untouched. The screen turns off after about 2 minutes: the minute of the command, and then Plasma's.

### With Wallpaper Engine (paid, on Steam)

- [ ] After subscribing to one video, one web and one scene wallpaper in the Workshop, the three appear in the Plasma wallpaper settings without choosing a folder, and play.
- [ ] A scene wallpaper with particles appears within a few seconds, also the first time, and the particles are visible. `journalctl --user -b | grep SOFTBLEND` prints nothing.
- [ ] With a scene wallpaper chosen, restart. Until it appears, the desktop is black, without icons stretched over the screen.
- [ ] After locking and unlocking the screen, and after a restart, the wallpaper is still there and Plasma has not crashed.

# Phase 3

What the launcher and the settings pages need checking. Use free programs downloaded from their official web sites, for example: a portable `.exe` ([PuTTY](https://www.chiark.greenend.org.uk/~sgtatham/putty/), the file `putty.exe`), an installer ([Notepad++](https://notepad-plus-plus.org)), an `.msi` ([7-Zip](https://www.7-zip.org)), an `.apk` ([F-Droid](https://f-droid.org)), a `.deb` and an `.rpm` ([VSCodium](https://vscodium.com)) and an AppImage ([Krita](https://krita.org)).

## Phase 3 in a virtual machine

### Opening files

With a new user, and double clicking each file in Dolphin:

- [ ] Nothing is asked, neither by Dolphin nor by the launcher.
- [ ] While the bottle, Android or a container is prepared for the first time, the notifications show it. The second file of the same kind opens without that wait.
- [ ] Portable `.exe`: it opens, and leaves nothing in the application menu.
- [ ] Installer `.exe`: after its window, a notification says that it is installed, and the program is once in the application menu, with its icon. The entry opens the program, not the installer.
- [ ] `.msi`: it is installed and the program opens. The same file again opens the program, without installing it again.
- [ ] `.deb` and `.rpm`: the program opens, and it is in the application menu. After closing it, `podman ps` shows no container running.
- [ ] `.apk` without having used the assistant: Android is downloaded without asking for a password, and the app opens.
- [ ] `.apk` that is only for ARM, with the translator off: the notification says so, and its button opens the Android Apps page.
- [ ] AppImage without permission to run: it opens.
- [ ] `.flatpakref` from Flathub: it is installed and opens, without a password.
- [ ] A file cut in half, and a text file renamed to `.exe`: a notification says that it is damaged.
- [ ] A program renamed to `invoice.pdf.exe`: a window asks before running it. Cancel does not run it.
- [ ] From Firefox, "Open file" in the list of downloads does the same as Dolphin, without a window to choose the app. Also with a file that several apps can open, such as an image.
- [ ] A `.deb` with thousands of files, such as VSCodium, opens after installing it, and its icon is in the application menu.
- [ ] While a `.deb` or `.rpm` is installed, the notification shows a percentage.

### Application menu

- [ ] The sections Linux, Windows and Android have what was installed from files, and "Lost & Found" and "Waydroid" are gone.
- [ ] After updating from v3.0, the programs installed before are in those sections too, after logging in.

### Uninstalling

- [ ] Right click on an app in the application menu > Uninstall. After confirming, the entry disappears.
- [ ] In System Settings > Installed Apps, "Uninstall" does the same for each kind of app.
- [ ] After uninstalling the last Windows program, "Free the Space" appears and deletes the bottle. The next `.exe` creates it again.

### Right click on a file

- [ ] "Open With" > "Other Application": a click selects an app and does not open it. "Open" opens it once: the next double click uses the previous default. "Set as Default and Open" changes the default, also for Firefox.
- [ ] On an `.exe`, "Open With" has Bottles and WinBoat. Bottles asks for the bottle. Without WinBoat, or before installing its Windows, a notification says what is missing and its button opens the place to do it.
- [ ] On an `.rpm`, "Install on the System" warns of the restart, of the updates and of kernel modules. Cancel changes nothing.
- [ ] After accepting and restarting, the package is there, `medleyos-update check` and `medleyos-update install` work, and Installed Apps can remove it.

### Settings

- [ ] System Settings has four groups at the top, MedleyOS, Apps, Games and Security, with twelve pages, also in Spanish. The first-boot assistant still works.
- [ ] Android Apps: turning Google Apps on or off shows a warning first. Cancel leaves the switch as it was.
- [ ] With an app open that has data, turn Google Apps on. When it ends, the app is still in the menu, opens with its data, and the Play Store is there. The same when turning them off, now without the Play Store.
- [ ] Android Apps > "Download Again" downloads Android again and keeps the apps.
- [ ] Changing the Anti-Cheat switch and going to another page before it ends does not freeze System Settings.
- [ ] Windows Programs: turning Docker on shows the same warning as the assistant and offers a restart.
- [ ] Look and Bars, with a user who had MedleyOS before Mosaic: after the update the panels are the same as before. "Use Mosaic" changes them, with the pinned apps in the dock, and a wallpaper that the user chose stays. "Go Back to the Previous Desktop" brings back the same panels, widgets and wallpaper, with the window buttons at the right.
- [ ] The same with two monitors and with a wallpaper of Wallpaper Engine, which has to stay when changing to Mosaic and when going back.
- [ ] Look and Bars > "Top bar": Translucent and Transparent let the wallpaper be seen, without blur, and the choice is still there after signing in again.
- [ ] With Mosaic, close and open Firefox, another browser made from it, a GTK 3 app and a GTK 4 one (Bottles): their window buttons are those of Mosaic, gray while another window is in use and with a symbol under the pointer. With "Go Back to the Previous Desktop", or with the switch in Look and Bars off, they have their own again.
- [ ] The first time that a browser is opened it has its own buttons, and the second time those of Mosaic, without signing out.
- [ ] Every page of MedleyOS, in a small window and in a maximized one: nothing touches the edges, no text is cut, and pressing a switch or its row changes it once.
- [ ] The pages of KDE have the same cards and margins as those of MedleyOS: one with a form (Notifications), one with a list (Virtual Desktops), one with a grid (Icons) and one with a form and a list (Keyboard), in a small window and in a maximized one. Changing an option and "Apply" work as before.
- [ ] Other KDE apps with forms, such as Discover or Spectacle, look as before, also when they are opened from System Settings.
- [ ] Summary: each switch agrees with the page of the feature, and selecting a name opens that page. Turning on Easy Anti-Cheat and turning off the copies ask first; Cancel leaves the switch as it was.
- [ ] Look and Bars: change the background and the visibility of the bar and the dock, and the size of the dock, there and in Plasma's editor. Going to the previous desktop and back to Mosaic keeps them, and so does a restart. The previous desktop also keeps the changes made to its panels.
- [ ] Look and Bars: turning off the switch of the menu puts the one of Plasma in the same place of the dock, with the same pinned apps, and turning it on brings back the other. A user who had the first Mosaic, with the menu of Plasma, can turn it on too, and also gets the window buttons with the shape of tiles.
- [ ] Remote Access: turning it on asks for the password and shows the button to sign in to Tailscale, and at the end the address. Turning it off brings back the login screen and sleep.
- [ ] Wallpaper Engine: the switch agrees with `medleyos-wallpaper-engine status`.
- [ ] Closing the password window leaves every switch as it was.

### App icons

- [ ] App Icons opens from the application menu and from System Settings, and lists the apps of Linux, Windows and Android.
- [ ] "Generate Icons" shows three; the chosen one appears in the page, the menu, the panel and the title of the window without logging out.
- [ ] With 6, 9 or 12 in the list next to "Generate Icons", that many different icons appear, and the first three are the usual ones.
- [ ] "Design My Own" shows an icon that changes with the color, the size of the logo, the shadow and the relief. "Use This Icon" puts that same one in the menu and the dock.
- [ ] With chosen icons on, the small icons of buttons and menus are seen well with dark and light colors, also in a selected row.
- [ ] "Search the Internet" finds the logo of Firefox, Steam and VLC. Without a connection, it says so.
- [ ] "Generate for All" changes all the apps. The switch goes back to the original icons and shows the chosen ones again.
- [ ] After starting Android again, its apps keep the chosen icons.
- [ ] Changing between dark and light colors keeps the chosen icons and changes the rest.
- [ ] An app uninstalled afterwards leaves no entry in the menu.
- [ ] In a Plasma session, Discover, opened from the menu, the dock and the notice of updates, shows its categories and the apps with their original icons, also those with a chosen icon and with light colors. The menu and the dock do not change.

### Virus protection

- [ ] The assistant and System Settings > Virus Protection show the three options off, and `systemctl is-enabled medleyos-protection-copy.timer` says `disabled`.
- [ ] An `.exe` directly in the home folder opens.
- [ ] With "Isolate Windows programs" on, Notepad++ cannot save in Documents, shows the folder "Windows" as drive W:, and saves there. The programs installed before still open. With it off, it can save in Documents again.
- [ ] "Open List" shows all the Windows programs: the four of PuTTY, which change together, and one installed from Bottles in another bottle. Taken out, the one of Bottles opens from the menu with drive H:, and its old entry is hidden. Isolated again, the old entry comes back.
- [ ] A program that is not isolated shows Documents and Downloads in drive H:. An isolated one has no drive H:.
- [ ] With the isolation on, turning off the one of 7-Zip in the list lets it open and save files in Documents, with its settings. Another program still cannot. Turning it on again, uninstalling 7-Zip and installing it again work.
- [ ] Turning on the antivirus downloads the signatures without a password, and "Scan for Viruses" appears with a right click in Dolphin. Turning it off removes both.
- [ ] Scanning the [EICAR test file](https://www.eicar.org/download-anti-malware-testfile/), which is harmless, shows a notification whose button opens the page. Quarantine, Restore, Ignore and Delete work.
- [ ] Scanning a clean folder shows the progress and says how many files it scanned.
- [ ] `systemctl --user list-timers` shows the times chosen in the page. At the time of the daily scan nothing is shown if there are no viruses, and with `clamscan` `ps aux | grep clam` shows nothing after it.
- [ ] After choosing "Scan at once (clamd)", the page says that it is loading and then stops saying it, and scanning a small file takes less than a second. `systemctl --user status medleyos-antivirus-clamd.service` shows about 1 GB of memory. It works again two minutes after a restart. Choosing "Save memory (clamscan)" or turning off the antivirus stops it.
- [ ] While the daily scan runs, a game and the desktop stay smooth, also with a hard disk.
- [ ] Turning on the copies asks for the password and makes the first one. "Open" shows the home folder of that moment, and a file dragged from there can be edited.
- [ ] Changing the frequency, the duration and the free space asks for the password, and `systemctl list-timers medleyos-protection-copy.timer` shows the new time. Deleting one copy removes only that one.
- [ ] Turning off the copies asks first, and Cancel leaves the switch on. After accepting, `/var/home/.medleyos-copies` does not exist.
- [ ] The options stay as they were after an update.

## Phase 3 on a real computer

- [ ] A program that uses the graphics card opens and draws well from an `.exe`, a `.deb` and an `.rpm`, with Nvidia and with AMD or Intel.
- [ ] Sound works in those programs.
- [ ] Discord from the `.deb` of its page opens without saying that its installation is corrupt. With a container made by an earlier version, a notification says that it is being prepared the first time.
- [ ] Android keeps its internet connection with Docker on. Both change the network rules: open a web page in Android, turn Docker on in System Settings, restart, and open it again. Then in the other order: restart, open WinBoat first and Android afterwards.
- [ ] Games: the list matches the installed Steam games. "Restart into Windows" starts Windows once.
- [ ] After closing everything, `ps aux | grep -E 'wine|medleyos-open'` shows nothing, and the memory in use returns to what it was.

### With WinBoat and a Windows license

- [ ] Open With > WinBoat, with an `.exe` and an `.msi`, opens the program in a window of the desktop, with home folder sharing off in WinBoat, and also when WinBoat was closed or its Windows was stopped.
- [ ] Right after installing Windows, the first program may show a notification saying that Windows is still in the session of its installation. Its button restarts Windows and opens the file. It does not appear again.
- [ ] With a program of WinBoat open, opening another one shows both. The windows of the first disappear for a few seconds and come back.
- [ ] Drag the title of a program of WinBoat three times, and then its edges and corners: it moves and changes size each time, and nothing is drawn cut or repeated. Its menus open in their place.
- [ ] Close that program with Alt+F4 and open another file with WinBoat: only the new program appears.
- [ ] A program that fails in Wine: the notification has the "Open with WinBoat" button, and it works.

### With Fortnite

- [ ] After using the launcher with every kind of file, `sudo medleyos-check-anticheat` gives the same result as before, and Fortnite starts.

# Phase 4

The desktop bridge: Windows programs that draw on the desktop. `tests/bridge.py` already checks in GitHub Actions, with the Wine of Bottles, KWin and the desktop of Plasma, that a wallpaper, a bar and a widget go to their place, that the bar reserves its space and that everything is as before when they close. This list is for what a person has to see. Use only free programs from their official web sites.

Do it in this order, because each step needs the one before. The first file for Windows takes several minutes, because it prepares the bottle.

## Phase 4 in a virtual machine

### The test programs

- [ ] `medleyos-bridge status` says that it is on.
- [ ] `medleyos-bridge test wallpaper`: a teal background with a moving yellow square covers the wallpaper, below the top bar, the dock and the windows. After a minute the wallpaper from before is there again.
- [ ] While it is open, a right click on the desktop opens the menu of Plasma, and after clicking on the desktop the teal background is still there. If the wallpaper from before comes back, `qdbus6 org.kde.KWin /Scripting org.kde.kwin.Scripting.isScriptLoaded medleyos-bridge` has to say `true`.
- [ ] `medleyos-bridge test bar`: a bar goes just below the top bar, and a maximized window does not cover it. `medleyos-bridge test bar bottom` goes above the dock, or to the edge if the dock hides by itself. Also with `left` and `right`.
- [ ] `medleyos-bridge test widget`: a purple rectangle above the wallpaper and below the windows, and not in the dock. It is only in the virtual desktop where it was opened.
- [ ] The three at the same time, each from its own terminal. The bar and the widget are seen above the wallpaper.
- [ ] With a widget or Rainmeter open, stop a `medleyos-bridge test bar` with Ctrl+C and open it again: the bar goes to its place.
- [ ] A minute after closing everything, `ps aux | grep -E 'wine|x11.py' | grep -v grep` shows nothing.

### Rainmeter 4.5

- [ ] Its installer opens with a double click, and Rainmeter is in the application menu afterwards. (Version 5 closes by itself: see [roadmap.md](roadmap.md).)
- [ ] The welcome skin, with its text, is in the middle of the screen. The other three of the first start (clock, disks, system) are not seen, because Wine does not draw their background image.
- [ ] Other windows can cover the skin. Right click on it > Settings > Position > On desktop: now it is below all the windows and above the wallpaper, and stays there after clicking on it and on other windows.
- [ ] Load another skin without images, such as one of only text, from Manage.
- [ ] A skin can be moved with the mouse, and its right click menu opens.
- [ ] The space around the text of a skin is transparent.
- [ ] With the position "Stay topmost" it is above the windows.

### Lively Wallpaper

- [ ] The installer from its GitHub page opens and ends. It needs .NET 9 (Desktop Runtime, x64), also from its official web site.
- [ ] Lively opens and its icon is in the system tray. Its window closes by itself: this is known, see [roadmap.md](roadmap.md). When a new Wine fixes it, go on with the next ones.
- [ ] A video wallpaper is seen on the desktop. Then a web one, which needs WebView2.
- [ ] Closing it brings back the wallpaper from before.

### Settings and isolation

- [ ] System Settings > Windows Programs and Summary have the switch, and both show the same state. With it off, `medleyos-bridge test widget` still works (it always uses the bridge), but Rainmeter opens as a normal program.
- [ ] With "Isolate Windows Programs" on, Rainmeter works the same, and does not see Documents.
- [ ] A normal program, such as Notepad++, opens as before.

## Phase 4 on a real computer

- [ ] The list above, with Nvidia and with AMD or Intel.
- [ ] With Wallpaper Engine: a wallpaper of it is on the desktop, `medleyos-bridge test wallpaper` covers it, and afterwards it is there again and moving.
- [ ] With two screens: the wallpaper covers both. A bar goes to the main one and only reserves space there. Unplug and plug the second screen while they are open.
- [ ] With the screen scaled (125 % or 150 %): a bar is next to the top bar, without a gap or an overlap.
- [ ] A game in full screen covers the bars and the widgets.
- [ ] The processor and memory that Rainmeter uses, with the skins of the first start, in System Monitor.

## If something of the bridge fails

Wine writes more when `WINEDEBUG` has the channels that matter. Bottles does not pass on that variable from the terminal, so set it in the bottle, open the program from the terminal with everything in a file, and leave the bottle as it was:

```bash
flatpak run --command=bottles-cli com.usebottles.bottles edit -b MedleyOS --env-var WINEDEBUG=+appbar,+win,+x11drv
medleyos-bridge test bar > ~/bridge.txt 2>&1
flatpak run --command=bottles-cli com.usebottles.bottles edit -b MedleyOS --env-var WINEDEBUG=fixme-all
```

Close all the Windows programs before, because those that are open keep the old value. The last command matters: with these channels every Windows program is much slower.

For an installed program, take its number from `medleyos-open list --machine` and use `medleyos-open run NAME 0` in the same way. What it prints is also in `~/.local/state/medleyos/open.log`.

| Channel | What it shows |
| --- | --- |
| `+appbar` | The messages of docked bars |
| `+win` | Windows that are made, moved, shown and changed of order. Large |
| `+x11drv` | What Wine asks X11 for: which windows it lets KWin manage and their states. Large |
| `+event` | The X11 events that arrive |
| `+explorer` | The Explorer of Wine |
| `+loaddll` | The libraries a program loads, useful when it closes at the start |

Then, with the window open:

- `xprop` and a click on the window: `_NET_WM_WINDOW_TYPE` has to be `DESKTOP` for a wallpaper and `DOCK` for a bar. A widget has `_NET_WM_STATE_BELOW`.
- `xprop -root _NET_WORKAREA`: the space that KWin leaves to the windows, without panels and bars.
- `qdbus6 org.kde.KWin /KWin org.kde.KWin.queryWindowInfo` and a click: the type and the layer that KWin gives to the window.
- `MEDLEYOS_BRIDGE=0` before the command opens a program without the bridge, and `MEDLEYOS_BRIDGE=1` with it, whatever it is.
