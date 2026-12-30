// SPDX-License-Identifier: Apache-2.0
//
// Look and Bars page in System Settings > MedleyOS: dark or light colors, and
// the Mosaic desktop for those who had MedleyOS before it. It only runs
// medleyos-appearance.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import org.medleyos.settings

KCM.SimpleKCM {
    id: root

    readonly property string theme: status.values.theme ?? ""
    readonly property string desktop: status.values.desktop ?? ""
    readonly property bool busy: change.running || status.running

    component Paragraph: QQC2.Label {
        Layout.fillWidth: true
        textFormat: Text.PlainText
        wrapMode: Text.WordWrap
    }

    Command {
        id: status
        program: "medleyos-appearance"
        Component.onCompleted: run(["status", "--machine"])
        // Also after an error, put the buttons back to the real state.
        onFinished: {
            darkButton.checked = Qt.binding(() => root.theme === "dark");
            lightButton.checked = Qt.binding(() => root.theme === "light");
        }
    }

    Command {
        id: change
        program: "medleyos-appearance"
        onFinished: status.run(["status", "--machine"])
    }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            visible: change.errorText !== "" || status.errorText !== ""
            text: change.errorText || status.errorText
        }

        Kirigami.Heading {
            level: 3
            text: i18n("Colors")
        }

        QQC2.RadioButton {
            id: darkButton
            text: i18n("Dark")
            checked: root.theme === "dark"
            enabled: !root.busy
            onClicked: change.run(["theme", "dark"])
        }

        QQC2.RadioButton {
            id: lightButton
            text: i18n("Light")
            checked: root.theme === "light"
            enabled: !root.busy
            onClicked: change.run(["theme", "light"])
        }

        Kirigami.Heading {
            level: 3
            Layout.topMargin: Kirigami.Units.largeSpacing
            text: i18n("Mosaic desktop")
        }

        Paragraph {
            text: i18n("A bar at the top with the app in use, the system icons and the clock, and a dock at the bottom. It also changes the wallpaper and the icons, and moves the window buttons to the left.")
        }

        Paragraph {
            visible: root.desktop === "other"
            text: i18n("It replaces the panels that you have now. They are saved, and you can go back to them from here.")
        }

        RowLayout {
            spacing: Kirigami.Units.largeSpacing

            QQC2.Button {
                visible: root.desktop === "other"
                enabled: !root.busy
                icon.name: "medleyos-appearance"
                text: i18n("Use the Mosaic Desktop")
                onClicked: change.run(["desktop", "mosaic"])
            }

            QQC2.Button {
                visible: root.desktop === "mosaic" && status.values.previous === "yes"
                enabled: !root.busy
                icon.name: "edit-undo"
                text: i18n("Go Back to the Previous Desktop")
                onClicked: change.run(["desktop", "previous"])
            }

            QQC2.BusyIndicator {
                visible: change.running
                running: visible
            }
        }

        Paragraph {
            visible: root.desktop === "mosaic"
            opacity: 0.75
            text: i18n("You are using it. To move or change the bars, right-click one of them.")
        }
    }
}
