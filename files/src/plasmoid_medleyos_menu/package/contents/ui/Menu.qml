// SPDX-License-Identifier: Apache-2.0
//
// The window of the menu: search, the three areas (or the results) and the
// session buttons.
import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import org.kde.coreaddons as KCoreAddons
import org.kde.kirigami as Kirigami
import org.kde.kirigamiaddons.components as KirigamiComponents
import org.kde.kitemmodels as KItemModels
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.extras as PlasmaExtras
import org.kde.plasma.plasmoid
import org.kde.plasma.private.kicker as Kicker
import "../code/origin.js" as Origin

Item {
    id: menu

    property bool open: false
    property var applet: null
    readonly property bool searching: search.text !== ""
    readonly property int unit: Kirigami.Units.gridUnit
    // [{ row, name, icon, favoriteId }] of each system.
    property var apps: ({ linux: [], windows: [], android: [] })

    signal closeRequested()

    Layout.minimumWidth: unit * 36
    Layout.minimumHeight: unit * 20
    Layout.preferredWidth: Math.max(unit * 36, Math.min(unit * 62, Screen.width * 0.9))
    Layout.preferredHeight: Math.max(unit * 20, Math.min(unit * 34, Screen.height * 0.7))

    function role(model, name) {
        return model.KItemModels.KRoleNames.role(name);
    }

    function value(model, row, name) {
        return model.data(model.index(row, 0), role(model, name));
    }

    // Puts each app in its area: the favorites first, in the user's order, and
    // then the others by name, which is the order of the model.
    function sort() {
        const sorted = { linux: [], windows: [], android: [] };
        const model = root.appsModel;
        if (model) {
            // By the file of the app, because a favorite can also be "the
            // default browser".
            const favorites = [];
            for (let row = 0; row < rootModel.favoritesModel.rowCount(); ++row) {
                favorites.push(String(value(rootModel.favoritesModel, row, "url")));
            }
            const place = url => {
                const found = favorites.indexOf(String(url));
                return found < 0 ? favorites.length : found;
            };
            for (let row = 0; row < model.rowCount(); ++row) {
                const id = value(model, row, "favoriteId");
                if (id) {
                    sorted[Origin.of(id)].push({
                        row,
                        place: place(value(model, row, "url")),
                        favoriteId: id,
                        name: value(model, row, "display") ?? "",
                        icon: value(model, row, "decoration"),
                    });
                }
            }
            for (const list of Object.values(sorted)) {
                list.sort((a, b) => a.place - b.place || a.row - b.row);
            }
        }
        apps = sorted;
    }

    function launch(model, row) {
        if (model.trigger(row, "", null)) {
            closeRequested();
        }
    }

    function focusZone(from, direction) {
        const zones = [linuxZone, windowsZone, androidZone];
        for (let next = zones.indexOf(from) + direction; next >= 0 && next < zones.length; next += direction) {
            if (zones[next].grid.count > 0) {
                zones[next].grid.forceActiveFocus();
                return;
            }
        }
    }

    onOpenChanged: {
        if (open) {
            search.text = "";
            for (const zone of [linuxZone, windowsZone, androidZone]) {
                zone.reset();
            }
            search.forceActiveFocus();
        }
    }
    Component.onCompleted: search.forceActiveFocus()

    // What is typed goes to the search box wherever the focus is.
    Keys.onPressed: event => {
        if (!search.activeFocus && event.text.trim() !== "" && !(event.modifiers & (Qt.ControlModifier | Qt.AltModifier))) {
            search.text += event.text;
            search.forceActiveFocus();
            event.accepted = true;
        }
    }

    QtObject {
        id: root

        property var appsModel: null
    }

    Kicker.RootModel {
        id: rootModel

        autoPopulate: false
        appletInterface: menu.applet
        flat: true
        sorted: true
        showSeparators: false
        showAllApps: true
        showAllAppsCategorized: false
        showRecentApps: false
        showRecentDocs: false
        showPowerSession: false

        onRefreshed: {
            root.appsModel = modelForRow(0);
            sortLater.restart();
        }
        Component.onCompleted: {
            favoritesModel.initForClient("org.medleyos.menu.favorites");
            if (!Plasmoid.configuration.favoritesAdded) {
                if (favoritesModel.count < 1) {
                    favoritesModel.portOldFavorites([
                        "preferred://browser",
                        "org.kde.dolphin.desktop",
                        "org.kde.discover.desktop",
                        "com.valvesoftware.Steam.desktop",
                        "com.usebottles.bottles.desktop",
                        "org.kde.konsole.desktop",
                        "systemsettings.desktop",
                    ]);
                }
                Plasmoid.configuration.favoritesAdded = true;
            }
            refresh();
        }
    }

    // Several changes come together when an app is installed: one sort is enough.
    Timer {
        id: sortLater
        interval: 50
        onTriggered: menu.sort()
    }

    component Watcher: Connections {
        function onModelReset() {
            sortLater.restart();
        }
        function onRowsInserted() {
            sortLater.restart();
        }
        function onRowsRemoved() {
            sortLater.restart();
        }
        function onRowsMoved() {
            sortLater.restart();
        }
    }

    Watcher {
        target: rootModel.favoritesModel
    }
    Watcher {
        target: root.appsModel
    }

    Kicker.RunnerModel {
        id: runnerModel
        query: search.text
        appletInterface: menu.applet
        mergeResults: true
        favoritesModel: rootModel.favoritesModel
        onRequestUpdateQuery: query => search.text = query
    }

    Kicker.SystemModel {
        id: systemModel
    }

    KCoreAddons.KUser {
        id: user
    }

    ContextMenu {
        id: contextMenu
        favoritesModel: rootModel.favoritesModel
        onCloseRequested: menu.closeRequested()
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: Kirigami.Units.smallSpacing
        spacing: Kirigami.Units.largeSpacing

        PlasmaExtras.SearchField {
            id: search

            Layout.fillWidth: true
            placeholderText: i18n("Search apps, files and settings")
            focus: true

            Keys.onDownPressed: menu.searching ? results.forceActiveFocus() : menu.focusZone(null, 1)
            Keys.onEscapePressed: {
                if (text !== "") {
                    text = "";
                } else {
                    menu.closeRequested();
                }
            }
            onAccepted: {
                if (menu.searching && results.count > 0) {
                    menu.launch(results.model, Math.max(0, results.currentIndex));
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: !menu.searching
            spacing: Kirigami.Units.largeSpacing

            component SystemZone: Zone {
                Layout.fillHeight: true
                Layout.fillWidth: true
                apps: menu.apps[origin]
                onLaunched: app => menu.launch(root.appsModel, app.row)
                onMenuRequested: (item, app) => contextMenu.show(
                    item, root.appsModel, app.row, app.favoriteId, menu.value(root.appsModel, app.row, "actionList"))
                onLeave: direction => menu.focusZone(this, direction)
                grid.Keys.onUpPressed: event => {
                    if (grid.currentIndex < columns) {
                        search.forceActiveFocus();
                    } else {
                        event.accepted = false;
                    }
                }
            }

            SystemZone {
                id: linuxZone
                Layout.preferredWidth: menu.unit * 30
                origin: "linux"
                title: i18n("Linux")
            }
            SystemZone {
                id: windowsZone
                Layout.preferredWidth: menu.unit * 16
                origin: "windows"
                title: i18n("Windows")
                emptyText: i18n("Double-click an .exe or .msi file to install a Windows app here.")
            }
            SystemZone {
                id: androidZone
                Layout.preferredWidth: menu.unit * 16
                origin: "android"
                title: i18n("Android")
                emptyText: i18n("Double-click an .apk file to install an Android app here.")
            }
        }

        PlasmaComponents.ScrollView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: menu.searching

            ListView {
                id: results

                clip: true
                boundsBehavior: Flickable.StopAtBounds
                // With mergeResults, the first row is the list with everything.
                model: menu.searching && runnerModel.count > 0 ? runnerModel.modelForRow(0) : null
                currentIndex: 0
                onCountChanged: currentIndex = 0
                highlightMoveDuration: 0

                delegate: ResultDelegate {
                    onLaunched: menu.launch(results.model, index)
                    onMenuRequested: contextMenu.show(this, results.model, index, favoriteId, actionList)
                }

                Keys.onUpPressed: event => {
                    if (currentIndex <= 0) {
                        search.forceActiveFocus();
                    } else {
                        event.accepted = false;
                    }
                }
                Keys.onReturnPressed: menu.launch(model, currentIndex)
                Keys.onEnterPressed: menu.launch(model, currentIndex)
                Keys.onMenuPressed: currentItem?.menuRequested()

                PlasmaExtras.PlaceholderMessage {
                    anchors.centerIn: parent
                    width: parent.width - menu.unit * 4
                    visible: results.count === 0 && !runnerModel.querying
                    iconName: "edit-none"
                    text: i18n("Nothing found")
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: Kirigami.Units.smallSpacing

            KirigamiComponents.Avatar {
                Layout.preferredWidth: Kirigami.Units.iconSizes.medium
                Layout.preferredHeight: Layout.preferredWidth
                Layout.rightMargin: Kirigami.Units.smallSpacing
                name: user.fullName || user.loginName
                source: user.faceIconUrl
            }
            PlasmaComponents.Label {
                Layout.fillWidth: true
                elide: Text.ElideRight
                font.weight: Font.Bold
                textFormat: Text.PlainText
                text: user.fullName || user.loginName
            }

            Repeater {
                model: systemModel
                delegate: PlasmaComponents.ToolButton {
                    required property int index
                    required property var model

                    // "Save session" and "Switch user" are in the lock screen
                    // and in System Settings.
                    visible: ["lock-screen", "logout", "suspend", "reboot", "shutdown"].includes(model.favoriteId)
                    display: PlasmaComponents.AbstractButton.IconOnly
                    icon.name: model.decoration
                    text: model.display
                    onClicked: {
                        menu.closeRequested();
                        systemModel.trigger(index, "", null);
                    }

                    PlasmaComponents.ToolTip.text: text
                    PlasmaComponents.ToolTip.visible: hovered
                    PlasmaComponents.ToolTip.delay: Kirigami.Units.toolTipDelay
                }
            }
        }
    }
}
