// Disposición del escritorio MedleyOS para Plasma 6.
// Plasma ejecuta este script la primera vez que un usuario inicia sesión
// (y al restablecer la disposición desde el tema global).
// Referencia de la API: https://develop.kde.org/docs/plasma/scripting/

// Fondo de pantalla en todos los escritorios de la actividad actual.
var desktopsArray = desktopsForActivity(currentActivity());
for (var j = 0; j < desktopsArray.length; j++) {
    desktopsArray[j].wallpaperPlugin = "org.kde.image";
    desktopsArray[j].currentConfigGroup = ["Wallpaper", "org.kde.image", "General"];
    desktopsArray[j].writeConfig("Image", "file:///usr/share/wallpapers/MedleyOS/");
}

// Un único panel flotante abajo.
var panel = new Panel;
panel.location = "bottom";
panel.floating = true;
panel.height = 2 * Math.ceil(gridUnit * 2.5 / 2);

// En monitores muy anchos el panel no pasa del ancho de uno 21:9.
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

// Menú de aplicaciones con el logo de MedleyOS.
var kickoff = panel.addWidget("org.kde.plasma.kickoff");
kickoff.currentConfigGroup = ["General"];
kickoff.writeConfig("icon", "medleyos-logo");

// Barra de tareas de solo iconos, con accesos fijos a lo básico:
// navegador, archivos, Steam, Bottles, Discover y terminal.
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
