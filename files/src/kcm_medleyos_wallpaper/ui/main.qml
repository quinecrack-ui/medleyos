// SPDX-License-Identifier: Apache-2.0
//
// Wallpaper Engine page in System Settings > MedleyOS: a switch for
// medleyos-wallpaper-engine, which is on by default.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import org.medleyos.settings

KCM.SimpleKCM {
    id: root

    readonly property bool turnedOn: status.values.enabled === "yes"

    component Paragraph: QQC2.Label {
        Layout.fillWidth: true
        textFormat: Text.PlainText
        wrapMode: Text.WordWrap
    }

    Command {
        id: status
        program: "medleyos-wallpaper-engine"
        Component.onCompleted: run(["status", "--machine"])
        // Also after an error, put the switch back to the real state.
        onFinished: turnedOnSwitch.checked = Qt.binding(() => root.turnedOn)
    }

    Command {
        id: change
        program: "medleyos-wallpaper-engine"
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

        RowLayout {
            spacing: Kirigami.Units.largeSpacing

            QQC2.Switch {
                id: turnedOnSwitch
                // No "On" or "Off" text: the color says it.
                checked: root.turnedOn
                enabled: status.values.enabled !== undefined && !change.running && !status.running
                Accessible.name: label.text
                onToggled: change.run([checked ? "enable" : "disable"])
            }

            Paragraph {
                id: label
                text: i18n("Show on the desktop the wallpaper chosen in Wallpaper Engine")
            }
        }

        Paragraph {
            text: i18n("Wallpaper Engine is a paid program from Steam, and it is not part of MedleyOS. If you have it, the wallpaper that you choose in it appears on the desktop by itself. To go back to a picture, choose one in the wallpaper settings of the desktop.")
        }

        Paragraph {
            visible: status.values.installed === "no"
            opacity: 0.75
            text: i18n("Wallpaper Engine is not installed in Steam, so this does nothing now.")
        }

        Paragraph {
            visible: status.values.installed === "yes"
            opacity: 0.75
            text: i18n("If Wallpaper Engine is open, close it and open it again after changing this.")
        }
    }
}
