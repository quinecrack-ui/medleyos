// SPDX-License-Identifier: Apache-2.0
//
// MedleyOS Updates page in System Settings > System. The button only looks
// for updates; installing one always needs a second, explicit choice. The list
// below it goes back to a version installed before.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

KCM.SimpleKCM {
    id: root

    readonly property bool busy: kcm.task !== ""
    // The version in use, or undefined until the first read.
    readonly property var current: kcm.versions.find(version => version.booted)

    function statusText() {
        if (kcm.task === "checking") {
            return i18n("Looking for updates…");
        }
        if (kcm.task === "installing") {
            return i18n("Downloading and installing the update. This can take several minutes; you can keep using the computer.");
        }
        if (kcm.task === "switching") {
            return i18n("Changing the version. If it has to be downloaded, this can take several minutes; you can keep using the computer.");
        }
        switch (kcm.state) {
        case "ready":
            return i18n("An update is installed. Restart the computer to use it.");
        case "switched":
            return i18n("Another version was chosen. Restart the computer to use it.");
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
            text: kcm.kept ? i18n("The newest version is already on this computer. If you went back because it failed, wait for the next one.")
                : kcm.number !== "" ? i18n("There is an update: MedleyOS v%1.", kcm.number)
                : kcm.date !== "" ? i18n("There is an update, built on %1.", kcm.date) : i18n("There is an update.")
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

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Information
            visible: kcm.state === "switched" && !root.busy
            text: i18n("Restart the computer to use the version you chose.")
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

        Kirigami.Heading {
            Layout.alignment: Qt.AlignHCenter
            level: 2
            visible: text !== ""
            text: root.current?.number ? "MedleyOS v" + root.current.number : ""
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
            text: i18n("Updates include security fixes, so look for them often. The previous version is kept: if the new one fails, go back to it here or from the boot menu. Apps are updated separately.")
        }

        ColumnLayout {
            Layout.alignment: Qt.AlignHCenter
            Layout.maximumWidth: Kirigami.Units.gridUnit * 30
            Layout.topMargin: Kirigami.Units.largeSpacing
            spacing: Kirigami.Units.largeSpacing
            visible: kcm.versions.length > 0

            Kirigami.Heading {
                level: 3
                text: i18n("Installed Versions")
            }

            Repeater {
                model: kcm.versions

                RowLayout {
                    id: version

                    required property var modelData
                    readonly property string built: modelData.date !== "" ? modelData.date : i18n("Unknown date")

                    spacing: Kirigami.Units.largeSpacing

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 0

                        QQC2.Label {
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                            text: version.modelData.number !== "" ? "MedleyOS v" + version.modelData.number : version.built
                        }

                        QQC2.Label {
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                            opacity: 0.75
                            font: Kirigami.Theme.smallFont
                            visible: version.modelData.number !== ""
                            text: version.built
                        }

                        QQC2.Label {
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                            opacity: 0.75
                            font: Kirigami.Theme.smallFont
                            text: version.modelData.booted && version.modelData.next ? i18n("In use")
                                : version.modelData.booted ? i18n("In use until the restart")
                                : version.modelData.next ? i18n("Starts after the restart")
                                : version.modelData.download ? i18n("Downloaded again if you choose it") : i18n("On the disk")
                        }
                    }

                    QQC2.Button {
                        // The one that already starts needs no button.
                        visible: !version.modelData.next
                        enabled: !root.busy
                        text: version.modelData.booted ? i18n("Keep This Version") : i18n("Use This Version")
                        icon.name: "edit-undo"
                        onClicked: {
                            versionDialog.version = version.modelData;
                            versionDialog.open();
                        }
                    }
                }
            }

            QQC2.Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                opacity: 0.75
                visible: kcm.versions.length === 1
                text: i18n("There is no previous version yet. After the next update, this one appears here so that you can go back to it.")
            }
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
        id: versionDialog

        property var version: ({ name: "", date: "", booted: false, next: false, download: false })

        title: version.booted ? i18n("Keep This Version?") : i18n("Change the Version?")
        subtitle: version.booted
            ? i18n("The computer will keep starting the version in use. If an update is waiting for a restart, it is discarded.")
            : version.download
            ? i18n("The version will be downloaded, which can take several minutes, and the computer will start it after a restart. Your files, apps and settings are kept. If an update is waiting for a restart, it is discarded.")
            : i18n("The computer will start the chosen version after a restart. Your files and apps are kept. System settings, such as Wi-Fi networks, printers and user accounts, return to how they were when you last used that version.")
        standardButtons: Kirigami.Dialog.NoButton
        customFooterActions: [
            Kirigami.Action {
                text: versionDialog.version.booted ? i18n("Keep This Version") : i18n("Use This Version")
                icon.name: "edit-undo"
                onTriggered: {
                    versionDialog.close();
                    kcm.rollback(versionDialog.version.name);
                }
            },
            Kirigami.Action {
                text: i18n("Cancel")
                icon.name: "dialog-cancel"
                onTriggered: versionDialog.close()
            }
        ]
    }

    Kirigami.PromptDialog {
        id: updateDialog
        title: i18n("Update Available")
        subtitle: kcm.kept ? i18n("The newest version is already on this computer. If you went back because it failed, wait for the next one.")
                : kcm.number !== "" && kcm.date !== "" ? i18n("There is a new version, MedleyOS v%1, built on %2. Do you want to install it?", kcm.number, kcm.date)
                : kcm.date !== "" ? i18n("There is a new version of MedleyOS, built on %1. Do you want to install it?", kcm.date)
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
        title: kcm.state === "switched" ? i18n("Version Changed") : i18n("Update Installed")
        subtitle: kcm.state === "switched" ? i18n("To use the version you chose, you need to restart the computer.")
                                           : i18n("To use the new version, you need to restart the computer.")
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
