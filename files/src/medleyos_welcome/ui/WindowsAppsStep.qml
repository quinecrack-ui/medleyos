// SPDX-License-Identifier: Apache-2.0

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.medleyos.welcome

Step {
    id: root

    signal restartNeeded

    readonly property var needs: status.values
    readonly property bool loaded: needs.winboat !== undefined
    readonly property bool dockerReady: needs.docker === "yes" && needs.group !== "no"

    iconName: "computer"
    heading: i18n("Windows programs that Wine cannot run")

    Command {
        id: status
        program: "medleyos-winboat"
        Component.onCompleted: run(["status", "--machine"])
    }

    Command {
        id: docker
        program: "medleyos-winboat"
        asRoot: true
        onSucceeded: root.restartNeeded()
        onFinished: status.run(["status", "--machine"])
    }

    Command {
        id: winboat
        program: "medleyos-winboat"
        onFinished: status.run(["status", "--machine"])
    }

    Paragraph {
        text: i18n("Most Windows programs work with Bottles, which is already installed. Try that first. For those that do not, WinBoat runs a real Windows in a virtual machine and shows its programs as windows of this desktop.")
    }

    Kirigami.InlineMessage {
        Layout.fillWidth: true
        visible: true
        type: Kirigami.MessageType.Information
        text: i18n("MedleyOS does not include Windows. WinBoat downloads it from Microsoft, and the Windows license is up to you.")
    }

    Kirigami.Heading {
        level: 3
        text: i18n("What WinBoat needs")
    }

    CheckRow {
        visible: root.loaded
        level: root.needs.kvm === "yes" ? "ok" : "error"
        text: i18n("Processor virtualization")
        detail: root.needs.kvm === "yes" ? "" : i18n("Turn it on in the firmware setup: it is called SVM Mode on AMD and Intel Virtualization Technology on Intel. Without it, WinBoat does not work.")
    }

    CheckRow {
        visible: root.loaded
        level: root.needs.memory === "yes" ? "ok" : "error"
        text: i18n("At least 4 GB of memory")
        detail: i18n("Windows uses 4 GB while it is open, so 8 GB or more is better.")
    }

    CheckRow {
        visible: root.loaded
        level: root.needs.space === "yes" ? "ok" : "warning"
        text: i18n("At least 32 GB of free disk space")
    }

    Kirigami.Heading {
        level: 3
        text: i18n("1. Docker")
    }

    Paragraph {
        text: i18n("WinBoat keeps Windows in a Docker container. Docker is in MedleyOS, turned off. Turning it on gives your user permission to use it, and any program you run could use that permission to get administrator access without your password. Leave it off if you are not going to use WinBoat.")
    }

    CheckRow {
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
        level: 3
        text: i18n("2. WinBoat")
    }

    Paragraph {
        visible: root.needs.winboat !== "yes"
        text: i18n("The download is about 150 MB and needs an internet connection. Windows itself, about 6 GB more, is downloaded when you open WinBoat for the first time.")
    }

    CheckRow {
        visible: root.needs.winboat === "yes"
        text: i18n("WinBoat is installed")
        detail: i18n("Open it from the application menu to install Windows.")
    }

    Kirigami.InlineMessage {
        Layout.fillWidth: true
        type: Kirigami.MessageType.Error
        visible: winboat.errorText !== ""
        text: winboat.errorText
    }

    QQC2.Button {
        visible: root.needs.winboat !== "yes" && !winboat.running
        enabled: root.loaded
        text: winboat.errorText !== "" ? i18n("Try Again") : i18n("Download WinBoat")
        icon.name: winboat.errorText !== "" ? "view-refresh" : "download"
        onClicked: winboat.run(["install", "--machine"])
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
