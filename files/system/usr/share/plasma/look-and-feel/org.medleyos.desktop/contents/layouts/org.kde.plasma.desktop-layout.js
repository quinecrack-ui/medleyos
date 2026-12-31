// MedleyOS desktop layout for Plasma 6 ("Mosaic").
// Plasma runs this script the first time a user logs in and when the layout
// is reset from the global theme. `medleyos-appearance desktop mosaic` runs it
// too, after removing the panels that the user has.
// API reference: https://develop.kde.org/docs/plasma/scripting/

// Wallpaper on every desktop of the current activity. medleyos-appearance adds
// a function that says which ones have a wallpaper that the user chose.
var desktopsArray = desktopsForActivity(currentActivity());
for (var j = 0; j < desktopsArray.length; j++) {
    if (typeof keepsWallpaper === "function" && keepsWallpaper(desktopsArray[j])) {
        continue;
    }
    desktopsArray[j].wallpaperPlugin = "org.kde.image";
    desktopsArray[j].currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    desktopsArray[j].writeConfig("Image", "file:///usr/share/wallpapers/MedleyOSMosaic/");
}

// Top bar: the app in use, system tray and clock.
var bar = new Panel;
bar.location = "top";
bar.floating = false;
bar.opacity = "opaque"; // easier to read, and nothing to blur
bar.height = 2 * Math.ceil(gridUnit * 1.7 / 2);

bar.addWidget("org.medleyos.activeapp");
bar.addWidget("org.kde.plasma.panelspacer");
bar.addWidget("org.kde.plasma.systemtray");
var clock = bar.addWidget("org.kde.plasma.digitalclock");
clock.currentConfigGroup = ["Appearance"];
clock.writeConfig("showDate", true);
clock.writeConfig("dateDisplayFormat", 1); // beside the time
clock.writeConfig("dateFormat", "custom");
clock.writeConfig("customDateFormat", "ddd d MMM");

// Dock: as wide as what it holds, in the middle of the bottom edge.
var dock = new Panel;
dock.location = "bottom";
dock.floating = true;
dock.opacity = "opaque";
dock.alignment = "center";
dock.lengthMode = "fit";
dock.height = 2 * Math.ceil(gridUnit * 3.4 / 2);

// Application menu with an area for Linux, Windows and Android.
dock.addWidget("org.medleyos.menu");

// Icons-only task manager with pinned basics:
// browser, files, Steam, Bottles, Discover, terminal and settings.
var tasks = dock.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", [
    "preferred://browser",
    "applications:org.kde.dolphin.desktop",
    "applications:com.valvesoftware.Steam.desktop",
    "applications:com.usebottles.bottles.desktop",
    "applications:org.kde.discover.desktop",
    "applications:org.kde.konsole.desktop",
    "applications:systemsettings.desktop"
].join(","));
