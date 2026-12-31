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
import org.kde.kquickcontrols as KQuickControls
import org.medleyos.cards
import org.medleyos.settings

KCM.GridViewKCM {
    id: root

    property var apps: []
    property var chosen: null
    property var options: []
    // The icon that the user designs, instead of the generated ones.
    property bool designing: false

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
        case "color2":
            return i18n("With its color, another tone");
        case "teal":
            return i18n("Teal");
        case "green":
            return i18n("Green");
        case "purple":
            return i18n("Purple");
        case "pink":
            return i18n("Pink");
        case "red":
            return i18n("Red");
        case "navy":
            return i18n("Navy blue");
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

    // "custom", for the preview. A change while it draws waits for its end.
    Command {
        id: design
        program: "medleyos-icons"

        property bool again: false
        // Without a color, the command proposes one for the logo.
        property string color
        readonly property bool ready: !running && !again && !delay.running && preview.file !== ""

        function start() {
            preview.file = "";
            color = "";
            sizeSlider.value = 100;
            shadowSwitch.checked = true;
            reliefSwitch.checked = true;
            draw();
        }

        function draw() {
            if (running) {
                again = true;
                return;
            }
            again = false;
            const yes = on => on ? "yes" : "no";
            run(["custom", root.chosen.id, ...(color ? [color] : []), "size=" + Math.round(sizeSlider.value),
                 "shadow=" + yes(shadowSwitch.checked), "relief=" + yes(reliefSwitch.checked), "--machine"]);
        }

        onSucceeded: {
            color = color || values.color;
            // The file has the same name each time: this reads it again.
            preview.file = "";
            preview.file = all("option")[0].split("|")[1];
        }
        onFinished: if (again && root.designing) {
            draw();
        }
    }

    Timer {
        id: delay
        interval: 150
        onTriggered: design.draw()
    }

    implicitWidth: Kirigami.Units.gridUnit * 48
    implicitHeight: Kirigami.Units.gridUnit * 36

    header: SettingsColumn {
        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            visible: text !== ""
            text: list.errorText || change.errorText
        }

        Section {
            text: i18n("Choose an app to give it an icon in the style of MedleyOS. Its logo stays the same; what changes is the background, the light and the shadow.")

            SwitchOption {
                text: i18n("Show the chosen icons")
                enabled: !root.busy && root.anyChosen
                checked: list.values.on === "yes"
                onToggled: change.run([checked ? "on" : "off"])
            }

            Option {
                text: i18n("Apps without a chosen icon")
                detail: change.running && change.values.total !== undefined ? i18n("%1 of %2", change.values.done ?? 0, change.values.total ?? 0) : ""

                QQC2.BusyIndicator {
                    visible: change.running
                    running: visible
                }

                QQC2.Button {
                    text: i18n("Generate for All…")
                    icon.name: "tools-wizard"
                    enabled: !root.busy && root.apps.length > 0 && !root.allChosen
                    onClicked: allDialog.open()
                }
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
            root.designing = false;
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
                text: i18n("Use This Icon")
                icon.name: "dialog-ok-apply"
                visible: root.designing
                enabled: design.ready
                onTriggered: {
                    appDialog.close();
                    change.run(["use", root.chosen.id, "1"]);
                }
            },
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

                    RowLayout {
                        QQC2.Button {
                            Layout.fillWidth: true
                            text: i18n("Generate Icons")
                            icon.name: "tools-wizard"
                            enabled: !find.running && !design.running
                            onClicked: {
                                root.designing = false;
                                find.run(["generate", root.chosen.id, count.currentText, "--machine"]);
                            }
                        }

                        QQC2.ComboBox {
                            id: count
                            implicitContentWidthPolicy: QQC2.ComboBox.WidestText
                            model: ["3", "6", "9", "12"]
                            Accessible.name: i18n("How many icons to generate")
                            QQC2.ToolTip.text: Accessible.name
                            QQC2.ToolTip.visible: hovered
                            QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                        }

                        QQC2.Button {
                            Layout.fillWidth: true
                            text: i18n("Design My Own")
                            icon.name: "color-management"
                            checked: root.designing
                            enabled: !find.running && !design.running
                            onClicked: {
                                root.options = [];
                                root.designing = true;
                                design.start();
                            }
                        }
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
                            enabled: !find.running && !design.running && words.text.trim() !== ""
                            // The space keeps a word that starts with "-" from being an option.
                            onClicked: if (enabled) {
                                root.designing = false;
                                find.run(["search", root.chosen.id, " " + words.text.trim(), "--machine"]);
                            }
                        }
                    }
                }
            }

            QQC2.Label {
                Layout.fillWidth: true
                visible: !root.designing
                wrapMode: Text.WordWrap
                font: Kirigami.Theme.smallFont
                opacity: 0.75
                text: i18n("Icons are generated on this computer. A search sends the words that you see to Iconify, Flathub and GitHub. The logos belong to their owners.")
            }

            Kirigami.InlineMessage {
                Layout.fillWidth: true
                type: Kirigami.MessageType.Information
                visible: text !== "" && !find.running
                text: root.designing ? design.errorText : find.errorText
            }

            RowLayout {
                visible: root.designing
                spacing: Kirigami.Units.gridUnit

                Picture {
                    id: preview
                    Layout.alignment: Qt.AlignTop
                    Layout.preferredWidth: size
                    Layout.preferredHeight: size
                    size: Kirigami.Units.iconSizes.enormous
                    // Without a moment with no picture at each change.
                    asynchronous: false
                }

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: Kirigami.Units.largeSpacing

                    QQC2.Label {
                        text: i18n("Background color")
                    }

                    Flow {
                        Layout.fillWidth: true
                        spacing: Kirigami.Units.smallSpacing

                        Repeater {
                            model: [
                                { color: "#ffffff", name: i18n("White") },
                                { color: "#2f3a45", name: i18n("Dark") },
                                { color: "#22a596", name: i18n("Teal") },
                                { color: "#f0b24a", name: i18n("Amber") },
                                { color: "#6ea8dc", name: i18n("Blue") },
                                { color: "#4a9e54", name: i18n("Green") },
                                { color: "#8a5fcf", name: i18n("Purple") },
                                { color: "#e07aa5", name: i18n("Pink") },
                                { color: "#c8403c", name: i18n("Red") }
                            ]

                            QQC2.AbstractButton {
                                id: swatch
                                required property var modelData

                                width: Kirigami.Units.gridUnit * 1.6
                                height: width
                                checked: design.color === modelData.color
                                Accessible.name: modelData.name
                                QQC2.ToolTip.text: modelData.name
                                QQC2.ToolTip.visible: hovered
                                QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                                background: Rectangle {
                                    radius: width / 2
                                    color: swatch.modelData.color
                                    border.width: swatch.checked || swatch.visualFocus ? 3 : 1
                                    border.color: swatch.checked || swatch.visualFocus ? Kirigami.Theme.highlightColor
                                        : Qt.alpha(Kirigami.Theme.textColor, 0.3)
                                }
                                onClicked: {
                                    design.color = modelData.color;
                                    design.draw();
                                }
                            }
                        }

                        KQuickControls.ColorButton {
                            showAlphaChannel: false
                            dialogTitle: i18n("Background color")
                            color: design.color || "white"
                            Accessible.name: i18n("Another color…")
                            QQC2.ToolTip.text: Accessible.name
                            QQC2.ToolTip.visible: hovered
                            QQC2.ToolTip.delay: Kirigami.Units.toolTipDelay
                            onAccepted: chosen => {
                                design.color = chosen.toString();
                                design.draw();
                                color = Qt.binding(() => design.color || "white");
                            }
                        }
                    }

                    QQC2.Label {
                        text: i18n("Size of the logo")
                    }

                    QQC2.Slider {
                        id: sizeSlider
                        Layout.fillWidth: true
                        from: 60
                        to: 120
                        stepSize: 5
                        value: 100
                        Accessible.name: i18n("Size of the logo")
                        onMoved: delay.restart()
                    }

                    QQC2.Switch {
                        id: shadowSwitch
                        text: i18n("Shadow under the logo")
                        onToggled: design.draw()
                    }

                    QQC2.Switch {
                        id: reliefSwitch
                        text: i18n("Background with light and relief")
                        onToggled: design.draw()
                    }
                }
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
