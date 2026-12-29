// SPDX-License-Identifier: Apache-2.0
//
// Windows Programs page in System Settings > MedleyOS: Bottles, and Docker and
// WinBoat with the same warning as the first-boot assistant.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import org.medleyos.settings

KCM.SimpleKCM {
    id: root

    readonly property var needs: status.values
    readonly property bool loaded: needs.winboat !== undefined
    readonly property bool dockerReady: needs.docker === "yes" && needs.group !== "no"
    property bool restartNeeded: false

    component Paragraph: QQC2.Label {
        Layout.fillWidth: true
        textFormat: Text.PlainText
        wrapMode: Text.WordWrap
    }

    component Check: RowLayout {
        id: check

        // "ok", "warning" or "error"
        property string level: "ok"
        property string text
        property string detail

        Layout.fillWidth: true
        spacing: Kirigami.Units.largeSpacing

        Kirigami.Icon {
            Layout.alignment: Qt.AlignTop
            implicitWidth: Kirigami.Units.iconSizes.smallMedium
            implicitHeight: implicitWidth
            source: check.level === "ok" ? "emblem-success" : check.level === "warning" ? "emblem-warning" : "emblem-error"
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 0

            Paragraph {
                text: check.text
            }

            Paragraph {
                visible: check.detail !== ""
                text: check.detail
                opacity: 0.75
            }
        }
    }

    Command {
        id: status
        program: "medleyos-winboat"
        Component.onCompleted: run(["status", "--machine"])
    }

    Command {
        id: docker
        program: "medleyos-winboat"
        asRoot: true
        onSucceeded: root.restartNeeded = true
        onFinished: status.run(["status", "--machine"])
    }

    Command {
        id: winboat
        program: "medleyos-winboat"
        onFinished: status.run(["status", "--machine"])
    }

    header: ColumnLayout {
        Kirigami.InlineMessage {
            Layout.fillWidth: true
            position: Kirigami.InlineMessage.Header
            type: Kirigami.MessageType.Information
            visible: root.restartNeeded
            text: i18n("Restart the computer to finish the change.")
            actions: Kirigami.Action {
                text: i18n("Restart Now")
                icon.name: "system-reboot"
                enabled: !winboat.running
                onTriggered: kcm.restart()
            }
        }
    }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Paragraph {
            text: i18n("Open an .exe or .msi file with a double click, and it runs with Wine. All these programs share a bottle called MedleyOS, which is created the first time. Its settings are in Bottles.")
        }

        QQC2.Button {
            text: i18n("Open Bottles")
            icon.name: "com.usebottles.bottles"
            onClicked: kcm.launch("flatpak", ["run", "com.usebottles.bottles"])
        }

        Kirigami.Heading {
            Layout.topMargin: Kirigami.Units.gridUnit
            level: 3
            text: i18n("Programs that Wine cannot run")
        }

        Paragraph {
            text: i18n("WinBoat runs a real Windows in a virtual machine and shows its programs as windows of this desktop. MedleyOS does not include Windows: WinBoat downloads it from Microsoft, and the Windows license is up to you.")
        }

        Check {
            visible: root.loaded
            level: root.needs.kvm === "yes" ? "ok" : "error"
            text: i18n("Processor virtualization")
            detail: root.needs.kvm === "yes" ? "" : i18n("Turn it on in the firmware setup: it is called SVM Mode on AMD and Intel Virtualization Technology on Intel. Without it, WinBoat does not work.")
        }

        Check {
            visible: root.loaded
            level: root.needs.memory === "yes" ? "ok" : "error"
            text: i18n("At least 4 GB of memory")
            detail: i18n("Windows uses 4 GB while it is open, so 8 GB or more is better.")
        }

        Check {
            visible: root.loaded
            level: root.needs.space === "yes" ? "ok" : "warning"
            text: i18n("At least 32 GB of free disk space")
        }

        Kirigami.Heading {
            level: 4
            text: i18n("1. Docker")
        }

        Paragraph {
            text: i18n("WinBoat keeps Windows in a Docker container. Docker is in MedleyOS, turned off. Turning it on gives your user permission to use it, and any program you run could use that permission to get administrator access without your password. Leave it off if you are not going to use WinBoat.")
        }

        Check {
            visible: root.dockerReady
            level: root.needs.group === "yes" ? "ok" : "warning"
            text: i18n("Docker is on")
            detail: root.needs.group === "restart" ? i18n("Restart the computer before opening WinBoat.") : ""
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            visible: docker.errorText !== ""
            text: docker.errorText
        }

        QQC2.Button {
            text: root.dockerReady ? i18n("Turn Off Docker") : i18n("Turn On Docker")
            icon.name: root.dockerReady ? "process-stop" : "system-run"
            enabled: root.loaded && !docker.running
            onClicked: docker.run([root.dockerReady ? "disable-docker" : "enable-docker"])
        }

        Kirigami.Heading {
            level: 4
            text: i18n("2. WinBoat")
        }

        Paragraph {
            visible: root.needs.winboat !== "yes"
            text: i18n("The download is about 150 MB and needs an internet connection. Windows itself, about 6 GB more, is downloaded when you open WinBoat for the first time.")
        }

        Check {
            visible: root.needs.winboat === "yes"
            text: i18n("WinBoat is installed")
            detail: i18n("Open it from the application menu to install Windows. Then, right click on a Windows program and choose WinBoat in \"Open With\".")
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            visible: winboat.errorText !== ""
            text: winboat.errorText
        }

        QQC2.Button {
            visible: !winboat.running
            enabled: root.loaded
            text: root.needs.winboat === "yes" ? i18n("Remove WinBoat") : i18n("Download WinBoat")
            icon.name: root.needs.winboat === "yes" ? "edit-delete" : "download"
            onClicked: winboat.run(root.needs.winboat === "yes" ? ["remove"] : ["install", "--machine"])
        }

        Paragraph {
            visible: root.needs.winboat === "yes"
            opacity: 0.75
            text: i18n("Removing it here does not delete its Windows. To recover that space, delete it first in the settings of WinBoat.")
        }

        QQC2.ProgressBar {
            Layout.fillWidth: true
            visible: winboat.running
            indeterminate: winboat.values.progress === undefined || Number(winboat.values.progress) >= 100
            from: 0
            to: 100
            value: Number(winboat.values.progress ?? 0)
        }
    }
}
