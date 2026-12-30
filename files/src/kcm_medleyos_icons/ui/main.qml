// SPDX-License-Identifier: Apache-2.0
//
// App Icons page in System Settings > MedleyOS, which also opens as an app from
// the application menu: the installed apps, and for each one the icons that
// medleyos-icons draws or finds, for the user to choose.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import org.medleyos.settings

KCM.GridViewKCM {
    id: root

    property var apps: []
    property var chosen: null
    property var options: []

    readonly property bool busy: change.running || list.running
    readonly property bool anyChosen: apps.some(app => app.changed)
    readonly property bool allChosen: apps.every(app => app.changed)

    function fileUrl(path) {
        return path ? "file://" + path.split("/").map(encodeURIComponent).join("/") : "";
    }

    function optionName(text) {
        switch (text) {
        case "whole":
            return i18n("Its own background");
        case "light":
            return i18n("Light");
        case "dark":
            return i18n("Dark");
        case "color":
            return i18n("With its color");
        case "amber":
            return i18n("Amber");
        case "sky":
            return i18n("Blue");
        default:
            // The source and the license of an icon from the internet.
            return text;
        }
    }

    component Picture: Image {
        property string file
        property int size: Kirigami.Units.iconSizes.huge

        width: size
        height: size
        sourceSize: Qt.size(size * Screen.devicePixelRatio, size * Screen.devicePixelRatio)
        fillMode: Image.PreserveAspectFit
        asynchronous: true
        cache: false
        source: root.fileUrl(file)
    }

    Command {
        id: list
        program: "medleyos-icons"
        Component.onCompleted: run(["list", "--machine"])
        onSucceeded: {
            root.apps = all("app").map(line => {
                const fields = line.split("|");
                return { id: fields[0], name: fields[1], file: fields[2], changed: fields[3] === "yes" };
            });
        }
    }

    Command {
        id: change
        program: "medleyos-icons"
        onFinished: list.run(["list", "--machine"])
    }

    // "generate" and "search".
    Command {
        id: find
        program: "medleyos-icons"
        onValuesChanged: root.options = all("option").map(line => {
            const fields = line.split("|");
            return { number: fields[0], file: fields[1], text: fields[2] };
        })
    }

    implicitWidth: Kirigami.Units.gridUnit * 48
    implicitHeight: Kirigami.Units.gridUnit * 36

    headerPaddingEnabled: true
    header: ColumnLayout {
        spacing: Kirigami.Units.smallSpacing

        QQC2.Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: i18n("Choose an app to give it an icon in the style of MedleyOS. Its logo stays the same; what changes is the background, the light and the shadow.")
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            visible: text !== ""
            text: list.errorText || change.errorText
        }

        RowLayout {
            spacing: Kirigami.Units.largeSpacing

            QQC2.Switch {
                text: i18n("Show the chosen icons")
                enabled: !root.busy && root.anyChosen
                checked: list.values.on === "yes"
                onToggled: change.run([checked ? "on" : "off"])
            }

            Item {
                Layout.fillWidth: true
            }

            QQC2.BusyIndicator {
                visible: change.running
                implicitHeight: allButton.implicitHeight
                implicitWidth: implicitHeight
            }

            QQC2.Label {
                visible: change.running && change.values.total !== undefined
                text: i18n("%1 of %2", change.values.done ?? 0, change.values.total ?? 0)
            }

            QQC2.Button {
                id: allButton
                text: i18n("Generate for All…")
                icon.name: "tools-wizard"
                enabled: !root.busy && root.apps.length > 0 && !root.allChosen
                onClicked: allDialog.open()
            }
        }
    }

    view.model: root.apps
    view.implicitCellWidth: Kirigami.Units.gridUnit * 8
    view.implicitCellHeight: Kirigami.Units.gridUnit * 7

    view.delegate: QQC2.ItemDelegate {
        id: delegate
        required property var modelData

        width: GridView.view.cellWidth
        height: GridView.view.cellHeight
        enabled: !change.running
        Accessible.name: modelData.name
        Accessible.description: modelData.changed ? i18n("It has a chosen icon") : i18n("It has its own icon")

        contentItem: ColumnLayout {
            spacing: Kirigami.Units.smallSpacing

            Picture {
                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: size
                Layout.preferredHeight: size
                file: delegate.modelData.file

                Kirigami.Icon {
                    anchors.fill: parent
                    visible: parent.file === "" || parent.status === Image.Error
                    source: "application-x-executable"
                }
            }

            QQC2.Label {
                Layout.fillWidth: true
                Layout.fillHeight: true
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignTop
                text: delegate.modelData.name
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                maximumLineCount: 2
                elide: Text.ElideRight
            }
        }

        onClicked: {
            root.chosen = modelData;
            root.options = [];
            words.text = modelData.name;
            appDialog.open();
        }
    }

    Kirigami.PlaceholderMessage {
        parent: root.view
        anchors.centerIn: parent
        visible: root.apps.length === 0 && !list.running && list.errorText === ""
        text: i18n("There are no apps in the menu")
    }

    Kirigami.Dialog {
        id: appDialog
        title: root.chosen?.name ?? ""
        padding: Kirigami.Units.largeSpacing
        preferredWidth: Kirigami.Units.gridUnit * 28
        standardButtons: Kirigami.Dialog.NoButton
        customFooterActions: [
            Kirigami.Action {
                text: i18n("Use Its Own Icon")
                icon.name: "edit-undo"
                visible: root.chosen?.changed ?? false
                onTriggered: {
                    appDialog.close();
                    change.run(["restore", root.chosen.id]);
                }
            },
            Kirigami.Action {
                text: i18n("Close")
                icon.name: "dialog-close"
                onTriggered: appDialog.close()
            }
        ]

        ColumnLayout {
            spacing: Kirigami.Units.largeSpacing

            RowLayout {
                spacing: Kirigami.Units.largeSpacing

                Picture {
                    Layout.preferredWidth: size
                    Layout.preferredHeight: size
                    file: root.chosen?.file ?? ""
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: Kirigami.Units.smallSpacing

                    QQC2.Button {
                        Layout.fillWidth: true
                        text: i18n("Generate 3 Icons")
                        icon.name: "tools-wizard"
                        enabled: !find.running
                        onClicked: find.run(["generate", root.chosen.id, "--machine"])
                    }

                    RowLayout {
                        QQC2.TextField {
                            id: words
                            Layout.fillWidth: true
                            maximumLength: 60
                            Accessible.name: i18n("Words to search for")
                            onAccepted: searchButton.clicked()
                        }

                        QQC2.Button {
                            id: searchButton
                            text: i18n("Search the Internet")
                            icon.name: "search"
                            enabled: !find.running && words.text.trim() !== ""
                            // The space keeps a word that starts with "-" from being an option.
                            onClicked: if (enabled) {
                                find.run(["search", root.chosen.id, " " + words.text.trim(), "--machine"]);
                            }
                        }
                    }
                }
            }

            QQC2.Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                font: Kirigami.Theme.smallFont
                opacity: 0.75
                text: i18n("Icons are generated on this computer. A search sends the words that you see to Iconify, Flathub and GitHub. The logos belong to their owners.")
            }

            Kirigami.InlineMessage {
                Layout.fillWidth: true
                type: Kirigami.MessageType.Information
                visible: text !== "" && !find.running
                text: find.errorText
            }

            QQC2.BusyIndicator {
                Layout.alignment: Qt.AlignHCenter
                visible: find.running && root.options.length === 0
            }

            QQC2.Label {
                visible: root.options.length > 0
                text: i18n("Choose the one that you want:")
            }

            Flow {
                Layout.fillWidth: true
                spacing: Kirigami.Units.smallSpacing

                Repeater {
                    model: root.options

                    QQC2.ItemDelegate {
                        id: option
                        required property var modelData

                        width: Kirigami.Units.gridUnit * 8
                        // Only when all are ready: `use` reads two files of each one.
                        enabled: !find.running
                        Accessible.name: root.optionName(modelData.text)

                        contentItem: ColumnLayout {
                            Picture {
                                Layout.alignment: Qt.AlignHCenter
                                Layout.preferredWidth: size
                                Layout.preferredHeight: size
                                size: Kirigami.Units.iconSizes.enormous * 0.75
                                file: option.modelData.file
                            }

                            QQC2.Label {
                                Layout.fillWidth: true
                                horizontalAlignment: Text.AlignHCenter
                                text: root.optionName(option.modelData.text)
                                textFormat: Text.PlainText
                                font: Kirigami.Theme.smallFont
                                wrapMode: Text.Wrap
                                maximumLineCount: 3
                                elide: Text.ElideRight
                            }
                        }

                        onClicked: {
                            appDialog.close();
                            change.run(["use", root.chosen.id, modelData.number]);
                        }
                    }
                }
            }
        }
    }

    Kirigami.PromptDialog {
        id: allDialog
        title: i18n("Generate for All")
        subtitle: i18n("Each app without a chosen icon gets the generated one that is seen best. You can change any of them later, or go back to its own icon.")
        standardButtons: Kirigami.Dialog.NoButton
        customFooterActions: [
            Kirigami.Action {
                text: i18n("Generate")
                icon.name: "tools-wizard"
                onTriggered: {
                    allDialog.close();
                    change.run(["all"]);
                }
            },
            Kirigami.Action {
                text: i18n("Cancel")
                icon.name: "dialog-cancel"
                onTriggered: allDialog.close()
            }
        ]
    }
}
