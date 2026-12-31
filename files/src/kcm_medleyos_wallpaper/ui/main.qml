// SPDX-License-Identifier: Apache-2.0
//
// Wallpaper Engine page in System Settings > MedleyOS: a switch for
// medleyos-wallpaper-engine, which is on by default.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import org.medleyos.cards
import org.medleyos.settings

KCM.SimpleKCM {
    id: root

    readonly property bool turnedOn: status.values.enabled === "yes"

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

    SettingsColumn {
        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            visible: text !== ""
            text: change.errorText || status.errorText
        }

        Section {
            text: i18n("Wallpaper Engine is a paid program from Steam, and it is not part of MedleyOS. If you have it, the wallpaper that you choose in it appears on the desktop by itself.")
            note: status.values.installed === "yes" ? i18n("If Wallpaper Engine is open, close it and open it again after changing this.") : ""

            SwitchOption {
                id: turnedOnSwitch
                text: i18n("Show on the desktop the wallpaper chosen in Wallpaper Engine")
                detail: status.values.installed === "no" ? i18n("Wallpaper Engine is not installed in Steam, so this does nothing now.")
                                                         : i18n("To go back to a picture, choose one in the wallpaper settings of the desktop.")
                checked: root.turnedOn
                enabled: status.values.enabled !== undefined && !change.running && !status.running
                onToggled: change.run([checked ? "enable" : "disable"])
            }
        }
    }
}
