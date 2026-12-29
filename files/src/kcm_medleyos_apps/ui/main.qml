// SPDX-License-Identifier: Apache-2.0
//
// Installed Apps page in System Settings > MedleyOS: what medleyos-open
// installed, with a button to uninstall each app, and the space that Windows
// programs and containers use when no app needs them.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import org.medleyos.settings

KCM.ScrollViewKCM {
    id: root

    property var apps: []
    property var places: []
    property var chosen: null

    readonly property bool busy: change.running

    function kindName(kind) {
        switch (kind) {
        case "windows":
            return i18n("Windows");
        case "android":
            return i18n("Android");
        case "deb":
            return i18n("Ubuntu package (.deb)");
        case "rpm":
            return i18n("Fedora package (.rpm)");
        case "flatpak":
            return i18n("Flatpak");
        default:
            return i18n("Package added to the system");
        }
    }

    function kindIcon(kind) {
        switch (kind) {
        case "windows":
            return "application-x-ms-dos-executable";
        case "android":
            return "waydroid";
        case "system":
            return "computer";
        default:
            return "package-x-generic";
        }
    }

    function placeText(place) {
        switch (place) {
        case "windows":
            return i18n("No app uses the space of Windows programs.");
        case "ubuntu":
            return i18n("No app uses the Ubuntu container.");
        default:
            return i18n("No app uses the Fedora container.");
        }
    }

    Command {
        id: list
        program: "medleyos-open"
        Component.onCompleted: run(["list", "--machine"])
        onSucceeded: {
            root.apps = all("app").map(line => {
                const fields = line.split("|");
                return { id: fields[0], kind: fields[1], name: fields[2], icon: fields[3] };
            });
            root.places = all("place").map(line => {
                const fields = line.split("|");
                return { name: fields[0], size: Number(fields[1]), used: fields[2] === "yes" };
            }).filter(place => !place.used);
        }
    }

    Command {
        id: change
        program: "medleyos-open"
        onFinished: list.run(["list", "--machine"])
    }

    header: ColumnLayout {
        spacing: Kirigami.Units.smallSpacing

        QQC2.Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: i18n("Apps that you installed by opening a file. Those from Discover are in Discover.")
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            visible: list.errorText !== "" || change.errorText !== ""
            text: list.errorText || change.errorText
        }
    }

    view: ListView {
        id: view
        clip: true
        model: root.apps

        delegate: QQC2.ItemDelegate {
            id: delegate
            required property var modelData

            width: ListView.view.width
            hoverEnabled: false
            down: false

            contentItem: RowLayout {
                spacing: Kirigami.Units.largeSpacing

                Kirigami.Icon {
                    implicitWidth: Kirigami.Units.iconSizes.medium
                    implicitHeight: implicitWidth
                    source: delegate.modelData.icon || root.kindIcon(delegate.modelData.kind)
                    fallback: root.kindIcon(delegate.modelData.kind)
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 0

                    QQC2.Label {
                        Layout.fillWidth: true
                        text: delegate.modelData.name
                        textFormat: Text.PlainText
                        elide: Text.ElideRight
                    }

                    QQC2.Label {
                        Layout.fillWidth: true
                        text: root.kindName(delegate.modelData.kind)
                        elide: Text.ElideRight
                        opacity: 0.75
                        font: Kirigami.Theme.smallFont
                    }
                }

                QQC2.Button {
                    text: i18n("Uninstall")
                    icon.name: "edit-delete"
                    enabled: !root.busy && !list.running
                    Accessible.name: i18n("Uninstall %1", delegate.modelData.name)
                    onClicked: {
                        root.chosen = delegate.modelData;
                        dialog.open();
                    }
                }
            }
        }

        Kirigami.PlaceholderMessage {
            anchors.centerIn: parent
            width: parent.width - Kirigami.Units.gridUnit * 4
            visible: view.count === 0 && !list.running
            text: i18n("Nothing installed yet")
            explanation: i18n("Open a Windows, Android or Linux file with a double click, and what it installs will be here.")
        }
    }

    footer: ColumnLayout {
        spacing: Kirigami.Units.smallSpacing

        RowLayout {
            visible: change.running
            QQC2.BusyIndicator {
                running: change.running
            }
            QQC2.Label {
                Layout.fillWidth: true
                text: i18n("Working…")
            }
        }

        Repeater {
            model: root.places

            RowLayout {
                id: place
                required property var modelData

                QQC2.Label {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    text: root.placeText(place.modelData.name)
                          + (place.modelData.size > 0 ? " " + i18n("It takes %1.", Qt.locale().formattedDataSize(place.modelData.size)) : "")
                }

                QQC2.Button {
                    text: i18n("Free the Space…")
                    icon.name: "edit-clear-all"
                    enabled: !root.busy
                    onClicked: {
                        root.chosen = place.modelData;
                        cleanDialog.open();
                    }
                }
            }
        }
    }

    Kirigami.PromptDialog {
        id: dialog
        title: i18n("Uninstall %1?", root.chosen?.name ?? "")
        subtitle: root.chosen?.kind === "system" ? i18n("It is part of the system, so the computer has to be restarted to finish.")
                                                 : i18n("Its menu entry is removed too.")
        standardButtons: Kirigami.Dialog.NoButton
        customFooterActions: [
            Kirigami.Action {
                text: i18n("Uninstall")
                icon.name: "edit-delete"
                onTriggered: {
                    dialog.close();
                    change.run(["remove", root.chosen.id]);
                }
            },
            Kirigami.Action {
                text: i18n("Cancel")
                icon.name: "dialog-cancel"
                onTriggered: dialog.close()
            }
        ]
    }

    Kirigami.PromptDialog {
        id: cleanDialog
        title: i18n("Free the Space")
        subtitle: root.chosen?.name === "windows" ? i18n("The bottle of Windows programs and the files that they saved in it are deleted. It is created again the next time that you open a Windows program.")
                                                  : i18n("The container is deleted. It is created again the next time that you open one of these packages.")
        standardButtons: Kirigami.Dialog.NoButton
        customFooterActions: [
            Kirigami.Action {
                text: i18n("Delete")
                icon.name: "edit-delete"
                onTriggered: {
                    cleanDialog.close();
                    change.run(["clean", root.chosen.name]);
                }
            },
            Kirigami.Action {
                text: i18n("Cancel")
                icon.name: "dialog-cancel"
                onTriggered: cleanDialog.close()
            }
        ]
    }
}
