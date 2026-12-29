// SPDX-License-Identifier: Apache-2.0
//
// Shows the wallpaper chosen in Wallpaper Engine inside the "Image" wallpaper
// type of Plasma, so that nobody has to change the type to go from one to the
// other. files/scripts/add-live-wallpapers.py adds it to that type.
//
// medleyos-wallpaper-engine selects the image package named below and writes
// the MedleyosLive setting, a JSON object with the settings of
// wallpaper-engine-kde-plugin. Choosing any other image hides it. While it is
// not in use, nothing of that plugin is loaded.

import QtQuick

Item {
    id: live

    required property Item wallpaperItem

    readonly property var configuration: wallpaperItem.configuration
    // While the settings are open, Plasma previews the image in PreviewImage.
    readonly property string image: configuration.PreviewImage !== "null"
        ? configuration.PreviewImage : configuration.Image
    readonly property string choice: configuration.MedleyosLive || ""
    readonly property bool active: choice !== "" && image.includes("/medleyos-wallpaper-engine")

    onActiveChanged: load()
    onChoiceChanged: load()
    Component.onCompleted: load()

    function load() {
        // "active" can still be the old value when "choice" has changed.
        if (!active || choice === "") {
            loader.source = "";
            return;
        }
        let settings;
        try {
            settings = JSON.parse(choice);
        } catch (error) {
            console.warn("MedleyosLive cannot be read:", error);
            return;
        }
        if (loader.item) {
            loader.item.settings.apply(settings);
        } else {
            loader.setSource("../../../com.github.catsout.wallpaperEngineKde/contents/ui/WallpaperView.qml",
                             { "wallpaper": wallpaperItem, "initialSettings": settings });
        }
    }

    Loader {
        id: loader
        anchors.fill: parent
    }
}
