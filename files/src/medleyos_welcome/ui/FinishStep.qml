// SPDX-License-Identifier: Apache-2.0

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.medleyos.welcome

Step {
    id: root

    property bool restartNeeded: false

    iconName: "medleyos-logo"
    heading: i18n("That is all")

    Kirigami.InlineMessage {
        Layout.fillWidth: true
        visible: root.restartNeeded
        type: Kirigami.MessageType.Information
        text: i18n("Some of the changes need a restart.")
        actions: Kirigami.Action {
            text: i18n("Restart Now")
            icon.name: "system-reboot"
            enabled: Assistant.busy === 0
            onTriggered: Assistant.restart()
        }
    }

    Paragraph {
        text: i18n("What you left for later is still here: open MedleyOS Assistant from the application menu.")
    }

    Paragraph {
        text: i18n("MedleyOS does not install system updates by itself. When there is one, a notification tells you, and you decide on the MedleyOS Updates page of System Settings.")
    }

    QQC2.Button {
        text: i18n("Open MedleyOS Updates")
        icon.name: "system-software-update"
        onClicked: Assistant.launch("systemsettings", ["kcm_medleyos_updates"])
    }
}
