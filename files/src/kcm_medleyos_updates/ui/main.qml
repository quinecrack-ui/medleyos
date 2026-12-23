// SPDX-License-Identifier: Apache-2.0
//
// MedleyOS Updates page in System Settings > System. The button only looks
// for updates; installing one always needs a second, explicit choice.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

KCM.SimpleKCM {
    id: root

    readonly property bool busy: kcm.task !== ""

    function statusText() {
        if (kcm.task === "checking") {
            return i18n("Looking for updates…");
        }
        if (kcm.task === "installing") {
            return i18n("Downloading and installing the update. This can take several minutes; you can keep using the computer.");
        }
        switch (kcm.state) {
        case "ready":
            return i18n("An update is installed. Restart the computer to use it.");
        case "available":
            return i18n("There is an update.");
        case "current":
            return i18n("MedleyOS is up to date.");
        default:
            return i18n("MedleyOS does not install system updates by itself.");
        }
    }

    header: ColumnLayout {
        spacing: Kirigami.Units.smallSpacing

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            visible: kcm.errorText !== ""
            text: kcm.errorText
            showCloseButton: true
        }

        // Stays after "Later", so the update can be installed without
        // looking for it again.
        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Information
            visible: kcm.state === "available" && !root.busy
            text: kcm.date !== "" ? i18n("There is an update, built on %1.", kcm.date) : i18n("There is an update.")
            actions: Kirigami.Action {
                text: i18n("Update")
                icon.name: "system-software-update"
                onTriggered: kcm.install()
            }
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Information
            visible: kcm.state === "ready" && !root.busy
            text: i18n("Restart the computer to use the new version.")
            actions: Kirigami.Action {
                text: i18n("Restart Now")
                icon.name: "system-reboot"
                onTriggered: kcm.restartNow()
            }
        }
    }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Kirigami.Icon {
            Layout.alignment: Qt.AlignHCenter
            Layout.topMargin: Kirigami.Units.gridUnit * 2
            implicitWidth: Kirigami.Units.iconSizes.huge
            implicitHeight: implicitWidth
            source: "medleyos-logo"
            fallback: "system-software-update"
        }

        QQC2.Label {
            Layout.alignment: Qt.AlignHCenter
            Layout.maximumWidth: Kirigami.Units.gridUnit * 26
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            text: root.statusText()
        }

        QQC2.ProgressBar {
            Layout.alignment: Qt.AlignHCenter
            Layout.preferredWidth: Kirigami.Units.gridUnit * 14
            visible: root.busy
            indeterminate: true
        }

        QQC2.Button {
            Layout.alignment: Qt.AlignHCenter
            text: i18n("Look for Updates")
            icon.name: "view-refresh"
            enabled: !root.busy
            onClicked: kcm.check()
        }

        QQC2.Label {
            Layout.alignment: Qt.AlignHCenter
            Layout.maximumWidth: Kirigami.Units.gridUnit * 26
            Layout.topMargin: Kirigami.Units.largeSpacing
            horizontalAlignment: Text.AlignHCenter
            wrapMode: Text.WordWrap
            opacity: 0.75
            text: i18n("Updates include security fixes, so look for them often. The previous version is kept and can be chosen from the boot menu. Apps are updated separately.")
        }
    }

    Connections {
        target: kcm

        function onUpdateFound() {
            updateDialog.open();
        }

        function onRestartNeeded() {
            restartDialog.open();
        }
    }

    Kirigami.PromptDialog {
        id: updateDialog
        title: i18n("Update Available")
        subtitle: kcm.date !== "" ? i18n("There is a new version of MedleyOS, built on %1. Do you want to install it?", kcm.date)
                                  : i18n("There is a new version of MedleyOS. Do you want to install it?")
        standardButtons: Kirigami.Dialog.NoButton
        customFooterActions: [
            Kirigami.Action {
                text: i18n("Update")
                icon.name: "system-software-update"
                onTriggered: {
                    updateDialog.close();
                    kcm.install();
                }
            },
            Kirigami.Action {
                text: i18n("Later")
                icon.name: "chronometer"
                onTriggered: updateDialog.close()
            }
        ]
    }

    Kirigami.PromptDialog {
        id: restartDialog
        title: i18n("Update Installed")
        subtitle: i18n("To use the new version, you need to restart the computer.")
        standardButtons: Kirigami.Dialog.NoButton
        customFooterActions: [
            Kirigami.Action {
                text: i18n("Restart Now")
                icon.name: "system-reboot"
                onTriggered: {
                    restartDialog.close();
                    kcm.restartNow();
                }
            },
            Kirigami.Action {
                text: i18n("Restart Later")
                icon.name: "chronometer"
                onTriggered: restartDialog.close()
            }
        ]
    }
}
