// MedleyOS desktop layout for Plasma 6.
// Plasma runs this script the first time a user logs in (and when the
// layout is reset from the global theme).
// API reference: https://develop.kde.org/docs/plasma/scripting/

// Wallpaper on every desktop of the current activity.
var desktopsArray = desktopsForActivity(currentActivity());
for (var j = 0; j < desktopsArray.length; j++) {
    desktopsArray[j].wallpaperPlugin = "org.kde.image";
    desktopsArray[j].currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    desktopsArray[j].writeConfig("Image", "file:///usr/share/wallpapers/MedleyOS/");
}

// A single floating panel at the bottom.
var panel = new Panel;
panel.location = "bottom";
panel.floating = true;
panel.height = 2 * Math.ceil(gridUnit * 2.5 / 2);

// On very wide monitors the panel is no wider than a 21:9 screen.
var maximumAspectRatio = 21 / 9;
if (panel.formFactor === "horizontal") {
    var geo = screenGeometry(panel.screen);
    var maximumWidth = Math.ceil(geo.height * maximumAspectRatio);
    if (geo.width > maximumWidth) {
        panel.alignment = "center";
        panel.minimumLength = maximumWidth;
        panel.maximumLength = maximumWidth;
    }
}

// Application menu with the MedleyOS logo.
var kickoff = panel.addWidget("org.kde.plasma.kickoff");
kickoff.currentConfigGroup = ["General"];
kickoff.writeConfig("icon", "medleyos-logo");

// Icons-only task manager with pinned basics:
// browser, files, Steam, Bottles, Discover and terminal.
var tasks = panel.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", [
    "preferred://browser",
    "applications:org.kde.dolphin.desktop",
    "applications:com.valvesoftware.Steam.desktop",
    "applications:com.usebottles.bottles.desktop",
    "applications:org.kde.discover.desktop",
    "applications:org.kde.konsole.desktop"
].join(","));

panel.addWidget("org.kde.plasma.marginsseparator");
panel.addWidget("org.kde.plasma.systemtray");
panel.addWidget("org.kde.plasma.digitalclock");
panel.addWidget("org.kde.plasma.showdesktop");
