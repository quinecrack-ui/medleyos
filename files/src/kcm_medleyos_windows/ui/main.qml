// SPDX-License-Identifier: Apache-2.0
//
// Windows Programs page in System Settings > MedleyOS: Bottles, and Docker and
// WinBoat with the same warning as the first-boot assistant.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import org.medleyos.cards
import org.medleyos.settings

KCM.SimpleKCM {
    id: root

    readonly property var needs: status.values
    readonly property bool loaded: needs.winboat !== undefined
    readonly property bool dockerReady: needs.docker === "yes" && needs.group !== "no"
    property bool restartNeeded: false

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

    Command {
        id: bridge
        program: "medleyos-bridge"
        Component.onCompleted: run(["status", "--machine"])
        onFinished: bridgeSwitch.checked = Qt.binding(() => bridge.values.enabled === "yes")
    }

    Command {
        id: changeBridge
        program: "medleyos-bridge"
        onFinished: bridge.run(["status", "--machine"])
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

    SettingsColumn {
        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            visible: text !== ""
            text: docker.errorText || winboat.errorText || changeBridge.errorText
        }

        Section {
            title: i18n("Programs with Wine")
            text: i18n("Open an .exe or .msi file with a double click, and it runs with Wine.")

            Option {
                iconName: "com.usebottles.bottles"
                text: i18n("Bottles")
                detail: i18n("All these programs share a bottle called MedleyOS, which is created the first time. Its settings are in Bottles.")

                QQC2.Button {
                    text: i18n("Open Bottles")
                    onClicked: kcm.launch("flatpak", ["run", "com.usebottles.bottles"])
                }
            }

            SwitchOption {
                id: bridgeSwitch
                iconName: "medleyos-wallpaper"
                text: i18n("Wallpapers, widgets and bars on the desktop")
                detail: i18n("Programs such as Rainmeter draw on the desktop, below the windows. When they close, your wallpaper is there again. If you change this, close them and open them again.")
                checked: bridge.values.enabled === "yes"
                enabled: bridge.values.enabled !== undefined && !changeBridge.running && !bridge.running
                onToggled: changeBridge.run([checked ? "enable" : "disable"])
            }
        }

        Section {
            title: i18n("Programs that Wine cannot run")
            text: i18n("WinBoat runs a real Windows in a virtual machine and shows its programs as windows of this desktop. MedleyOS does not include Windows: WinBoat downloads it from Microsoft, and the Windows license is up to you.")

            Option {
                visible: root.loaded
                level: root.needs.kvm === "yes" ? "ok" : "error"
                text: i18n("Processor virtualization")
                detail: root.needs.kvm === "yes" ? "" : i18n("Turn it on in the firmware setup: it is called SVM Mode on AMD and Intel Virtualization Technology on Intel. Without it, WinBoat does not work.")
            }

            Option {
                visible: root.loaded
                level: root.needs.memory === "yes" ? "ok" : "error"
                text: i18n("At least 4 GB of memory")
                detail: i18n("Windows uses 4 GB while it is open, so 8 GB or more is better.")
            }

            Option {
                visible: root.loaded
                level: root.needs.space === "yes" ? "ok" : "warning"
                text: i18n("At least 32 GB of free disk space")
            }
        }

        Section {
            title: i18n("1. Docker")
            text: i18n("WinBoat keeps Windows in a Docker container. Docker is in MedleyOS, turned off. Turning it on gives your user permission to use it, and any program you run could use that permission to get administrator access without your password. Leave it off if you are not going to use WinBoat.")

            Option {
                level: !root.dockerReady ? "" : root.needs.group === "yes" ? "ok" : "warning"
                text: root.dockerReady ? i18n("Docker is on") : i18n("Docker is off")
                detail: root.dockerReady && root.needs.group === "restart" ? i18n("Restart the computer before opening WinBoat.") : ""

                QQC2.Button {
                    text: root.dockerReady ? i18n("Turn Off Docker") : i18n("Turn On Docker")
                    icon.name: root.dockerReady ? "process-stop" : "system-run"
                    enabled: root.loaded && !docker.running
                    onClicked: docker.run([root.dockerReady ? "disable-docker" : "enable-docker"])
                }
            }
        }

        Section {
            title: i18n("2. WinBoat")
            note: root.needs.winboat === "yes" ? i18n("Removing it here does not delete its Windows. To recover that space, delete it first in the settings of WinBoat.") : ""

            Option {
                visible: !winboat.running
                level: root.needs.winboat === "yes" ? "ok" : ""
                text: root.needs.winboat === "yes" ? i18n("WinBoat is installed") : i18n("WinBoat is not installed")
                detail: root.needs.winboat === "yes" ? i18n("Open it from the application menu to install Windows. Then, right click on a Windows program and choose WinBoat in \"Open With\".")
                                                     : i18n("The download is about 150 MB and needs an internet connection. Windows itself, about 6 GB more, is downloaded when you open WinBoat for the first time.")

                QQC2.Button {
                    enabled: root.loaded
                    text: root.needs.winboat === "yes" ? i18n("Remove WinBoat") : i18n("Download WinBoat")
                    icon.name: root.needs.winboat === "yes" ? "edit-delete" : "download"
                    onClicked: winboat.run(root.needs.winboat === "yes" ? ["remove"] : ["install", "--machine"])
                }
            }

            ProgressOption {
                visible: winboat.running
                text: i18n("Working…")
                indeterminate: winboat.values.progress === undefined || Number(winboat.values.progress) >= 100
                value: Number(winboat.values.progress ?? 0)
            }
        }
    }
}
