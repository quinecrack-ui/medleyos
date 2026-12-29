// SPDX-License-Identifier: Apache-2.0
//
// Android Apps page in System Settings > System. A switch installs or removes
// the translator that Android needs for apps made only for ARM processors.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

KCM.SimpleKCM {
    id: root

    header: ColumnLayout {
        spacing: Kirigami.Units.smallSpacing

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            visible: kcm.errorText !== ""
            text: kcm.errorText
            showCloseButton: true
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Information
            visible: kcm.loaded && !kcm.ready
            text: i18n("Android is not set up yet. The MedleyOS assistant downloads it and sets it up.")
            actions: [
                Kirigami.Action {
                    text: i18n("Open the Assistant")
                    icon.name: "medleyos-logo"
                    onTriggered: kcm.openAssistant()
                },
                Kirigami.Action {
                    text: i18n("Check Again")
                    icon.name: "view-refresh"
                    onTriggered: kcm.refresh()
                }
            ]
        }
    }

    Kirigami.FormLayout {
        RowLayout {
            Kirigami.FormData.label: i18n("Apps for 64-bit ARM processors:")
            spacing: Kirigami.Units.largeSpacing

            QQC2.Switch {
                id: armSwitch
                // No "On" or "Off" text: the color says it.
                checked: kcm.armOn
                enabled: kcm.ready && !kcm.busy
                Accessible.name: i18n("Apps for 64-bit ARM processors")
                onToggled: kcm.setArm(checked)
            }

            QQC2.BusyIndicator {
                visible: kcm.changing
                running: visible
                implicitHeight: armSwitch.implicitHeight
                implicitWidth: implicitHeight
            }

            QQC2.Label {
                visible: kcm.changing
                text: i18n("This can take a minute…")
            }
        }

        QQC2.Label {
            Layout.maximumWidth: Kirigami.Units.gridUnit * 26
            wrapMode: Text.WordWrap
            text: i18n("Many apps are made only for the processors of phones, and Android rejects them as not compatible. Turn this on to install them: it downloads Teto (8 MB), an open source translator.")
        }

        QQC2.Label {
            Layout.maximumWidth: Kirigami.Units.gridUnit * 26
            wrapMode: Text.WordWrap
            text: i18n("It is experimental. Some of these apps do not work or are slow, and apps that are only for 32-bit ARM are not supported. If Android stops starting, turn it off.")
        }

        QQC2.Label {
            Layout.maximumWidth: Kirigami.Units.gridUnit * 26
            wrapMode: Text.WordWrap
            text: i18n("Changing it closes the Android apps that are open. Your apps and their data are kept.")
        }
    }

    Connections {
        target: kcm

        // After a cancelled password prompt or an error, put the switch back
        // to the real state.
        function onStateRefreshed() {
            armSwitch.checked = Qt.binding(() => kcm.armOn);
        }
    }
}
