# Decisions

Each decision has its date, its reason and what to change to undo it. Within each section, the most recent decisions come last.

## Name and identity

### Name: MedleyOS (2026-12-19)

Chosen by the project maintainer. The repository and the images use `medleyos` in lowercase; the README tagline is "NotSoAmbitiOS". A medley is a mix of different pieces, and the logo and wallpaper (colored tiles in a mosaic) come from that idea.

Where the name appears, in case it changes: `name` in both recipes, the `NAME`, `PRETTY_NAME`, `VARIANT_ID` and `DEFAULT_HOSTNAME` properties in `recipes/common/system.yml`, the theme id (`org.medleyos.desktop`, its folder and `metadata.json`), the `MedleyOSDark` color scheme, the wallpaper folder and the logo (`medleyos-logo`). `grep -ri medley` finds them all.

### `ID` in os-release stays `fedora` (2026-12-19)

Only the visible name changes. The documentation of BlueBuild's `os-release` module warns that changing `ID` breaks installing from COPR, and tools such as Distrobox and the installer read that field.

### Logo (2026-12-19)

Four rounded squares rotated 45 degrees, like four tiles: teal, blue, amber and white. It is a hand-written SVG in `files/system/usr/share/icons/hicolor/scalable/apps/medleyos-logo.svg`. It is used in the application menu, in System Settings > About this System (through `LOGO=medleyos-logo` in os-release) and in the boot splash.

### The `start-here` icon is the MedleyOS logo (2026-12-29)

The base image has Fedora's `generic-logos` package, whose `start-here` icon is a hot dog. The MedleyOS panel asks for `medleyos-logo`, but Fedora's themes set the menu button to `start-here`, and each user keeps the icon that was saved when their panel was created. `files/system/usr/share/icons/hicolor/scalable/apps/start-here.svg` replaces the hot dog with a copy of `medleyos-logo.svg`, so those panels show the logo after the update without changing any user's settings. If the logo changes, change both files. To undo it, delete `start-here.svg`.

### `PRETTY_NAME` is only "MedleyOS" (2026-12-28)

It was "MedleyOS (Fedora 45, KDE Plasma)", and OSTree uses `PRETTY_NAME` as the title of the boot menu entries, so the menu showed all of it. The Fedora release is still in `VERSION_ID` and the desktop in `VARIANT`. OSTree adds `(ostree:0)`, `(ostree:1)` after the name to tell the installed versions apart. Each entry takes the name from its own version of the system, so after the update that brings this change the previous version keeps the long name until another update replaces it. Since 2026-12-29 it also has the version number. To undo it, change `PRETTY_NAME` in `recipes/common/system.yml`.

### Version numbers (2026-12-29)

The maintainer asked for version numbers and chose the rule. The first number is the phase in the [roadmap](roadmap.md) and the second one goes up with every update: v2.22, v2.23, and v3.0 when phase 3 is published. From phase 4 on, the first number goes up every ten updates: v4.9 is followed by v5.0. An update is any build of `main` that publishes at least one edition, including the daily ones.

- `tools/next_version.py` calculates the number and `build.yml` runs it once for both editions. The published numbers are the `v*` tags of the repository, which the last job of the workflow creates. A build that publishes nothing uses up no number. If only one edition fails, the other skips that number, and running the failed job again gives it the same number.
- To start a phase, change the number in `recipes/phase` in the same pull request. From phase 4 on, the file does not matter. It is 4 since 2026-12-31, so the first version with the desktop bridge is v4.0.
- `set-version.sh` writes the number to `/usr/lib/os-release` as `MEDLEYOS_VERSION` and in `PRETTY_NAME`, so OSTree puts "MedleyOS v2.20" in the boot menu. The image also has the label `org.medleyos.version`, for reading the number of an update without downloading it. The image tags do not change.
- Images from pull requests and other branches are called, for example, v2.20-test. They use up no number.
- The images published before this have no number inside and cannot be changed without breaking their signature. `old-versions.json` gives them one by the time of their build, following the same rule: v1.0 to v1.14 until phase 2 was merged on 2026-12-24, and v2.0 from then on. The page and the boot menu use that list. It does not grow any more, except for the four versions of the last point.
- `/ostree` can be private to root (`ostree admin init-fs --epoch 2`), and then the page cannot read the number of the other versions in their files. It reads the one in use from `/usr/lib/os-release` and the others from `/var/lib/medleyos/versions.json`, where `medleyos-update` saves them as root with each update.
- From v2.22 to v3.1, `MEDLEYOS_VERSION` is at the end of the line of `OSTREE_VERSION`, because the file of the base image does not end with a line break. The page showed the build date of those versions. `versions.py` accepts both forms, since those images do not change. They are also in `old-versions.json`, so that they have a number when their files cannot be read. While one of them is running, the icon next to the clock shows dates, because the command is the one of that image.
- The tag of the ISO releases keeps its name (`iso-DATE-RUN`), because the list of changes depends on it. Only their title has the number.

### The boot menu marks the older versions (2026-12-28)

OSTree gives every version the same name and only the number changes, and the numbers swap when the user goes back. `medleyos-boot-labels` adds "(Previous version)" to every version whose image was built before the newest one on the computer, so the label stays with the older version whichever number it has. The language is that of `/etc/locale.conf`: Spanish or, for any other, English. New languages go in `LABELS`.

OSTree has no option for this, so the command edits the title in the files OSTree writes in `/boot/loader/entries`. `medleyos-boot-labels.service` runs it at the end of the shutdown, because that is when OSTree writes the entries of an update, and because `/boot` is unmounted right after, which leaves the change complete on the disk for GRUB. It changes only the title line, replaces each file in one step, and leaves the menu as it was if it cannot read something. On installed systems `/boot` can be mounted read-only; as OSTree does, the command makes it writable only in its own mount namespace, so the rest of the system never sees it writable. If the computer loses power instead of shutting down, the labels are corrected at the next normal shutdown.

The version in use when the computer shuts down is the one that writes the labels, so a version older than this change does not. To undo it, remove the command, the unit, and its lines in `configure-services.sh`, the preset and `checks.yml`.

## Base image

### `ghcr.io/ublue-os/kinoite-main`, Fedora 45 (2026-12-19)

It is the Universal Blue image with KDE Plasma that the BlueBuild template recommends. On 2026-12-19 it publishes the tags `43`, `44`, `45` and `latest`. Fedora 45 ships Plasma 6.8, the first Wayland-only release, which is what we wanted.

`image-version: 45` is pinned instead of `latest` so that moving to Fedora 46 is a deliberate change, tested in a virtual machine, and not something that arrives with the daily build.

Rejected: Aurora (`ghcr.io/ublue-os/aurora`). It is Universal Blue's finished KDE distribution, with its own branding, apps and settings. Starting from it would mean removing much of what it ships.

Note: since 2026-12-14, `kinoite-main` is built on top of the Fedora Remix preview images and no longer ships Firefox or the Fedora wallpapers (stated in the README of [ublue-os/main](https://github.com/ublue-os/main)). If that breaks something, the way out is to pin an older dated tag.

### Nvidia edition with the `akmods` module (2026-12-19)

Universal Blue stopped publishing `kinoite-nvidia` on 2026-11-07. Its recommendation is to start from `kinoite-main` and add the driver with its installer from [ublue-os/akmods](https://github.com/ublue-os/akmods). BlueBuild's `akmods` module does exactly that with `nvidia-driver: nvidia-open`. The image it pulls from, `ghcr.io/ublue-os/akmods-nvidia-open:main-45`, exists.

`nvidia-open` (open kernel modules) is chosen because Nvidia recommends it from the RTX 20 series on, and it is the only driver that supports the RTX 50 series. It supports GeForce RTX 20 series and newer, and GTX 16 series. Older cards do not work with this edition.

Both recipes share everything else through `recipes/common/`. Separating the shared modules keeps the two editions from drifting apart.

Rejected: `ghcr.io/blue-build/base-images/fedora-kinoite-nvidia-open`, which already ships the driver. It works, but it is not from Universal Blue and signs the kernel modules with a different key.

### Mesa updated before the Nvidia driver (2026-12-26)

The Nvidia installer from Universal Blue adds the 32-bit Mesa packages in their newest version. On 2026-12-26 the base image was three days old and had Mesa 26.2.8, the repository had 26.3.3, and the Nvidia edition stopped building because files of the two versions conflict. `files/scripts/update-mesa.sh` updates the 64-bit packages first, so the build does not depend on how recent the base image is. The standard edition has no 32-bit Mesa and keeps the version of the base image.

## Apps

### Flatpak for user apps, RPM only for what touches the system (2026-12-19)

Flatpak apps update on their own, without rebuilding the image, and cannot break the base system. They are installed with the `default-flatpaks` module (v2) on first boot, for all users (`system` scope). If someone removes one, it comes back on the next boot; `bluebuild-flatpak-manager` prevents that.

| App | Format | Why |
| --- | --- | --- |
| Firefox (`org.mozilla.firefox`) | Flatpak | Web browser. The base image dropped it on 2026-12-14, and Mozilla publishes it on Flathub |
| Steam (`com.valvesoftware.Steam`) | Flatpak | Windows games with Proton. The Flatpak avoids adding the RPM Fusion repository to the image |
| Bottles (`com.usebottles.bottles`) | Flatpak | Windows programs with Wine. Flatpak is the only install method its developers maintain |
| Flatseal (`com.github.tchx84.Flatseal`) | Flatpak | Adjust each Flatpak's permissions, for example to give Bottles access to another disk |
| ProtonPlus (`com.vysp3r.ProtonPlus`) | Flatpak | Install Proton and Wine builds that Steam and Bottles do not ship, such as Proton-GE, which fixes many games |
| Waydroid | RPM | Needs the kernel binder module, LXC and a system service; it cannot be a Flatpak |
| Distrobox | RPM | Ubuntu and Fedora containers for the .deb and .rpm files of phase 3. If the base already ships it, the line changes nothing |

Discover (the KDE app store) is already in the base image and is the way to install more apps from Flathub.

To be tested: game controllers with the Steam Flatpak need udev rules. Fedora ships them in `steam-devices`, which is in RPM Fusion. If a controller does not work, they will be added in a later phase.

## Theme

### Own global theme on top of Breeze (2026-12-19)

The MedleyOS theme reuses the widget style, window decorations, icons (Breeze Dark) and cursor (Breeze) that Plasma already ships, and adds its own color scheme, panel and wallpaper on top. That way there are no icons or cursors to maintain, which is a lot of work, and everything stays as customizable as in any Plasma desktop. Since 2026-12-30 it has its own icons and layout: see "Mosaic desktop".

Colors (`MedleyOSDark` scheme):

| Use | Color |
| --- | --- |
| Window background | `#1c2128` |
| View and list background | `#15191e` |
| Accent and selection | `#1fa89a` (teal) |
| Second accent | `#e5a83b` (amber) |
| Text | `#e6e8eb` |

A dark theme with a teal accent is easy to tell apart from Breeze (blue) and does not look like Windows or FlowOS.

### Panel: a single floating panel at the bottom (2026-12-19, replaced on 2026-12-30)

From left to right: application menu with the logo, icons-only task manager with Firefox, Dolphin, Steam, Bottles, Discover and Konsole pinned, system tray, clock and show desktop button. Anyone coming from Windows or Plasma knows this layout, and the icons-only task manager leaves room when many apps from the three worlds are open. On ultrawide monitors the panel is no wider than a 21:9 screen.

It is in `contents/layouts/org.kde.plasma.desktop-layout.js` inside the theme.

### Wallpaper generated by code (2026-12-19)

A hexagon mosaic with a gradient from blue-gray to dark green and a few accent tiles. `tools/generate_wallpaper.py` generates it with Pillow and a fixed seed, at 3840x2160, 2560x1440 and 1920x1080. The images are committed because the image build does not run the script. Since 2026-12-30 it is not the default, but it can still be chosen.

### Mosaic desktop (2026-12-30)

The maintainer wanted a desktop as cared for as that of macOS, with a look of its own, and chose "Mosaic" from three sketches. It takes its shapes from the logo.

- A thin bar at the top has the name of the app in use, the system tray and the clock. A dock at the bottom has the application menu and the pinned apps, and is as wide as what it holds. Both are normal Plasma panels, so users can edit them like any other.
- The panels are opaque. Text is easier to read over any wallpaper, and there is no blur to calculate. Since 2026-12-31 the top bar can also be translucent or transparent (see the next entry).
- The name of the app is a small widget (`files/src/plasmoid_medleyos_activeapp/`) that reads Plasma's own list of windows. Plasma's Global Menu was discarded: GTK apps do not send their menus on Wayland (KDE bug 424485), so half of the apps would show nothing.
- If an older version of MedleyOS starts, without the widget, its place in the bar is empty and the rest works.
- Window buttons are on the left: close, minimize and maximize.

### Top bar: opaque, translucent or transparent (2026-12-31)

The maintainer asked for a bar that lets the wallpaper be seen, with the lowest possible cost. It is chosen in Look and Bars or with `medleyos-appearance bar opaque|translucent|transparent`. Opaque is the default.

- Plasma's own translucent panel was discarded: it asks KWin to blur what is behind it, and with a moving wallpaper that is calculated again in every frame.
- The widget with the name of the app tells Plasma to draw no background for its panel (`NoBackground`), which also takes the blur away. For the translucent bar it draws one rectangle of the color of the theme, at 60%.
- The choice is saved in the settings of that widget, so it is lost with it if the user removes the widget: the bar goes back to opaque.
- With the transparent bar, the text follows the colors of the theme and not the wallpaper, so it can be hard to read on some wallpapers. The page says so.

### Each desktop remembers its panels, and the dock in Look and Bars (2026-12-31)

Going from Mosaic to the previous desktop and back put the bar and the dock of new users again, so the background, hiding and pinned apps that the user had chosen were lost.

- `desktop previous` now saves Plasma's files before changing them (`~/.local/state/medleyos/desktop-mosaic`), as `desktop mosaic` already did with the other desktop.
- `desktop mosaic` takes only the panels from that copy. The wallpaper and what is on the desktop are those of now, as when Mosaic is used for the first time.
- The service of Plasma's desktop allows three starts in a minute, a limit for crashes. Each change of desktop or menu is also a start, so the fourth left the screen black. The command clears that count (`systemctl reset-failed`) before each start.
- Plasma gives a number to each panel, desktop and widget. If a new one took a number of the saved panels, for example with a new screen, the copy is not used and the user gets the Mosaic of new users.
- The page has the options of the dock and of the bar that people change the most: background, hiding, size and the gap to the edge. The rest is in Plasma's own editor. They are properties of Plasma's scripting, so both places show the same value.
- The background of the dock is the one of Plasma, with its blur. The bar avoids it because one of its widgets draws the background, but the dock can have the menu of Plasma, which cannot. It is opaque unless the user changes it, and the page tells the cost.

### Application menu with three areas (2026-12-30)

`files/src/plasmoid_medleyos_menu/` is a widget written in QML on top of the models of Plasma's own menus (`org.kde.plasma.private.kicker`): apps, favorites, search and session buttons are the same as in Kickoff, and only the window is new.

- That module is private, so KDE can change it. It was tried with Plasma 6.6, and compared with the source of 6.8. If a new version breaks the menu, `medleyos-appearance menu plasma` or the switch in Look and Bars puts Kickoff in its place, and the Meta key opens whichever is there.
- The area of each app comes from the name of its menu entry: `medleyos-windows-*` (written by `medleyos-open`) and `waydroid.*`. No list has to be kept. Steam games are in the Linux area, because Steam does not say in the entry which ones use Proton.
- The models are created with the window and not with the panel, so they take no time at login.
- `medleyos-appearance menu` changes the identifier in Plasma's file while Plasma is closed. Plasma's scripting can add a widget, but not in the place of another one.

### Dock and window buttons: KDE's, with a patch (2026-12-30)

The `mosaic` stage compiles two parts of KDE from the source of the version in the image, with small patches in `files/scripts/mosaic/`.

- The dock is Plasma's task manager with one more element, the tile. A copy of the whole widget with another name was discarded: it would have to be updated by hand with each version of Plasma.
- The window buttons are Breeze's decoration with another drawing of close, minimize and maximize. It is installed next to Breeze, as `org.medleyos.decoration`. An Aurorae theme (SVG) was considered: it needs no compiling, but it does not follow the color scheme by itself, so it takes two themes, and it does not have the shadows and borders of Breeze.
- The symbols appear with the pointer on the button, and the buttons of windows that are not in use are gray. The color is not the only difference between them: their order never changes.
- If a patch stops applying, the image is built without that part and GitHub Actions shows a warning: the dock has no marks, or KWin uses Breeze. The same happens when starting an older version of MedleyOS.
- Both programs of KDE are free software (GPL), and the changes are in the repository.

### Window buttons in the apps that draw their own (2026-12-31)

KWin only draws the buttons of the apps that let it: those of KDE, most Windows programs and older ones. Firefox, the browsers made from it and the GTK apps draw theirs inside the window. `medleyos-window-buttons` gives them the ones of Mosaic, while Mosaic is on.

- Each of those apps already reads a style sheet of the user: `gtk.css` for GTK 3 and GTK 4, and `userChrome.css` for Firefox. The command adds one line to those files, which loads another file with the buttons, and takes it out when the user goes back to the previous desktop or turns off the switch in Look and Bars. The rest of the files is the user's.
- A GTK theme of our own was discarded: libadwaita apps ignore it, and the others would lose the colors that Plasma gives them.
- Flatpak apps do not see `~/.config`. A global permission of the user lets them read `gtk-3.0` and `gtk-4.0`, which only have the look of GTK apps, and nothing else. The command remembers the permissions that it added and only takes away those.
- Firefox only reads `userChrome.css` with a preference on, which goes in `user.js`. If the user already sets that preference there, it is not changed.
- The changes are made once at login, when the desktop changes, and when a browser creates its first profile (`medleyos-window-buttons.path`). No process waits. An app shows them the next time that it opens.
- Forcing the title bar of KWin on every window was discarded: the apps would have two rows of buttons, theirs and those of KWin.
- Apps that draw their buttons with their own code and have no style sheet for the user cannot be changed: Steam, the Epic Games Launcher, Chromium with its default theme, Discord, Spotify and VSCodium, among others.
- The drawings and the style sheets come from `tools/generate_window_buttons.py`. The shapes are the same as in `window-buttons.patch`.

### Settings in four groups, with a summary (2026-12-30)

The maintainer asked that what is characteristic of MedleyOS can be turned on from System Settings, and not only from the assistant. The pages are now in MedleyOS, Apps, Games and Security, and Summary has a switch for each optional feature.

- Summary has no logic: each switch runs the same command as the page of that feature, with the same warnings when it is important. What needs several steps (WinBoat, remote access, Android) has a "Set Up…" button to its page until it is on.
- It reads the state of everything when it opens and does nothing after that.

### Look of the settings pages (2026-12-31)

The pages had texts, buttons and switches from one edge of the window to the other, and the maintainer found them untidy. They now have the shape of the lists of other settings programs: a column with a maximum width, sections with a title, and a card in each one with a row for each option (text at the left, control at the right).

- The pieces are QML files in `files/system/usr/lib64/qt6/qml/org/medleyos/cards/` (`org.medleyos.cards`). They are installed as they are, without compiling, and all the pages use them, so a change of spacing is made in one place.
- `FormCard`, of kirigami-addons, looks similar. It was discarded because it adds a dependency that would have to be followed, and because its rows do not leave room for several controls.
- They have no text of their own: each page translates its texts.

### The pages of KDE with the same look (2026-12-31)

Once the pages of MedleyOS had cards, those of KDE looked like another program, and the maintainer asked for the same look in all. There are more than fifty, spread over many repositories, and changing them one by one would have to be repeated with each version of Plasma. Almost all of them are drawn with a few files of KDE's libraries, so only those are changed: `FormLayout` (the older forms), the "cards" style of `Form` (the newer ones) and `AbstractKCM`, `ScrollViewKCM` and `GridViewKCM` (pages that are a list or a grid).

- `settings-cards.patch` changes a copy of them, in `/usr/lib/medleyos/settings-qml/`. The files of Fedora stay as they are, and only System Settings looks for them in that folder, so other apps do not change. `FormLayout` also checks the name of the app, for programs that System Settings opens.
- `/usr/bin/systemsettings` is a script that sets the folder and starts the program of KDE, which moves to `/usr/libexec/medleyos/systemsettings`. Changing the menu entry was not enough: KDE's programs start `systemsettings` by its name.
- The build opens a page of each kind with the changed files. If the patch does not apply to a new version of KDE's libraries, or a page gives an error, the image is built without it and the pages keep the look of KDE.
- Setting only `KDE_KIRIGAMI_FORMS_STYLE=cards`, which KDE prepared, was not enough: it changes the pages with the newer forms and leaves the rest without cards. KDE will use it when all its pages have the newer forms. When that happens, the patch of `FormLayout` can go.
- What it does not reach: the pages made with Qt Widgets instead of QML (Font Management, Date & Time, Wi-Fi & Networking, File Associations, Spell Check, Device Auto-Mount and part of Window Management), which do not use those files. Dialogs keep the look of KDE.

### Own icons (2026-12-30)

`tools/generate_icons.py` draws the icons as SVG, so there are no third-party images. The themes are `MedleyOS`, which inherits from Breeze Dark, and `MedleyOS-Light`, which inherits from Breeze. What they do not have comes from Breeze. The first sketches used line icons and the maintainer rejected them: the apps, folders and settings are illustrated, with volume. Only the icons of the panel are flat, because they follow the text color of the scheme.

- Apps from others (Firefox, Steam and so on) keep their own icon, which is their trademark and what people recognize.
- Qt draws only part of SVG. It ignores `clipPath`, `mask` and `filter`, and the shapes spill out. `tests/test_appearance.py` rejects them.
- The icons of the MedleyOS pages are in `hicolor`, so that they show with any icon theme.

### Mosaic for users who already had MedleyOS (2026-12-30)

Plasma saves the panels in each user's folder, and an update must not delete panels that somebody has arranged. They change only when the user asks, in System Settings > Look and Bars or with `medleyos-appearance desktop mosaic`. The command saves the panels first, and `desktop previous` puts them back.

- The icons and the side of the window buttons are system defaults, so they do change with the update for those who never chose others. `desktop previous` also sets Breeze icons and buttons on the right.
- The shape of the window buttons does not change with the update. Plasma copies the decoration of the global theme to `~/.config/kdedefaults` once for each user, and that copy goes before the system defaults (seen in a virtual machine with Plasma 6.8). `desktop mosaic` sets it, and so does `menu medleyos` in a Mosaic desktop that still has the buttons of Breeze, which is what the first version of Mosaic left.
- The command runs the same layout file as new users. In a session that is already open, the dock does not show its pinned apps until Plasma starts again (seen with Plasma 6.6), so the command restarts `plasma-plasmashell.service`. Open windows are not affected.
- A wallpaper that the user chose stays, also one from Wallpaper Engine. Until 2026-12-31 the layout file always set its own, and the one of Wallpaper Engine disappeared until it was chosen again. Now the command gives the file a function that says whether the wallpaper is one of MedleyOS, and only those change. Going back also keeps the last one chosen in Wallpaper Engine.
- To go back, the command stops Plasma, copies the files and starts it, because Plasma writes them when it closes.
- With Mosaic, the assistant does not ask where the panel goes: there is already a bar at each edge.

### How the theme reaches new users (2026-12-19)

At build time, `files/scripts/apply-theme-defaults.py` writes the theme values to `/etc/xdg` (and to Fedora's defaults folder, if it exists) with `kwriteconfig6`. Whole files are not replaced, to keep what the base image already sets. Plasma reads the panel layout from the global theme named in `LookAndFeelPackage`.

The script also sets `DefaultLightLookAndFeel` and `DefaultDarkLookAndFeel` to the MedleyOS theme and `AutomaticLookAndFeel=false`, and makes every file it writes world-readable (2026-12-19). The first test in a virtual machine showed two problems. Plasma's automatic light/dark switcher applied Fedora's dark global theme before the first login finished, so new users got Fedora's panel and wallpaper. And KConfig creates new files readable only by root, so users could not read some of the defaults.

If a new user still does not get the theme, plan B is a one-time autostart entry that runs `plasma-apply-lookandfeel -a org.medleyos.desktop --resetLayout` at first login.

### Own boot splash (2026-12-23)

Fedora's default Plymouth theme (`bgrt`) keeps the firmware logo on screen while the system starts: the computer manufacturer's, or TianoCore in a virtual machine. The maintainer asked for a MedleyOS logo instead and left the design open. The `medleyos` theme shows the existing logo and the name on black, with Plymouth's own spinner and password box, on boot, shutdown and restart. It reuses the logo instead of adding a second one, so the menu, the system information and the boot screen match.

The firmware still shows its own logo for a moment before the system starts; an operating system cannot change that. Plymouth starts from the initramfs, so both recipes regenerate it with BlueBuild's `initramfs` module, and `check-boot-splash.sh` stops the build if the splash is not in it.

### Updates do not change the desktop of existing accounts (2026-12-23)

Plasma saves the panel and the wallpaper in each user's `~/.config` at first login, so accounts created before the fix of 2026-12-19, or on another Fedora Atomic system, keep the old ones after updating. MedleyOS does not overwrite them, because it cannot tell a default from a choice. The README gives the command that applies the theme by hand.

### Wallpaper Engine wallpapers: a plugin built from source (2026-12-24)

- What: `wallpaper-engine-kde-plugin` adds a wallpaper type to Plasma that plays the wallpapers a user has subscribed to in Wallpaper Engine. It is free software (GPL 2.0) and contains nothing from Wallpaper Engine, which each user buys on Steam.
- Which one: the original repository (`catsout/wallpaper-engine-kde-plugin`) stopped in 2026 and points to a new project. The image uses the maintained fork, [RainyPixel/wallpaper-engine-kde-plugin](https://github.com/RainyPixel/wallpaper-engine-kde-plugin), which is made for Plasma 6 and finds the library of the Steam Flatpak by itself.
- How it is packaged today: it is not in Fedora or RPM Fusion. There are COPR repositories that package the original, and the fork only offers an RPM for Fedora 43. A plugin that runs inside the desktop has to match the image's Qt and Plasma, so a BlueBuild stage (`wallpaper-engine` in `recipes/common/stages.yml`) compiles a fixed commit against the same base image. `check-wallpaper-engine.sh` stops the build if a library or a QML module is missing.
- Scene wallpapers do not need a separate library: the renderer is inside the plugin (`src/backend_scene`). They do need Wallpaper Engine installed in Steam, because they use its shaders and images.
- Risk: the plugin runs inside `plasmashell`, and its authors warn that some scene wallpapers crash it. The README explains how to recover. It does nothing until the user picks that wallpaper type.

### Choosing the wallpaper in Wallpaper Engine itself (2026-12-24)

The maintainer wants to choose the wallpaper in the window of Wallpaper Engine, not in the settings of Plasma. The plugin has an option for this, "Follow Wallpaper Engine", which reads the choice from Wallpaper Engine's `config.json`. In a virtual machine with Proton Experimental that did not work: Wallpaper Engine writes the file, but leaves `wallpaperconfig`, where the choice should be, empty.

- `medleyos-wallpaper-engine` adds a script to the window of Wallpaper Engine, which is a web page. The script copies the chosen file to the program's own settings, and the program saves them. `files/scripts/wallpaper-engine-follow.patch` makes the plugin read that value when the usual one is empty. The idea comes from the fork [Plaer1/wallpaper-engine-kde-plugin](https://github.com/Plaer1/wallpaper-engine-kde-plugin), which has a similar script; the MedleyOS one is written separately.
- The same patch lets the plugin follow scene wallpapers (2026-12-28). It looked for the `scene.json` that `project.json` names, but scenes from the Workshop have it inside `scene.pkg`, so it ignored the choice and kept the previous wallpaper. Now it accepts the `.pkg` file.
- The last choice wins (2026-12-28). While it followed Wallpaper Engine, the plugin ignored what the user chose in the settings of Plasma, without saying so. The patch now copies each new choice of Wallpaper Engine to the plugin's own settings, once, and remembers it in `FollowedSource`. Choosing a wallpaper in Plasma replaces it, also after a restart, until there is a new choice in Wallpaper Engine.
- It works without any setting (2026-12-28). Until then the user had to accept a notification or open a menu entry, because the script changes the user's own copy of a paid program. The maintainer prefers that a computer with Wallpaper Engine just works: the desktop starts with the normal wallpapers of Plasma, and a choice in Wallpaper Engine appears by itself. The change is one line and one file, the README explains it, and `disable` undoes it for good. The image contains nothing from Wallpaper Engine. If an update changes the page, the command does not touch it; if it only renames what the script reads, nothing is saved and the desktop keeps the last wallpaper.
- `medleyos-wallpaper-engine.path` starts the command when one of three files changes: the list of Steam libraries, the page and the settings of Wallpaper Engine. systemd watches them without a process, and the command ends after a second. Steam restores the page when it updates the program, and that change starts the command, which adds the script again. The command also runs at login.
- If Wallpaper Engine is in another Steam library, the command writes its paths in a drop-in of that unit, in the user's folder.
- The wallpaper type stays "Image" (2026-12-29). Selecting the type of the plugin meant that the user had to change it back by hand to use a normal image. Now `add-live-wallpapers.py` adds one item to the "Image" type, `MedleyosLiveWallpaper.qml`, and `make-wallpaper-engine-view.py` makes a copy of the plugin's `main.qml` that can be loaded there. The command adds an image called "Wallpaper Engine" to the user's wallpapers and selects it; while it is selected, the last choice is drawn over it. Choosing any other image hides it, and the plugin is unloaded. Without Wallpaper Engine, the added item loads nothing.
- Alternatives: drawing in a separate program under the desktop would leave a process running and would not show the icons well; a wallpaper type of our own would have the same problem as the plugin's. The cost of this one is that a new Plasma version can change `main.qml` of the "Image" type. The image build stops then, with a message that says what to look at.
- Only a new choice changes the desktop. Wallpaper Engine saves its settings often, so the command remembers the last choice it showed, in `~/.local/state/medleyos/`.
- The command writes what it decided, and what Plasma has afterwards, to the journal: `journalctl --user -u medleyos-wallpaper-engine-sync`. On one computer the first version ended without errors and the desktop did not change, and nothing said why. The cause was not found. The command now changes the desktops of every activity, not only those of the current one.
- The service that shows the wallpaper is called `medleyos-wallpaper-engine-sync.service`. The previous name was enabled in the user's `default.target` by older versions, which made an ordering cycle at login; systemd broke it by not starting two services of KDE's crash reporter.
- Wallpaper Engine does not draw the desktop: the plugin does. Making Windows programs draw it is phase 4.
- Scene wallpapers stay black in a virtual machine whose graphics lack the OpenGL extension `GL_EXT_memory_object`, which the plugin needs to receive the picture from Vulkan. The log says `EXT_memory_object not available`. Video wallpapers work there.

Alternative to the plugin: [waywallen](https://github.com/waywallen/waywallen), the project the original author moved to. It is a separate program with a Flatpak, so a crash would not take the desktop with it. It needs a third-party plugin installed by hand for scene and web wallpapers, and it was changing daily when this was written. Worth another look in phase 4.

### Scene wallpapers: faster loading, and their particles (2026-12-26)

On a real computer, a scene wallpaper took about a minute to appear, every time. The log showed the shaders of its particles failing one after another, about three seconds each. `files/scripts/wallpaper-engine-scenes.patch` fixes two problems of the plugin:

- Speed. To translate a shader, the plugin compiled a regular expression for each pair of vector variables and ran it over the whole source. The patch does the same replacement in one pass. A test shader of 273 lines went from 1.4 to 0.07 seconds, with the same result. Shaders that compile are cached, but the ones that failed were translated again on every load.
- Particles. Since an update of Wallpaper Engine in December 2026, its particle shaders can fade near other objects ("soft blending"). The plugin moves every `#include` out of its `#if`, so that code was compiled without its depth texture and failed with `'SOFTBLEND_DEPTH_SAMPLER' : undeclared identifier`. The plugin has no depth texture to give it, so the patch turns the effect off: particles appear, with hard edges where they touch something.

Both belong in the plugin itself, so they should be offered to its authors. When they are included there, delete the patch.

### Black while a scene wallpaper loads (2026-12-28)

At login, an icon stretched over the whole screen could appear until the scene wallpaper was ready. Until the first frame, the plugin gave Qt the OpenGL texture 0 as a placeholder. Qt refuses that number, keeps a texture it cannot bind, and draws with the last one it used. A small Qt program that does the same draws an icon over the whole window. `files/scripts/wallpaper-engine-placeholder.patch` uses a black pixel instead, also when a frame cannot be imported. This one also belongs in the plugin.

## Updates

### System updates only when the user asks (2026-12-24)

The maintainer asked for a "Look for Updates" button in the settings that offers "Update" and "Later" when it finds one, and never installs an update directly. It is a first version; a more complete updater may replace it.

- The base image did the opposite: Universal Blue enables `rpm-ostreed-automatic.timer` with the `stage` policy, which downloads the newest image every night and installs it for the next restart. `files/scripts/disable-automatic-updates.sh` disables the timer and sets the policy to `none` at build time. The cost is that a user who never opens the page gets no security fixes for the system, because nothing notified them; since phase 2 there is a notice (see "Update notice").
- Flatpak apps keep updating by themselves (`flatpak-system-update.timer`, also from the base, see "Less work on every boot"): they include the web browser, and an app update does not need a restart.
- `medleyos-update` holds the logic and the System Settings page (`kcm_medleyos_updates`) is only a front end, as with the anti-cheat page. The build stage is now called `kcms` and compiles both (and, since phase 2, the assistant).
- Looking for updates compares the digest of the installed image with the one in the registry (`skopeo inspect`). It downloads no image and needs no password. The tag points to an index, so both the digest of the index and those of the images in it count as "newest".
- Installing uses `rpm-ostree upgrade` instead of `bootc upgrade`, because bootc refuses to work on systems where the user added packages with `rpm-ostree install`. It runs in its own systemd unit, so closing System Settings does not interrupt it.
- For that to be true, two more things are needed (2026-12-29). Outside a terminal, the output of the unit goes to the system journal (`journalctl -u medleyos-update.service`) instead of to the page: rpm-ostree stops when nobody reads its output. And the page lets go of the command when it is closed, because `QProcess` otherwise waits up to 30 seconds for it with the window frozen. On opening, the page asks the unit and rpm-ostree whether something is in progress.
- The page opens without using the network. It has its own name, "MedleyOS Updates", because Discover adds a page called "Software Update" to the same category.

### Going back to an earlier version from the page (2026-12-28)

The maintainer asked for the updates page to offer going back to a version installed before, in case one fails. The page lists the versions the computer has had and `medleyos-update rollback` chooses which one starts after a restart.

- ostree keeps only the previous version on the disk. At first the list stopped there; the maintainer then asked for all the versions installed until now, downloading the ones that are gone.
- `/var/lib/medleyos/versions.json` records them (digest, build time and edition). `medleyos-update` updates it before and after installing anything. It also reads `/var/lib/rpm-ostree/history`, which covers the versions installed before this feature but is deleted as the system journal rotates. A version installed by other means and removed before the next update is not recorded.
- Older versions are downloaded with `rpm-ostree deploy sha256:...`. Unlike a rebase to a digest, it keeps the tag in the origin of the system: `rpm-ostree upgrade` goes on from there, also with the `medleyos-update` of the old version, and the image signature is checked in the same way.
- The list depends on GitHub keeping the images. Nothing in the repository deletes them; a cleanup job would make old versions impossible to download.
- Only versions of the edition in use are offered: the other one may not have the driver that the computer needs.
- For a version on the disk it uses `ostree admin set-default` and needs no connection. `rpm-ostree rollback` and `bootc rollback` know only one earlier version, and `rpm-ostree rollback` refuses when an update is waiting for a restart, which is a normal moment to change one's mind. `set-default` discards that update. The build fails if the subcommand disappears.
- Choosing a version on the disk deletes none, so the version left behind stays in the list and the choice can be undone.
- `/etc` belongs to each version on the disk, so settings changed after the update are not in the previous one. A downloaded version starts with the current `/etc` instead. The dialog says which applies before asking for the password.
- After going back, the newest image is often the one that failed. The page then says that it is already on the computer, and the update notice stays silent until there is a different one.

### An icon to return to the newer version (2026-12-29)

The maintainer asked for a way to return to the newest version without opening the updates page. While the computer runs an older version and a newer one is on the disk, an icon at the left of the clock asks which of the two starts by default. It covers both ways of getting there: choosing the older version in the boot menu, which does not change the default, and "Use This Version" in the page, which does.

- It is a Plasma widget and not an icon of the system tray, because the tray decides the order of its icons.
- `medleyos-version-icon` adds the widget at login, and the widget removes itself when it is not needed. The version in use only changes with a restart, so looking once is enough and nothing stays running. Leaving the widget in the panel was rejected: Plasma 6 does not hide the widgets of a panel, and a version of MedleyOS from before the widget existed would show an error in its place.
- After "Keep the One in Use", the icon does not return until there is a different newer version, or until the newest one has been used again. The answer is in `~/.local/state/medleyos/version-to-keep`.
- With an update waiting for a restart there is no icon: that is what the user has just asked for.
- The login service never removes the widget (2026-12-30). It did until v3.3, and after a restart from the older version into the newest one the panel could stay invisible until Plasma was restarted. Plasma shows a panel when all its widgets have loaded, and libplasma keeps waiting for a widget that is removed before that (`ContainmentPrivate::appletDeleted` does not take it out of `loadingApplets`). The slower the desktop loads, the more likely it is. The panel was never deleted from the user's settings, so there is nothing to repair: logging in again shows it.

## Boot and background services

### Less work on every boot (2026-12-28)

On a computer with a hard disk, `systemd-analyze` gave 1 min 24 s until `graphical.target` and 3 min 54 s until the system had nothing left to start. Several services repeated work that was already done. `files/scripts/quiet-background-services.sh` and the drop-ins in `files/system/usr/lib/systemd/` change this:

- `system-flatpak-setup.service` (BlueBuild's `default-flatpaks`) took 2 min 54 s. It asks Flathub about every app on every boot, although they are installed. Now `medleyos-flatpaks-missing` looks for the apps on the disk first, and the service runs only if one is missing. An app that the user removes is still installed again on the next boot, as before.
- `fedora-atomic-desktop-appstream-cache-refresh.service` took 32 s, and `graphical.target` waits for it. It rebuilds a cache from files in `/usr`, which only change with the version of the system, and so does `fedora-atomic-desktop-mandb-update.service`. With `medleyos-once-per-version` they run on the first boot of each version.
- `flatpak-system-update.service` (Universal Blue) ran shortly after every boot and ended with `flatpak repair`, which reads all the installed apps again to check them. Now it starts after 10 minutes, with the lowest priority and without the repair. If an app is damaged, run `sudo flatpak repair`. A computer that is never on for more than 10 to 20 minutes does not get app updates by itself; Discover still installs them.
- `waydroid-container.service` ran all the time, even without Android set up. It is off, and D-Bus starts it when an Android app opens. `medleyos-android` no longer enables it.
- `user-flatpak-setup.timer` is off, because MedleyOS installs no apps for a single user.

`ldconfig.service` took 29 s, and the whole boot waits for it. It lists the libraries in `/usr`, and systemd means to run it only on the first boot of each version. It ran on every boot because Easy Anti-Cheat installs a system extension (`/var/lib/extensions/easyanticheat_eos.raw`): systemd mounts it over `/usr`, which gets a new date each time, and the date is how systemd recognizes a new version. The extension stays as it is, because games may need it. Instead, the service runs `medleyos-library-cache`:

- Without extensions or packages added through rpm-ostree, the list only depends on the image. `update-library-cache.sh` makes it at build time, and the command copies it from `/usr/etc`. The copy is needed because OSTree does not replace a file in `/etc` that changed on the computer, and `ldconfig` had changed it.
- With them, `ldconfig` runs once, and again only if the version, an extension or `/etc/ld.so.conf.d` changes.

`atomic-update-ca-trust.service` repeated for the same reason and now runs once for each version. Rejected: turning `ldconfig.service` off, because an old list could hide new libraries.

### No nouveau in the initramfs of the Nvidia edition (2026-12-28)

The boot loader reads the whole initramfs before Linux starts, which took 15 s on the same computer. In the Nvidia edition it was 331 MB, and 103 MB of them were firmware of nouveau, a driver that this edition blocks. `files/scripts/omit-nouveau.sh` leaves it out: 225 MB. The Nvidia driver and its own firmware stay, because without them there would be no picture until the disk is mounted, not even to type the password of an encrypted disk. `check-nvidia-initramfs.sh` stops the build if they are missing.

### One kernel in the Nvidia edition (2026-12-30)

When the kernel of the base image is older than the one the Nvidia driver was built for, the Nvidia installer replaces it. Until v3.6 this left a folder of the old kernel in `/usr/lib/modules`, with no kernel in it, and the build made an initramfs for it that nothing used. The kernel in use was complete. `files/scripts/keep-one-kernel.sh` removes such folders before the initramfs is made, and stops the build unless exactly one kernel is left, because an image with two could start the one without the Nvidia driver.

### A game controller keeps the screen on (2026-12-28)

Plasma on Wayland does not count a game controller as activity, so the screen turned off in the middle of a game played only with one. `medleyos-controller-activity` reads the controller, and while it is used asks Plasma to keep the screen on, with the same request that video players make (`org.freedesktop.ScreenSaver`). It takes the request back 60 seconds after the last use, and Plasma's own timeouts for the screen and the lock start then. A stick at rest does not count: it has to move an eighth of its range.

udev starts one process for each controller when it is connected, and it ends when the controller is disconnected, so nothing runs without one. After noticing use it sleeps for 30 seconds without reading.

Plasma has its own solution since 6.6, a KWin plugin that it ships turned off: "Allow using as pointer and keyboard" in System Settings > Game Controller. It is not turned on by default, because it also moves the pointer and presses keys (A is Enter, B is Escape) while KWin believes that no program has the controller open. KWin only notices programs that open `/dev/input/event*`; from its code, a game that uses `hidraw`, as Proton can with PlayStation controllers, would also receive those keys. Plasma has no setting for one without the other. If a future version does, it should replace this command.

Other alternatives discarded: `SimulateUserActivity`, from the same D-Bus interface, does nothing on Wayland; a KWin plugin of our own would have to be built again for every version of KWin; blocking the timeout while the Epic Games Launcher is open would also keep the screen on when nobody is playing.

### Text to speech starts when an app asks (2026-12-29)

Firefox showed "Speech Dispatcher can't be opened" on some pages. Fedora includes the socket of Speech Dispatcher, `speech-dispatcher.socket`, but does not turn it on ([bug 2284507](https://bugzilla.redhat.com/show_bug.cgi?id=2284507)), and an app in a Flatpak cannot start the program by itself. The image turns the socket on. No process waits for it: systemd starts Speech Dispatcher when an app connects. Fedora's service then runs until the user logs out, so a drop-in makes it end 10 seconds after the last app disconnects.

## First-boot assistant

### A Qt/QML app, not `yafti` (2026-12-24)

BlueBuild's `yafti` module says in its own README that yafti is unmaintained and deprecated by Universal Blue. It also uses GTK, and its screens can only run a fixed list of commands: it cannot show the progress of a download or hide an option that does not apply to the computer. `medleyos-welcome` is a small Qt app with Kirigami pages, built in the `kcms` stage like the System Settings pages, so it adds no new toolkit to the image and it looks like the rest of Plasma. Source in `files/src/medleyos_welcome/`.

- It holds no system logic. Each step reads `medleyos-* --machine` and runs the same commands a user can run in a terminal. What needs root goes through `pkexec`, and each command has its own polkit action with a message that says what will change.
- `/etc/xdg/autostart` runs `medleyos-welcome --autostart` at every login. It opens a window only if that user has never seen it, and then writes `~/.config/medleyos/assistant.conf`. It is written on opening, not on finishing: someone who closes it has already answered. Accounts created before phase 2 also see it once.
- Plasma has its own Welcome Center, which a module of its background service (`kded_plasma_welcome`) opens at the first login and after each new version of Plasma. Two assistants at once are confusing, so `disable-plasma-welcome.sh` removes that module from the image. The Welcome Center stays in the application menu. Turning the module off in the configuration was discarded because the build cannot check that it works; if the module changes its name, the script stops the build.
- After `medleyos-anticheat enable`, the assistant remembers in which boot it happened and opens again once, in a later boot, on the anti-cheat page. The requirements check is one click away instead of starting by itself, because it needs root (it reads the MOK list and the TPM event log) and a password prompt right after login, without context, teaches people to type their password without reading.
- The steps stay loaded once visited, so a download goes on while the user looks at other steps, and closing the window during one asks first.
- Spanish catalog in `po/es/`. `tests/test_translations.py` fails if a text of any of the three programs, or an error message of their commands, has no translation.

### Look: light colors and panel position (2026-12-24)

`MedleyOSLight` is the light counterpart of `MedleyOSDark`: the same blue-gray, teal and amber. The teal and amber are darker (`#14857a` and `#965c08`), because the originals are hard to read on a light background. White text on the light selection color has a contrast of 4.5:1.

`medleyos-appearance theme` changes the color scheme and the icons with Plasma's own tools (`plasma-apply-colorscheme` and `plasma-changeicons`). It does not apply the whole global theme, because `plasma-apply-lookandfeel` also replaces the wallpaper, and the user has not asked for that. The light version is also a global theme (`org.medleyos.light`), for people who look for it in System Settings.

`medleyos-appearance panel` moves the panel that has the application menu, through Plasma's scripting interface. Other panels are left alone.

### Android: Waydroid set up by `medleyos-android` (2026-12-24)

- It runs `waydroid init --force`, with `GAPPS` or `VANILLA`. `--force` makes a retry after a failed download work like the first attempt. Waydroid checks the SHA-256 of what it downloads.
- It passes Waydroid's official download channels (`https://ota.waydro.id`) explicitly. Fedora's package removes the defaults, and without them `waydroid init` stops with "You must provide 'System OTA' and 'Vendor OTA' URLs" and exit code 0. Bazzite passes the same two addresses.
- The connection is blamed only when Waydroid could not reach the server. For any other error the assistant also shows Waydroid's own message.
- Waydroid draws its progress for terminals, so the command runs it in a pseudo-terminal and turns it into `progress=` lines.
- Software rendering is configured only if the computer has no graphics card Waydroid can use. Waydroid itself rejects only the `nvidia` driver. The command also rejects the graphics cards of virtual machines: Waydroid tries to use them, but its documentation knows only QEMU with 3D acceleration to work, and in the first test in a virtual machine Android's `surfaceflinger` crashed over and over. Someone with working 3D in a virtual machine can remove the two properties from `/var/lib/waydroid/waydroid.cfg` and run `sudo waydroid upgrade --offline`. A computer with Nvidia and integrated graphics uses the integrated ones, with acceleration. The two properties are the ones in the [Waydroid documentation](https://docs.waydro.id/faq/get-waydroid-to-work-through-a-vm).
- Each Android app opens in its own window (`persist.waydroid.multi_windows`), which is the goal of MedleyOS. Waydroid's default is a single window for all of Android.
- The default is without Google Apps: they are proprietary, and Google asks to register each device by hand.

### ARM apps: Teto, downloaded when the user asks (2026-12-29)

Waydroid's official x86_64 image (checked: system `lineage-20.0-20260927`, vendor `20261022`) declares only `x86_64,x86` and has no ARM translator (`ro.dalvik.vm.native.bridge=0`). Android rejects any app whose native code is only for ARM. Apps without native code, or that include an x86 version, work. The Android version is not the cause.

`medleyos-android arm on` installs [Teto](https://github.com/denialwm/teto), based on Google's Berberis, in its [adaptation to Android 13](https://github.com/YuryenUcahh/teto-waydroid-a13). It is under the Apache License 2.0. The version and SHA-256 are fixed in the command.

- Rejected: `libndk_translation` (Google) and `libhoudini` (Intel), which Bazzite offers and which also cover 32-bit ARM. Both are proprietary, and the copies in circulation were taken from ChromeOS and Google Play Games. The license notice in the first allows redistribution only with the sale of a computer with an AMD processor, and the second has none. Taking Google's from the Android SDK is not allowed by the [SDK terms](https://developer.android.com/sdk/terms) (3.4) either.
- Rejected for now: the Android 16 and 17 images of [WayDroid-ATV](https://github.com/WayDroid-ATV/waydroid-builds). They are not from the Waydroid project, they recommend erasing the data, and they do not say which translator they include.
- It is off by default until it is tested on real computers, because a fault in the translator can stop Android from starting. Its author tested it on Fedora 45 with an AMD card. Turning it on for everyone in `setup` is a decision for the maintainer.
- `.github/workflows/android-arm.yml` tests it with a real Android in a virtual machine: VLC for 64-bit ARM is rejected without the translator, with `INSTALL_FAILED_NO_MATCHING_ABIS`, and is installed and opens with it; after `arm off`, Android starts as before. The virtual machine runs Ubuntu without a graphics card, so SELinux, 3D games and speed are left for tests on a real computer.
- Risk: the adaptation comes from one person and includes binaries that this project did not build. They run only inside the Android container.
- Known limits: only 64-bit ARM. Apps that use the camera from native code may fail, because Android 13 lacks a function that the translator's camera library asks for (`ACameraManager_openSharedCamera`).
- The switch is in System Settings > System > Android Apps (`kcm_medleyos_android`), a front end for the command like the anti-cheat page. It needs no restart: it only closes the Android apps that are open.
- It only works with Android 13. The command checks the version, and `setup` removes the translator if it downloads another one.

### WinBoat with Docker, in the image and turned off (2026-12-24)

Checked on 2026-12-24 in [WinBoat's README](https://github.com/TibixDev/winboat) (version 0.9.0, beta, MIT license): it needs KVM, 4 GB of memory, 32 GB of disk, FreeRDP 3, and Docker with Compose v2 or Podman with podman-compose.

- Docker (`moby-engine` and `docker-compose`, from Fedora's repositories) is in the image and turned off, as Bluefin DX does. Layering it with `rpm-ostree install` would make each update slower, needs a restart before it can even be configured, and leaves a system that no longer matches the published image. Fedora enables `docker.socket` by default: `configure-services.sh` disables it and a systemd preset keeps it off.
- `medleyos-winboat enable-docker` turns the socket on and adds the user to the `docker` group, which WinBoat requires. That group is equivalent to root without a password. The assistant and the password prompt say so, and `disable-docker` undoes it.
- WinBoat itself is not in the image, because it would add about 150 MB for everyone. `medleyos-winboat install` downloads the official AppImage of a fixed version and checks its SHA-256, which is written in the command. A new version is adopted by changing both values.
- Nothing from Windows is in the image. WinBoat downloads Windows from Microsoft, and the license is the user's responsibility.

Docker and Android share the network rules (2026-12-31). If Docker starts before Waydroid, it blocks all the forwarded traffic that is not its own, and Android has no internet. In the other order it works, because Docker leaves the policy alone when forwarding is already on. `docker.service.d/50-medleyos-android.conf` adds two rules for the interface of Waydroid when Docker starts, at the end of the list, so the rules that Docker uses to protect the containers still come first. Changing the policy to accept everything was the alternative, and would open more than needed.

Alternative to reconsider: Podman. Since version 0.9.0, WinBoat also works with it. It is already in the base image, runs without root and does not need the `docker` group, so it would be safer. Docker was chosen because it is what the maintainer asked for, it is the first option in WinBoat's README, and with Podman WinBoat does not support USB devices. If tests on real hardware show that Podman works well, moving to it means removing two packages and most of `medleyos-winboat`.

### Update notice (2026-12-24)

Phase 1 left system updates to the user, and nothing told them there was one. `medleyos-update-notify.timer` runs in each user session once a day (up to 30 minutes after login if the computer was off), asks `medleyos-update check`, and shows a notification with a button that opens MedleyOS Updates. It downloads and installs nothing, and without a connection it says nothing.

MedleyOS publishes an image almost every day, so a notice for each new image would be a notice every day. There is at most one every three days. It is a user unit and not a system one because the notification belongs to a desktop session.

## Remote access

### Remote access is one command, and off (2026-12-29)

Since 2026-12-30 it also has a page in System Settings (`kcm_medleyos_remote`), which runs the same command with `pkexec` and shows the Tailscale link.

`medleyos-remote` turns on what is needed to use the computer from another one: Tailscale, KRdp (Plasma's remote desktop), SSH, automatic login and no sleep. The packages are in the image with their services off.

- Tailscale instead of an open port: the computer is never reachable from the internet, and the router needs no changes. `medleyos-remote-firewall.service` drops ports 22 and 3389 on every other network with its own nftables table, because the default zone of Fedora's desktop allows SSH and every port above 1024.
- KRdp checks the password of the account (`SystemUserEnabled`) instead of one saved in KWallet: with automatic login the wallet stays closed, and KRdp could not read it.
- KRdp shares the desktop of the session. Its exclusive mode has open bugs when a client connects again ([527191](https://bugs.kde.org/show_bug.cgi?id=527191), [527499](https://bugs.kde.org/show_bug.cgi?id=527499)).
- KRdp's picture can freeze with clients on macOS ([520260](https://bugs.kde.org/show_bug.cgi?id=520260)). SSH stays available for that, and `medleyos-remote repair` restarts it.
- The screen locks right after the automatic login, so the computer is not open to whoever is in front of it.

To undo it, remove the command, its units, `medleyos-trial-boot`, the packages under "For medleyos-remote" in `recipes/common/system.yml` and their lines in `configure-services.sh`.

### With remote access, a new version has to be confirmed (2026-12-29)

Nobody is there to choose the previous version in the boot menu, so `medleyos-trial-boot` starts a new version only once. During shutdown it writes `trial=new` and the position of the version in use to `/boot/grub2/medleyos.env`. A step in `/boot/grub2/custom.cfg`, which GRUB reads by itself, changes that to `started` before it starts the new version, and with `started` it starts the old one. So any restart before the user confirms goes back, whatever failed. If there is no answer in 20 minutes the computer restarts alone.

`greenboot` does something similar, but it decides with scripts whether a start was good. Here what matters is that the user can get in, and only the user knows. GRUB cannot write to Btrfs, so the command refuses to do this if `/boot` is on it. To undo it, remove `medleyos-trial-boot` and the `medleyos-trial-*` units.

## Anti-cheat

### Easy Anti-Cheat Linux v2 requirements out of the box (2026-12-19)

A phase 1 requirement. Checked on 2026-12-19 in [Epic's announcement](https://onlineservices.epicgames.com/news/introducing-easy-anti-cheat-linux-v2) and in the [Fortnite on Linux](https://onlineservices.epicgames.com/news/eac-linux-v2-brings-fortnite-to-linux-in-beta) post: kernel and modules signed with well-known keys, every MOK well-known, Secure Boot, TPM 2.0, measured boot, IOMMU without passthrough, lockdown in integrity mode, kexec disabled and BPF LSM. Universal Blue and Fedora are on Epic's key list.

What MedleyOS does:

- Kernel: the Fedora kernel shipped by `kinoite-main`, signed by Fedora. Nvidia driver: the Universal Blue one (`akmods` module), signed with the "Universal Blue, ublue kernel" key. The key the ISO enrolls by default (Bazzite's) and the one in `ublue-os/akmods` are the same certificate (SHA-256 `4E:5C:68:47:…:70:D1`). MedleyOS does not build its own kernel or add its own kernel modules.
- Kernel arguments (opt-in since 2026-12-20, see the next entry): `lockdown=integrity`, `iommu.passthrough=0`, `intel_iommu=on` and `sysctl.kernel.kexec_load_disabled=1`. They are the ones Bazzite sets with `ujust check-anticheat --set-kargs`, including `intel_iommu=on` on AMD, because EAC looks for it on the command line.
- No `lsm=` argument: it replaces the kernel's whole LSM list, and Bazzite does not touch it either unless bpf is missing. The virtual machine test checks that `/sys/kernel/security/lsm` includes `bpf`.
- `medleyos-check-anticheat` checks all of the above. It is adapted from Bazzite's `ujust check-anticheat` (Apache License 2.0), without depending on `ujust`.
- Epic Games Launcher: Epic publishes an official AppImage for Fedora 43 or later. It is not shipped in the image because it is proprietary software and its license does not allow redistribution; a menu entry downloads it from Epic. Its icon and the class of its windows come from the AppImage on each computer, for the same reason. `medleyos-epic-icon.service` does it once for the launchers installed before 2026-12-31, whose menu entry had the general icon of games.

Accepted risk: Bazzite makes these arguments opt-in, and MedleyOS sets them by default. In the Nvidia edition, with Secure Boot disabled, the kernel does not trust MOKs and lockdown prevents loading the Nvidia driver: the computer boots with no picture. The README asks users to enable Secure Boot before installing and explains how to remove `lockdown=integrity` from GRUB if that happens. The standard edition does not have this problem, because it has no modules outside the Fedora kernel. Lockdown also disables hibernation and undervolting tools.

Superseded on 2026-12-20 by the next entry: the arguments are now opt-in.

### Anti-cheat kernel arguments are opt-in (2026-12-20)

The maintainer asked for a version of MedleyOS without the EAC requirements, for people who use it only for work or programming. Three options were considered: four images (standard and Nvidia, each with and without EAC), keeping the arguments by default with a command to remove them, or Bazzite's approach. The maintainer chose Bazzite's approach.

- The `kargs.d` file is removed. Both images boot without `lockdown=integrity`, `iommu.passthrough=0`, `intel_iommu=on` and `sysctl.kernel.kexec_load_disabled=1`.
- `medleyos-anticheat enable|disable|status` adds or removes them with `rpm-ostree kargs --append-if-missing` and `--delete-if-present`. Local kernel arguments are kept across updates, and each change creates a new deployment, so the previous one in the boot menu still boots without them. It is adapted from Bazzite's `ujust check-anticheat --set-kargs` and `--unset-kargs` (Apache License 2.0).
- `enable` refuses when Secure Boot is off and the Nvidia driver is installed, when unsigned modules were loaded in this boot, and when the IOMMU is turned off with a kernel argument. This removes the black screen risk of the previous entry for anyone who does not opt in. `disable` keeps `intel_iommu=on` when VFIO passthrough is set up.
- A page in System Settings turns it on and off with a switch (see the next entry). The first-boot assistant (phase 2) will ask whether the user plays EAC games and run `medleyos-anticheat enable --yes`.
- The rest of the EAC support does not change: Fedora kernel, Universal Blue Nvidia driver, `medleyos-check-anticheat` and the Epic Games Launcher shortcut. None of them affect people who do not play.

Rejected: four images, because they double the builds, the ISOs (about 5.8 GB and 9 GB each) and the downloads to choose from, for a difference of four kernel arguments that can be changed without reinstalling.

Another reason: the [bootc documentation](https://github.com/bootc-dev/bootc/blob/main/docs/src/building/bootc-kernel-arguments.7.md) says removing locally an argument that comes from `kargs.d` is undefined behavior, which is what the README told Nvidia users without Secure Boot to do. Arguments added with `rpm-ostree kargs` are machine-local and can be removed safely.

Systems installed before this change got the arguments from `kargs.d`. According to the same page, bootc applies the difference between the old and new `kargs.d` sets on upgrade, so after `bootc upgrade` they should boot without them. Not yet checked in a virtual machine. Run `sudo medleyos-anticheat status`, and `enable` if needed.

### Anti-cheat switch in System Settings (2026-12-21)

The maintainer asked for a switch in the settings instead of a command: gray when off, in the color of the wallpaper hexagons when on, with no "On" or "Off" text, and a dialog after the change that says a restart is needed, with "Restart Now" and "Restart Later".

- It is a System Settings module (KCM), `kcm_medleyos_anticheat`, under Security & Privacy (since 2026-12-29, in the MedleyOS group). A KCM is the only way to put a control inside System Settings: an "external app" entry only opens a separate window. Plasma 6 KCMs need a small C++ plugin (`KQuickConfigModule`); the page itself is QML. Source in `files/src/kcm_medleyos_anticheat/`.
- The module holds no logic of its own. It reads `medleyos-anticheat status --machine` (no password needed: `rpm-ostree kargs` reads the next boot's arguments without root) and runs `pkexec medleyos-anticheat enable|disable --yes`. The command stays as the single implementation, for the terminal, for the text console when the desktop does not start, and for the phase 2 assistant. The polkit action `org.medleyos.anticheat` gives the password prompt a clear message.
- Switch color: the Breeze switch uses the color scheme's highlight color, which in MedleyOSDark is the teal of the hexagons (#1fa89a). If a user picks another color scheme, the switch follows it, like every other control.
- The restart dialog appears after turning it on and after turning it off, whenever the next boot differs from the current one. "Restart Now" makes the same D-Bus call as Plasma's own restart without confirmation (`org.kde.Shutdown.logoutAndReboot`); "Restart Later" closes the dialog, and the page keeps a reminder with its own restart button.
- When turning it on is not possible (`blocker` in the status output: Nvidia without Secure Boot, unsigned modules, IOMMU off), the switch is disabled and a warning explains why. Turning it off is always possible.
- Translations: English strings with a Spanish catalog in `po/es/`, installed by `ki18n_install`.
- Build: a BlueBuild stage (`recipes/common/stages.yml`) starts from the same base image, installs the compiler and KDE development packages, and builds with `files/scripts/build-kcms.sh`. Only the installed files in `/out` are copied into the image, so the image gets no compiler. The stage tag must match `image-version`.
- The "Enable/Disable Anti-Cheat Support" menu entries from the previous entry are removed; the page is found by searching "Anti-Cheat" in the app menu.

Rejected: a Python app with PySide6 (adds a large runtime to the image and opens as a separate window, not inside System Settings).

### Plain-language anti-cheat check (2026-12-24)

`medleyos-check-anticheat --machine` prints an identifier for each requirement, and the assistant explains each one in plain words: what fails and where to fix it. The explanations are in the assistant and not in the command, so that they can be translated. The normal output of the command does not change.

### Games that do not work: data from Are We Anti-Cheat Yet (2026-12-24)

`medleyos-games` crosses the installed Steam games with the list of [Are We Anti-Cheat Yet](https://github.com/AreWeAntiCheatYet/AreWeAntiCheatYet).

- License: MIT, checked in its repository. The notice is in `/usr/share/licenses/medleyos-anticheat-list/`.
- The data comes from `games.json` in the project's Git repository, not from its web page. A copy with the four fields that are needed is committed, and each image build tries to refresh it (`files/scripts/update-anticheat-list.py`). If the download fails, or fewer than 500 games can be read because the format changed, the build keeps the committed copy. On the user's computer it works without a connection, and nobody learns which games are installed.
- Games are matched by Steam id. The list has no id for about 40 % of its games; for those, and only for those, the whole name has to be the same.
- `denied`, `broken` and `planned` count as not working. Games that are not in the list are not mentioned, because the lack of a report is not a guarantee.

### Restart into Windows (2026-12-24)

`medleyos-windows next` runs `efibootmgr --bootnext` with the firmware's `Windows Boot Manager` entry. It writes one firmware variable, which the firmware deletes after using it, and it does not mount or write to any EFI partition. The option is shown only if that entry exists. If there are several, the first active one in the boot order is used. The command only sets the variable, and the restart goes through Plasma, so that open programs can ask to save.

## Universal launcher

### Opening Windows and Android files without questions (2026-12-20)

The maintainer set this requirement for phase 3: double-clicking an `.exe`, `.msi` or `.apk` file opens the app with no menus or questions. A missing Wine bottle or Waydroid setup is created the first time with default values, and installers leave a shortcut in the app menu like any native app. The reason is that the goal of MedleyOS is a single desktop where Windows and Android apps behave like Linux apps; a dialog that asks which bottle or runner to use breaks that.

### One command, `medleyos-open` (2026-12-29)

All the logic is in `/usr/bin/medleyos-open` and its modules in `/usr/lib/medleyos/launcher`, in Python. The double click, the right click menu, the menu entries and the Installed Apps page only call it, so everything can be done and tested from a terminal. It runs while something is being installed or a program is open, and then ends: there is no service. It keeps one small file for each installed app in `~/.local/share/medleyos/apps`.

### What was learned from blendOS (2026-12-29)

blendOS (GPL-3.0-or-later) opens `.deb`, `.rpm`, `.pkg.tar.zst` and `.apk` files with a double click. A window asks for the container, which the user must have created before, and Android has to be turned on in its settings. It does not open `.exe` files. In each container, a process that never ends looks for new `.desktop` files and copies them to the user's menu, changing their `Exec` line.

The idea of installing in a Podman container and changing the `Exec` line is the same here. No code was reused: its license is not compatible with putting it under Apache 2.0, the process that never ends goes against using no resources when nothing is open, and here nobody has to choose or create a container.

### Own file types for `.exe` and AppImage (2026-12-29)

In the freedesktop.org list, these types derive from `application/x-executable`. With those, Dolphin asks "launch or cancel" before it looks at the default application, and warns about an AppImage without permission to run. KDE has a setting to skip the question, but it would also run any script with a double click. Instead, `medleyos.xml` defines two types that do not derive from it. The cost is that Dolphin does not show the icon inside each `.exe` file, and that another app that opens `.exe` files has to be chosen by hand in "Open With".

`set-file-associations.py` writes the defaults in `/etc/xdg/kde-mimeapps.list` and stops the image build if any type is opened by something else. What the user chooses in System Settings goes first.

### Windows programs: Bottles, and one shared bottle (2026-12-29)

Bottles instead of Wine directly. Bottles is already installed, downloads and updates its own Wine, DXVK and fonts, and shows the bottle to whoever wants to change something. A Wine package in the image would add hundreds of megabytes for everyone and tie its version to that of the system.

One bottle for all programs, called "MedleyOS". Lutris makes one for each game, because each has its own installation script, and Bottles leaves the choice to the user. Here nobody chooses anything, and a portable `.exe` does not say which program it belongs to. A new bottle takes minutes and more than 1 GB, and some programs need to find others, such as a plugin its editor. The cost is that a program can break the bottle for the rest: then it can be deleted from the Installed Apps page, and difficult programs can go in another bottle with "Open With".

Bottles runs in a Flatpak without access to the user's files. The launcher gives each run the folder of the file and the Documents, Downloads, Desktop, Pictures, Music and Videos folders, not the whole home folder. Flatpak closes everything when its first process ends, so the launcher keeps it open while there is a Wine process.

### Telling an installer from a portable program (2026-12-29)

By what it does. The launcher compares the shortcuts of the Start menu and the desktop of the bottle, and the list of installed programs in its registry, before and after running a file. New shortcuts mean that something was installed, and each one becomes a menu entry that opens the installed program. The format of the file (Inno Setup, NSIS, WiX and others are recognized) was not enough: many installers have no known mark, and some portable programs are packed with NSIS. So a mistake about the format cannot leave a program without its entry. An installer that leaves no shortcut leaves nothing in the menu either.

The window of the installer is shown, because that is where the user accepts the license and chooses. An `.msi` is installed with only a progress window and then opens. The launcher runs `msiexec` itself, because `bottles-cli` does not install this kind of file.

To uninstall, the launcher runs the uninstaller that the program registered, without its window when the format allows it, and checks that the program is gone before removing the entry. If there is none, only the entries are removed, and the files go when the bottle is deleted. The bottle is not deleted while Bottles or a Windows program is open.

### `.deb` and `.rpm` in one container each (2026-12-29)

One Ubuntu LTS container for all `.deb` files and one Fedora container, of the version of MedleyOS, for all `.rpm` files. One for each package would repeat hundreds of megabytes. When MedleyOS moves to another Fedora, the new packages go to a new container, and those installed before stay in the old one, which keeps working.

The menu entries are written by the launcher. `distrobox-export` copies every icon with a similar name and, when it undoes an export, deletes entries that it did not create. A package without a window leaves its commands in `~/.local/bin`, never in front of one of the system. When the last program of a container closes, the container is stopped.

### Containers without Distrobox's tools or optional packages (2026-12-29)

On a mechanical hard disk, the first `.deb` file took more than ten minutes. Measured in a virtual machine limited to the speed of one (110 operations and 130 MB per second), with the same small package, it went from 460 seconds to 244, of which 100 are the download of Ubuntu's image. The time after creating the container went from 340 seconds to 132. A second package with the dependencies of a code editor takes 86 seconds. The plain `ubuntu` image is smaller (22 seconds instead of 100), but then twice as many packages have to be installed and the total is worse.

- Distrobox installs about 60 packages in each new container: terminal tools, their manuals and their optional dependencies. The launcher skips that step (it creates `/.containersetupdone`, the file that Distrobox leaves when it ends) and installs a short list, `BASE`, together with the first package. If a program fails because something every desktop has is missing, add it there.
- The dependencies come without their recommended packages, which bring terminals, mail tools or sound servers that a container does not use. The packages that the program itself recommends are installed.
- `dpkg` does not wait for the disk after each file (`force-unsafe-io`) and skips manuals. A power cut in the middle can damage the container, not the system: it is deleted from the Installed Apps page and made again.
- The list of packages of Ubuntu is downloaded at most twice a day, and again if an installation fails.

A ready-made image with everything would save more, but it would have to be built, published and updated by this project.

### Sections of the application menu (2026-12-29)

Windows programs had no category, so Plasma put them in "Lost & Found", and Waydroid has a section with its own name. Now `/etc/xdg/menus/applications-merged/medleyos.menu` has a section for each system. The entries of the launcher carry the category of theirs, and the Android section uses the one of Waydroid, whose menu file is removed from the image. Programs from a `.deb` or `.rpm` stay in the section of their topic too, because their authors chose it. The menu entries of Flatpak apps belong to Flatpak and cannot be edited, so a menu file of the user names the ones opened from a file.

Apps that come with MedleyOS or from Discover are not in the Linux section: it would be a list of everything. Entries made by v3.0 are changed once, at the next login (`medleyos-menu-sections.service`).

### Downloads open with the default app, and "Set as Default and Open" (2026-12-29)

Firefox runs in Flatpak, and an app in Flatpak opens a file through xdg-desktop-portal, which asks which app to use until the same one has been chosen three times. No setting changes that. The question is a window of Plasma (`xdg-desktop-portal-kde`), the same one of "Open With" in Dolphin, so both changes are in that program: `open-with-default.patch` answers with the default app when there is one, and replaces KDE's check box with a button. An app that insists on asking gets the default too.

The program is compiled in a build stage from the source of the version in the base image. A separate program that answers instead of KDE's would not need compiling, but it would be one more process and could not change the window. If the patch does not apply to a new version of Plasma, the image keeps Fedora's program and the build shows a warning, because an old window is better than no updates.

### Android: without Google Apps and without a password the first time (2026-12-29)

The first `.apk` file downloads Android without Google Apps, because with them Google asks to register each device, and most `.apk` files do not need them. The version can be changed later in System Settings, and apps are kept.

Google Apps have a switch in System Settings > Android Apps, which can be used in both directions. Waydroid does not add or remove Google Apps: it downloads another whole Android and keeps the folder with the user's apps and data. So the switch asks first, with "Turn On Anyway" or "Turn Off Anyway", and says what happens: a download of more than 1 GB, open apps closed, apps and data kept, and, when turning them off, apps that need Google Apps not working and the Play Store and its session removed.

`medleyos-android setup` adds four things to `waydroid init`. If the download fails, it puts the previous version back in the configuration, because Waydroid writes the new one before downloading. "Download Again" really downloads, because Waydroid skips a version that is not newer. And it ends the user's Android session, and detaches Android's disk images, because Waydroid can leave both behind when its service stops, and then Android does not start. When Google Apps are turned off, it removes what they left in the user's Android data: the Play Store updates Google's apps by itself, those updates are saved with the user's apps, and in an Android without the rest of Google Apps the update of `com.google.android.gms` asks for a permission it no longer has and Android restarts forever while it starts. The list of packages is in `GOOGLE_PARTS`. Apps that the user installed are not touched, also if they are Google's.

`medleyos-android setup` needs root. Asking for a password in the middle of opening a file breaks "without questions", so there is a separate program, `medleyos-android-first-setup`, that the user in front of the computer can run without it. It accepts no options, downloads only from Waydroid's official server, and does nothing if Android is already set up. The most that another program could do with it is to download Android.

### `.rpm` on the system only from the right click menu (2026-12-29)

A package added with `rpm-ostree install` needs a restart, makes each update rebuild the system on this computer, blocks updates if it conflicts with the image, and with a kernel module makes Easy Anti-Cheat reject the computer. That is not something for a double click. The right click menu warns of the three things, more clearly if the package has a kernel module, and the launcher asks for the password with `pkexec`. rpm-ostree can ask by itself, but its service closes after a minute of waiting, and then the installation fails. `medleyos-update` keeps working with added packages because it uses `rpm-ostree upgrade`; `bootc upgrade` refuses.

### Risks accepted when opening files from the internet (2026-12-29)

A double click runs the file, also when it was just downloaded and also if it is an AppImage without permission to run, which the launcher adds. The usual warning would appear for every file, so people would accept it without reading it, and this was asked to work without questions. What limits the damage:

- Nothing runs as root on the system. Package scripts run as root only inside the container, which is the user's own outside of it. They can read and change the files of the user, because the home folder is shared so that the programs can open documents.
- Windows programs see some folders, not the whole home folder. If the file is directly in the home folder, they get only the file (2026-12-30; before, they got the whole folder).
- A program whose name pretends to be a document (`invoice.pdf.exe`, or with characters that reverse the text) is the only one that asks before running.
- Packages are not checked against any signature: a `.deb` or `.rpm` downloaded from a web page seldom has a known one.

This is the same risk as on Windows without SmartScreen, or as double clicking an installer on any system. A malicious program can take the user's files. Both READMEs warn about it at the top and explain in "Viruses and malware" what each kind of program can reach (2026-12-30). That table comes from the launcher, the Flathub permissions of Bottles and Steam, the compose file of WinBoat 0.9.0 and the container configuration of Waydroid: check it when any of them changes.

### Optional isolation and copies against viruses (2026-12-30)

`medleyos-protection` has two options: isolating the Windows programs and copying the home folders. They are off by default because the maintainer does not want everyone to pay for them in space and convenience.

Isolating Windows programs changes only the options of `flatpak run` each time (`permissions()` in `windows.py`), so the bottle stays the same, nothing else runs, and it can be turned on and off at any time. The exchange folder is drive W:, because Wine shows drives in every file window. The folder of the opened file is read-only: installers need the files next to them. It is not a sandbox against an attacker who escapes from Flatpak, and it does not stop programs of the same bottle from reaching each other.

The user can take installed programs out of the isolation (2026-12-30). All of them shared one bottle, where an isolated virus could change the files of a free program, or add itself to the registry keys that start programs with Wine, and then run with access to the documents. So a program that is taken out gets a copy of the bottle (`set_free()`), without what starts by itself. Isolated programs always run with the other bottles and the Wine of Bottles read-only (`protect_others()`), also before any program is taken out: a virus could change Wine and wait. Installing the program again in another bottle would be cleaner, but it loses its settings. A copy taken from a bottle with a virus has the virus, and the page says so. Malware written for this system in particular could still rename the folders of Bottles around those that are read-only.

The list shows each program and not each installation, because a user who looks for PuTTY does not know that it was installed as "PSFTP". It also has the programs installed from Bottles, read from the shortcuts and `bottle.yml` of each bottle (`all_programs()`). Nothing is saved until the user takes one out. Bottles has no permission for the documents, so those programs are isolated already. Giving them access in the settings of Flatpak would give it to all the bottles, so MedleyOS adds a menu entry that opens them with the documents and hides the one of Bottles. A bottle that the user made is not copied, because it is theirs and can be large. While its programs are out of the isolation, others of the same bottle, and any program opened from the window of Bottles, can still change it.

Programs that are not isolated have the home folder as drive H:. A tester did not know where Downloads was inside a Windows program: it is `Z:\var\home\name\Downloads`. The drive gives no more access, because it only shows the folders that `permissions()` allows, and isolated programs do not have it.

The copies are Btrfs snapshots of `/var/home`, a subvolume of its own in the default partitioning of Fedora Atomic. The alternatives were Snapper and btrbk, which need another package and a configuration for each computer, and cannot leave out folders unless they are turned into subvolumes, which means moving the user's games. Here root makes a snapshot in a folder closed to users, deletes from it what is left out, and makes it read-only. It never follows links while deleting, because users could point them to files of others. A copy expires by age and never because of a full disk, so a program cannot make the good copies disappear by filling it; new copies stop at 5 % of free space instead. The user can change the frequency, the duration and that limit, and delete copies, always with the administrator password: without it, malware with the permissions of the user could do the same. The two newest copies never expire, so that a computer that was off for a month does not lose them. A systemd timer starts the command with the lowest priority, and no process stays. Users cannot change or delete a copy. An administrator can, and so can programs that use Docker.

WinBoat 0.9 can only share the whole home folder or nothing, and it is nothing by default. Waydroid shares nothing. So neither has an option here. Linux programs from `.deb`, `.rpm` and AppImage files keep the whole home folder, by decision of the maintainer: malware for them is rare, and their users expect it.

### Optional antivirus with ClamAV (2026-12-30)

An antivirus of our own would need new virus samples every day, people who study them and servers to distribute the signatures. ClamAV has all that and is free. It detects less than commercial products, and the page says so. Scanning each file when it is opened was left out: loading the signatures takes 6 seconds on a fast server and more on a hard disk.

On Fedora 45 with ClamAV 1.4.7 (measured in GitHub Actions, one core), `clamscan` uses 985 MB of memory, 5 to 6 seconds to load the signatures, and about 2 minutes for 13,000 files of 2.1 GB, about 16 MB per second. For that reason:

- `clamscan`, which runs for each scan and ends, is the default. The user can choose `clamd`, which keeps the signatures in memory.
- The daily scan only takes the files whose change time is newer than the last scan, and ClamAV does not start if there are none. Once a week it takes all, because new signatures can recognize old files.
- It leaves out Steam, media files and the data files of some game engines, which would take hours and which no system runs.
- It has the lowest priority of processor and disk, and waits until the computer has been on for ten minutes.

`clamd` takes 7 seconds to load the signatures and then keeps 950 MB of memory. With it, scanning a small file takes 0.1 seconds instead of 5. It finds the same, because the engine, the signatures and the limits are the same. Scanning many files takes about the same time the first time: 13.6 seconds and 14.2 seconds for 1,200 files on one computer. `medleyos-antivirus-clamd.service` runs it in the user's session with the lowest priority, not the system service of Fedora. It waits until two minutes after the computer starts. While it is not ready, or if it fails, `clamscan` does the work. After an update it drops the old signatures before loading the new ones, so it never needs 2 GB.

Everything belongs to the user, also the signatures and the timers, so no part of it runs as root and it asks for no password. The cost is 110 MB for each user who turns it on. ClamAV reads hostile files, so running it as root would be a risk.

The programs take 30 MB in the image. The Fedora package `clamav-freshclam` also has more than 100 MB of signatures, which `install-antivirus.sh` deletes in the same layer.

Nothing is deleted or moved without asking, because ClamAV can be wrong. Before acting on a file, the command checks that its content is the one that was scanned. A file that the user restores or ignores is remembered by its content and is not reported again.

### When a program does not work (2026-12-29)

Wine does not say if a program worked. The launcher reads the file first and explains the cases that can never work: programs for ARM processors or for Windows 3, Android apps for other processors, packages for other architectures and damaged files. Otherwise, it takes as a failure that the program ends in less than 20 seconds, that Wine printed one of its known errors, and that nothing was installed. Then the notification offers WinBoat, if its Windows is installed. A program that opens a window with its own error is not detected.

WinBoat has no command to open a file. The launcher starts its container and opens the program with FreeRDP, with the same options as WinBoat 0.9.0. If a newer WinBoat changes them, `windows.py` has to follow.

The file reaches Windows through a FreeRDP drive with only its folder, which exists while the program is open (2026-12-31). Before, the launcher used the home folder that WinBoat can share, but that is off by default, so Windows could not find the file. Now it does not matter what the user chose, and files outside the home folder work too.

How it behaves with a real Windows 11 (2026-12-31), and what the launcher does about it:

- Windows accepts one connection at a time, and with a second one the programs of both disappear. The launcher closes the first connection before opening the second. The programs stay open in Windows and come back in the new connection. The drive of the first file does not, so the launcher copies the file to the temporary folder of Windows and opens the copy. A program with `.dll` files next to it needs its folder, and runs from the drive.
- Sometimes Windows accepts the connection but shows no window and does not run the program. The script that runs in Windows first writes a file in a second drive, which is an empty folder of `/run/user`. If that file does not appear, the launcher connects again.
- With `xfreerdp` 3.34.2, the window stops moving and changing size after it is dragged once, and it can be drawn cut on the right and at the bottom (2027-01-02). FreeRDP keeps waiting for the end of that drag and does not tell Windows the new size. Its other program, `sdl-freerdp`, is in the same Fedora package and passes the same test (three drags of the title, the corner and the right edge), so the launcher uses it. It also reacts a few pixels outside the edge, where `xfreerdp` needs the exact pixel. `xfreerdp` 3.35.1 passed the drags too, but Fedora does not have it yet and its edges are still one pixel wide. The windows that WinBoat opens from its own list still use `xfreerdp`, because WinBoat does not let you choose.
- `sdl-freerdp` runs on XWayland, as `xfreerdp` did, because on Wayland a window cannot choose its place: when the launcher connects again for a second program, the first one would come back somewhere else. `SDL_QUIT_ON_LAST_WINDOW_CLOSE=0` is for closing the last window from the desktop (Alt+F4, the panel): without it only the connection closes, and the program stays open in Windows and appears again the next time. Its own connection dialog is off, because the launcher already shows notifications.
- For a moment after a connection closes, Windows refuses the next one, or accepts it without running the program. The launcher waits two seconds between them (`CLOSING`): with the wait, 10 of 10 programs opened at the first try, one after another, in about 6 seconds, and without it 2 of 5 did not open at all. It also connects again when Windows answers that all its connections are in use.
- PowerShell leaves a black window over the programs, even with `-WindowStyle Hidden`. `conhost.exe --headless` runs it without one.
- Windows does not install `.msi` files from a remote desktop, and that is how WinBoat shows programs. The launcher sets the policy `EnableAdminTSRemote` in that Windows before running the installer.
- After installing Windows, its first session stays open inside the container. Windows asks there if another user can enter, nobody sees the question, and the connection closes after 30 seconds. Restarting that Windows once solves it for good. The notification has a button that restarts it and opens the file.

When something is missing, the notification says which step it is (Docker, the restart, WinBoat or its Windows) and its button opens the place where it is done. The first version had one text for all of them and always opened System Settings, where nothing was left to do if only Windows was missing.

### Libraries that a package does not declare (2026-12-31)

A `.deb` or `.rpm` lists the packages that it needs, but some forget those that every desktop has. Discord's does not list `libpulse0`: its voice module does not load, and it says that the installation is corrupt. The containers do not have a desktop, so `BASE` in `containers.py` adds the usual ones (sound, notifications, passwords and two of X11). Each container keeps the identifier of the `BASE` it was made with. When `BASE` changes, the launcher updates the container the next time that one of its programs is opened.

### A maximized Android app hides the others (2026-12-29)

The maximize button that Android draws, and F11, change the app to full screen inside Android. Android then stops drawing the rest, and their windows disappear until that app is closed or made smaller. It happens in the framework of Waydroid, which has no setting for it, so the Android Apps page and the README explain it. Removing the button was the alternative, and it also removes a useful function.

### Android takes its notifications with it when it closes (2026-12-29)

Waydroid copies the notifications of Android to the desktop, but it does not remove them when Android closes. Some apps also show theirs again every time Android starts: the download manager of Android does it with every finished download, so opening Android filled a corner of the screen.

`files/scripts/clean-waydroid-notifications.py` adds two calls to `notification_manager.py` of Waydroid at build time, to the class in `files/system/usr/lib/medleyos/waydroid_notifications.py`:

- When the Waydroid session ends, the notifications that it has on the desktop are closed.
- During the first three minutes of a session, a notification with the same app, title and text as one from an earlier session is not shown. New ones always are. For this, the SHA-256 sums of the last 200 are kept in `~/.local/state/medleyos/android-notifications`, never their text.
- Empty notifications, which Android uses only to group others, are not shown.

Clearing them inside Android was the alternative. It does not help when the computer is turned off with Android open, which is the usual case, and it depends on the internal numbers of each Android version. The build stops if Waydroid changes its file, instead of leaving the change out in silence.

### A MedleyOS group in System Settings (2026-12-29)

The pages of MedleyOS were spread over the groups of Plasma, and Docker, Android or the Wallpaper Engine integration could only be changed in the assistant or in a terminal. Now they are together, first in the list, and each part has a page. The assistant stays, because it is what a new user sees.

The pages have no logic. Five of them have no C++ of their own either: they share `files/src/common`, with the class that the assistant already used to run the `medleyos-*` commands.

### App icons: the original logo on a tile, chosen by the user (2026-12-30)

`medleyos-icons` gives the installed apps icons in the style of the Mosaic look. The maintainer asked for two ways, generating about three icons and searching for them, with the user choosing in both, and for icons that nobody can mistake for another app.

- No AI. Image models deform logos, and they need a download of several gigabytes and a powerful graphics card, or an external service. Instead, the logo is only scaled and placed on the tile, with a shadow. The first of the three tiles is the one that differs most from the border of the logo (distance in CIELAB); a tile that is too similar is replaced by another one or gets a halo. An icon that already is a full square or circle fills the tile with its own background. An app without an icon gets its initials.
- The user can also ask for more icons, up to 12, one for each tile, and design one: background color, size of the logo, shadow and relief (2026-12-31). The logo itself is still not changed, so the app is recognized in any of them: the size has limits, and a logo too similar to the chosen color gets the halo. Three icons is still the usual number, and the first three do not depend on how many are asked for.
- The search uses Iconify (sets of logos in color), Flathub and Papirus: they are free and need no account. SteamGridDB, for games, needs a personal key, so it is not used; Steam games already have an icon to generate from. Iconify asks not to abuse its public server, so there is one search for each press of the button. The page says what is sent and shows the license that each catalog gives.
- No logo of others is in the image. What is generated or found stays in the user's folder. Trademarks belong to their owners, whatever the license of the drawing.
- The icons are in a theme of the user, `medleyos-apps`, that inherits from the one in use. Turning them off is going back to that theme. Some menu entries have the path of a file (Android, Windows) or a general icon that other places also use; those entries get a name of their own and keep the original in `X-MedleyOS-Icon`. For an entry of the system, that is a copy in the user's folder, made again when the original changes.
- Waydroid writes its entries again each time that it starts. `medleyos-icons.path` notices it, and only runs while the icons are on. systemd watches the folders, so no process waits.
- PNG and not SVG: Qt does not apply `clipPath`, and the logos of others use more of SVG than Qt draws.

### Discover always shows the original icons (2026-12-31)

Discover uses the icon of the desktop theme when there is one with the name that the app or the category asks for, and the one of its catalog when not (`AppStreamUtils::iconForComponent`). With the MedleyOS icons or those chosen in App Icons, some came out changed and others not, both in the list of categories and among the apps.

- Only Discover goes back to the theme that ours inherits from (Breeze). The menu, the dock and the windows keep the chosen icons.
- Alternative: icons in our style for the whole catalog. It would mean thousands of images made or downloaded on each computer, and an app that is not installed yet is easier to recognize by its own icon.
- KDE reads the icon theme of one program from its own configuration file. `medleyos-discover` puts first in `XDG_CONFIG_DIRS` a folder with that file for that theme, and then starts Discover. The file has two names, `plasma-discoverrc` and `discoverrc`: in a Plasma session, Discover asks for its first icon before it changes its name, and KDE keeps the theme of that moment. Nothing is written in the user's folder, and with any other icon theme it does nothing.
- `set-discover-icons.sh` changes the menu entries of Discover at build time; the notice of updates and the links of apps use them too. The build fails if Fedora changes that entry. `plasma-discover` in a terminal still shows the mix.

## Desktop bridge

Windows programs that draw on the desktop (Lively Wallpaper, Rainmeter, docked bars) need parts of Explorer that Wine does not have, and then a way to tell Plasma that their windows are the wallpaper, a panel or a widget. These decisions are from phase 4. The code is in `files/src/medleyos_bridge/`, `files/system/usr/lib/medleyos/bridge/x11.py` and `launcher/bridge.py`.

### X11 first, not layer-shell (2026-12-31)

What was found in the source code of Wine 11.0 and 12.0-rc3 and of KWin 6.8:

- The Wayland driver of Wine only makes normal windows (`xdg_toplevel`) and subsurfaces. It has no layer-shell, so a program cannot be below the others or docked. The bridge uses the X11 driver, through XWayland, which is the default of Bottles.
- Wine has no `Progman` or `WorkerW` window. It keeps the list of docked bars (`SHAppBarMessage`), but does not tell the window manager; its source code has a note that says so. It only gives normal and dialog types to its X11 windows.
- KWin reads `_NET_WM_WINDOW_TYPE` whenever it changes. A window of type desktop goes to the layer of the desktop, one of type dock goes above the normal ones, and `_NET_WM_STATE_BELOW` puts it between the desktop and the normal windows. No window rule can change the type and no KWin script can either. Windows that Wine keeps from the window manager (override-redirect) are always on top.
- In a Wayland session KWin ignores the space that X11 windows reserve (`_NET_WM_STRUT`). Only a surface of layer-shell reserves it. Programs in a Flatpak sandbox can use layer-shell.

If the Wayland driver of Wine gets layer-shell, only `x11.py` and the marks have to change: what the programs look for (`Progman` and the rest) is the same.

### A program next to the others, not a patched Wine (2026-12-31)

`medleyos-bridge.exe` runs in the bottle and makes the windows of Explorer with documented functions of Windows. `x11.py` receives from it which X11 window is what, and sets the properties that KWin reads. For a docked bar, `wayland.py` also makes a transparent layer-shell surface of one pixel on the same edge, which reserves the space. It speaks the Wayland protocol by itself, in about 200 lines, because the sandbox of Bottles has no library for it in Python. The alternatives were:

- A patch for Wine: the cleanest result, but MedleyOS would have to build and publish its own Wine for Bottles with each version.
- Loading a library in each program (what wallpiper does with Wallpaper Engine): it depends on the inside of each program, and looks like malware to some of them.
- Only a KWin script or rule: they cannot give a window its type, as said above. A script is used for the order of the wallpapers (see below).

It depends on three details of Wine that are not documented: the property `__wine_x11_whole_window`, the message of the class `WineAppBar` and `ProcessWineMakeProcessSystem`. They are the same in Wine 9, 11 and 12. `.github/workflows/bridge.yml` runs three small programs with the Wine that Bottles installs, without the bridge (they must fail) and with it, in a virtual X11 server and in a Wayland session of KWin. Change the version there when Bottles changes its default runner. If a detail changes, the program opens without the bridge.

Projects studied: [wallpiper](https://github.com/ejalxndr/wallpiper) (MIT), [wallpaper-engine-kde-plugin](https://github.com/RainyPixel/wallpaper-engine-kde-plugin) (GPL 2.0) and [linux-wallpaperengine](https://github.com/Almamu/linux-wallpaperengine) (GPL 3.0). The three are only for Wallpaper Engine, which MedleyOS already plays with the second one, so there is nothing to send them. No code was copied from them, nor from Wine, Lively Wallpaper or Rainmeter, whose source was read to know what they ask Windows for. What would help everyone is in Wine: that its Explorer reserves the space of docked bars. It is not sent yet; the maintainer decides if someone does it, because Wine asks its contributors to sign with their name.

### How the bridge reaches the user (2026-12-31)

- `medleyos-open` and the entries of the application menu start it by themselves with the programs that need it. To know which ones, `launcher/bridge.py` looks once for the names `Progman`, `WorkerW` and `SHAppBarMessage` in the program and the libraries of its folder. Browsers and programs made with Electron or Qt also have them; for those the bridge does nothing visible.
- With other programs nothing runs. The bridge ends with the last program that uses it.
- It is on from the start, because it changes nothing until such a program is opened. `medleyos-bridge disable` turns it off.
- A program opened from the window of Bottles does not get the bridge. Bottles has no place to add it to every program without changing its files.

### What it does with the desktop (2026-12-31)

- Wallpapers: the last one opened wins. The window of the program covers the wallpaper of Plasma, also one of Wallpaper Engine, and nothing in the settings of Plasma changes. When the program closes, the one from before is there again. So there is no order of preference to choose.
- Order of the wallpapers: the desktop of Plasma and the window of the program are both of type desktop, in the same layer. KWin puts a new one at the bottom and raises that of Plasma with each click on it, so the wallpaper of the program was never seen (found on a real computer with v4.0; the tests had no desktop of Plasma until then). An X11 program cannot see the windows of Wayland, so `x11.py` cannot know when to go above again. The KWin script `medleyos-bridge` (`files/system/usr/share/kwin/scripts/`) does it. It is always loaded, but without such a wallpaper it only looks at the type of each new window. Alternative: the layer above, with `_NET_WM_STATE_BELOW`. It needs no script, but then the wallpaper would be in only one virtual desktop, and "Show Desktop" would hide it.
- Plasma's own desktop is one window with the wallpaper, the icons and its widgets. A Windows wallpaper covers the three, and clicks pass through it to Plasma. KWin does not let a program be between the wallpaper and the icons. MedleyOS shows no icons on the desktop by default.
- Bars: they start where the panels of Plasma end, so the top bar and the dock of Mosaic are never covered. The space of a bar is reserved as that of a panel, and maximized windows respect it. Each screen has its own space, also for a bar on the edge between two screens. Wine only knows one work area for all the screens, so a bar on a screen without panels can start as far from the edge as on the one that has them.
- KWin tells X11 programs about its panels only when the space changes, and XWayland can start after them. So `x11.py` reserves one pixel for a moment if Wine would not know about the panels. Maximized windows can move by one pixel and back.
- Widgets: a window without a title that a program sends below the desktop window stays above the wallpaper and below the other windows, and out of the dock. One that is not there, such as the skins of Rainmeter in the position "Normal", becomes a normal window without a title bar. Wine would keep it from KWin, and then it would be above everything. Menus and tips, which have no name or ask to be on top, are not touched.
- Virtual desktops: KWin 6 does not let an X11 window ask to be in all of them. Only those of type desktop are. So a wallpaper is in all, and a widget or a bar is where it was opened. The space of a bar is reserved in all.

### What was found with Rainmeter and Lively Wallpaper (2026-12-31)

Both were tried with soda 11.0-10, the Wine of Bottles, in a virtual X11 server. Four things that the test programs did not show are fixed in the bridge, and the test programs now do the same as them:

- The Wine of Valve, from which that of Bottles comes, takes away `_NET_WM_STATE_BELOW` when a program moves its window. `x11.py` asks for it again.
- Skins in the position "Normal" were above all the windows, as said above.
- No text was drawn. DirectWrite uses the font Tahoma when the one that a program asks for is missing, and Bottles does not have it where DirectWrite looks. The bridge copies there the Tahoma that comes with Wine, which is free (LGPL) and not that of Microsoft. All the programs of the bottle profit from it.
- Lively starts its video player minimized and then gives it a size. Wine ignores the size of a minimized window, so the bridge restores it. With several screens it uses the first one without a wallpaper, because the size that Lively asked for is lost.

What remains is missing in Wine: see [roadmap.md](roadmap.md), "Phase 4".

### The bridge opens no new way out of the bottle (2026-12-31)

`x11.py` runs inside the sandbox of Bottles, with the same permissions as the Windows program, and both talk through a pipe in the `/tmp` of the sandbox. Nothing of the bridge runs outside. The only folder added is `~/.local/share/medleyos/bridge`, read-only, with the program and the script. It works the same with isolated programs and with those that are not. Any program that uses X11 can already do what `x11.py` does.

### One bridge for the programs that are open (2027-01-01)

Programs that are open at the same time share a wineserver, so they share the desktop that the first one made, and with it the `x11.py` of its sandbox. Before, if that `x11.py` ended while another program kept Wine open, the bars, widgets and wallpapers opened later were normal windows until everything was closed. Now each program that starts asks the bridge to check that its `x11.py` answers, and if it does not, the one of the new program takes its place. `x11.py` also ignores Ctrl+C, and that of a program that does not need it ends with the program instead of staying open. The answer is a file next to the pipe, because Wine opens the pipe to read too and so it never finds it closed.

### Bars read where the panels are now (2027-01-02)

A bar goes next to the panel of Plasma, in the work area of the screen. Wine reads that area when its first program starts and not again, so with Rainmeter open since before, a bar covered a panel that had changed after it, or left a gap for one that hides now. `x11.py` keeps the current value of KWin in a file next to the pipe, and the bridge reads it when a program makes a bar.

A panel that hides does not reserve its space, so a bar takes the edge of the screen. There are two cases, and the KWin script `medleyos-bridge` looks after both, because only KWin knows where such a panel is:

- `bar hiding auto`: the bar stays on the edge, as in Windows with a taskbar that hides. The panel comes out when the mouse pushes that edge, above the bar. Without the script it came out behind and could not be used.
- `bar hiding dodge`: Plasma does not count a bar as a window to dodge, so the panel stayed below it. The script moves the bar next to the panel. `x11.py` then sees that the work area ends before the bar does and reserves the difference, or maximized windows would go below the bar. This last part only works with one monitor: `_NET_WORKAREA` does not say what each one has.

### Programs that change Explorer or control other windows (2026-12-31)

StartAllBack, ExplorerPatcher, TranslucentTB and Windhawk change the inside of Explorer, which is not in Wine and is not what draws the desktop here. FancyZones and AutoHotkey control the windows and the keyboard of all programs, and Wayland does not allow that to a program. Plasma has its own way of doing nearly all of it. The README has a table with the equivalents. No code was written for them: tiles and global shortcuts are already in Plasma, and a converter of AutoHotkey scripts would be neither small nor reliable.

## License

### Apache License 2.0 for everything in the repository (2026-12-19)

It is the license of the BlueBuild template the repository started from (the `LICENSE` file is the unmodified Apache License, Version 2.0). It also covers the theme, the logo and the wallpaper, so that a small project does not mix licenses.

### Windows and paid software are the user's responsibility (2026-12-19)

The image contains no Windows components and no paid software. Windows licenses (for WinBoat), games and any paid program are each user's responsibility, and the README and CONTRIBUTING.md say so.

## Project

### Claude can merge pull requests with a green build (2026-12-28)

Until then only the maintainer merged. Since 2026-12-28 Claude can merge a pull request when its build and checks pass, until the maintainer says otherwise. Nobody pushes directly to `main`.

### Everything in the repository in English, with README.es.md (2026-12-19)

MedleyOS is meant for anyone, not for one computer. Documentation, comments, docs file names and commit messages are in English. `README.es.md` is a Spanish translation of the README and must be kept in sync with it. Documentation is written for any computer; it does not describe the maintainers' own hardware.

## Build

### Installation ISOs built in GitHub Actions, with the MedleyOS name (2026-12-19)

The installer (Anaconda) takes the product name it shows from the os-release file of its own environment, which is a Fedora boot image, so ISOs made with `bluebuild generate-iso` say they are installing Fedora. `.github/workflows/build-iso.yml` calls JasonN3/build-container-installer, the tool `bluebuild generate-iso` uses, directly, so it can add `iso/medleyos-branding.tmpl`. That Lorax template changes only `NAME` and `PRETTY_NAME` in the installer environment; `ID` and `VARIANT_ID` stay, because Anaconda uses them to choose its Fedora Kinoite profile. The workflow runs by hand, keeps the ISOs as artifacts for 7 days and publishes them in a GitHub release. Release files must be smaller than 2 GiB, so larger ISOs are split into 1900 MiB parts with `split`, and the release notes explain how to join them with `cat` or `copy /b`. 

The maintainer chose to host whole ISOs on SourceForge instead (2026-12-19): it is free for open source projects, has no published quota, and many distributions use it for large ISOs. The workflow uploads with rsync over SSH (secret `SOURCEFORGE_SSH_KEY`, variables `SOURCEFORGE_USER` and `SOURCEFORGE_PROJECT`), and the GitHub release links to the files and carries the checksums. If those settings are missing, it falls back to split parts. Cloudflare R2, which Universal Blue uses, was the alternative; it needs a Cloudflare account and costs a little beyond its 10 GB free tier.

### ISOs always in parts on GitHub, and whole on SourceForge when it works (2026-12-23)

On 2026-12-23 the SourceForge project and account returned 404 a few hours after the first successful upload, for a reason not known yet, and the release that only linked there was left without downloads. The maintainer decided that every GitHub release carries the ISOs in parts, and that whole ISOs are uploaded to SourceForge as well once it works again. The workflow therefore treats SourceForge as optional: it skips the upload if the project page is not available, and a failure there does not stop the release. The README explains how to join the parts on Windows, macOS and Linux.

The `from_run` input publishes the ISOs of an earlier run without building them again. It is used to complete the release of 2026-12-23, and it can add the SourceForge links to a recent release later.

The release notes list the pull requests merged since the previous release (2026-12-28). The workflow takes them from the merge commits between both releases, so the title of each pull request is what users read.

### GitHub action `blue-build/github-action@v1.14` (2026-12-19)

The template used v1.13; the latest release on 2026-12-19 is v1.14.2. `v1.14` receives fixes within that version.

### Checks without a virtual machine (2026-12-24)

`.github/workflows/checks.yml` runs shellcheck, the tests in `tests/`, and validators for the polkit, `.desktop` and systemd files on every pull request. It takes about a minute, while the images take more than ten. The tests use Python's `unittest`, because the new commands are in Python and it needs no installation. New commands are written in Python instead of Bash when they parse something, so that the parsing can be tested with sample data.

What depends on the image (programs, libraries and services that must be there) is checked inside the image build instead, in `configure-services.sh` and `check-wallpaper-engine.sh`.
