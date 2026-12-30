// SPDX-License-Identifier: Apache-2.0
//
// Summary page in System Settings > MedleyOS: the version, the colors and the
// features of MedleyOS that can be turned on and off. Each one runs the same
// command as its own page, which has the rest of its options.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import org.medleyos.settings

KCM.SimpleKCM {
    id: root

    property bool restartNeeded: false
    readonly property var features: [winboat, arm, anticheat, isolation, copies, antivirus, remote, wallpaper]
    readonly property string theme: look.values.theme ?? ""
    readonly property string number: {
        const booted = update.all("version").map(line => line.split("|")).find(version => version[2].split(",").includes("booted"));
        return update.values.state !== undefined && booted ? booted[3] : "";
    }

    function openPage(page) {
        // System Settings has a single window: this changes its page.
        kcm.launch("systemsettings", [page]);
    }

    function stateText() {
        switch (update.values.state) {
        case "ready":
            return i18n("An update is installed. Restart the computer to use it.");
        case "switched":
            return i18n("Restart the computer to use the version you chose.");
        case "installing":
            return i18n("An update is being installed.");
        default:
            return i18n("Updates are installed only when you ask.");
        }
    }

    Command {
        id: update
        program: "medleyos-update"
        Component.onCompleted: run(["status", "--machine"])
    }

    Command {
        id: look
        program: "medleyos-appearance"
        Component.onCompleted: run(["status", "--machine"])
        onFinished: {
            darkButton.checked = Qt.binding(() => root.theme === "dark");
            lightButton.checked = Qt.binding(() => root.theme === "light");
        }
    }

    Command {
        id: changeLook
        program: "medleyos-appearance"
        onFinished: look.run(["status", "--machine"])
    }

    header: ColumnLayout {
        spacing: 0

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            position: Kirigami.InlineMessage.Header
            type: Kirigami.MessageType.Error
            visible: text !== ""
            text: changeLook.errorText || (root.features.find(feature => feature.errorText !== "")?.errorText ?? "")
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            position: Kirigami.InlineMessage.Header
            type: Kirigami.MessageType.Information
            visible: root.restartNeeded
            text: i18n("Restart the computer to finish the change.")
            actions: Kirigami.Action {
                text: i18n("Restart Now")
                icon.name: "system-reboot"
                enabled: !root.features.some(feature => feature.busy)
                onTriggered: kcm.restart()
            }
        }
    }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        RowLayout {
            spacing: Kirigami.Units.gridUnit

            Kirigami.Icon {
                implicitWidth: Kirigami.Units.iconSizes.huge
                implicitHeight: implicitWidth
                source: "medleyos-logo"
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: Kirigami.Units.smallSpacing

                Kirigami.Heading {
                    level: 1
                    text: root.number ? "MedleyOS v" + root.number : "MedleyOS"
                }

                QQC2.Label {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    text: root.stateText()
                }

                QQC2.Button {
                    text: i18n("Look for Updates…")
                    icon.name: "medleyos-updates"
                    onClicked: root.openPage("kcm_medleyos_updates")
                }
            }

            ColumnLayout {
                spacing: 0

                QQC2.RadioButton {
                    id: darkButton
                    text: i18n("Dark")
                    checked: root.theme === "dark"
                    enabled: !changeLook.running && !look.running
                    onClicked: changeLook.run(["theme", "dark"])
                }

                QQC2.RadioButton {
                    id: lightButton
                    text: i18n("Light")
                    checked: root.theme === "light"
                    enabled: !changeLook.running && !look.running
                    onClicked: changeLook.run(["theme", "light"])
                }
            }
        }

        Kirigami.Heading {
            Layout.topMargin: Kirigami.Units.largeSpacing
            level: 3
            text: i18n("Features of MedleyOS")
        }

        QQC2.Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: i18n("All of them are optional. Select a name to see its page, with the rest of its options.")
        }

        GridLayout {
            Layout.fillWidth: true
            columns: root.width > Kirigami.Units.gridUnit * 40 ? 2 : 1
            uniformCellWidths: true
            columnSpacing: Kirigami.Units.largeSpacing
            rowSpacing: Kirigami.Units.largeSpacing

            Feature {
                id: winboat
                title: i18n("WinBoat")
                detail: i18n("For the Windows programs that Wine cannot run")
                iconName: "medleyos-windows"
                page: "kcm_medleyos_windows"
                program: "medleyos-winboat"
                asRoot: true
                offArguments: ["disable-docker"]
                turnedOn: values.docker === "yes" && values.group !== "no"
                needsPage: true
                questionOff: i18n("Turn Off WinBoat?")
                textOff: i18n("This turns off Docker, which it needs. Its Windows and your files are kept.")
                onChanged: root.restartNeeded = true
                onPageRequested: root.openPage(page)
            }

            Feature {
                id: arm
                title: i18n("Apps for ARM Phones")
                detail: values.android === "no" ? i18n("Set up Android first") : i18n("Opens the Android apps made only for phones")
                iconName: "medleyos-android"
                page: "kcm_medleyos_android"
                program: "medleyos-android"
                asRoot: true
                onArguments: ["arm", "on"]
                offArguments: ["arm", "off"]
                turnedOn: values.arm === "yes"
                needsPage: values.android !== "yes"
                questionOn: i18n("Turn On the ARM Translator?")
                textOn: i18n("It is experimental: some of these apps do not work or are slow. If Android stops starting, turn it off. The Android apps that are open are closed.")
                questionOff: i18n("Turn Off the ARM Translator?")
                textOff: i18n("The apps that need it stop working until you turn it on again. The Android apps that are open are closed.")
                onPageRequested: root.openPage(page)
            }

            Feature {
                id: anticheat
                title: i18n("Easy Anti-Cheat")
                detail: values.blocker ? i18n("This computer needs a change first") : i18n("For games such as Fortnite. It needs a restart")
                iconName: "medleyos-anticheat"
                page: "kcm_medleyos_anticheat"
                program: "medleyos-anticheat"
                asRoot: true
                onArguments: ["enable"]
                offArguments: ["disable"]
                turnedOn: values.next === "on"
                needsPage: (values.blocker ?? "") !== "" || values.next === "partial"
                questionOn: i18n("Turn On Easy Anti-Cheat?")
                textOn: i18n("It turns on kernel lockdown and other kernel settings, which disable hibernation and block undervolting and some fan control tools. Leave it off if you do not play these games.")
                onChanged: root.restartNeeded = true
                onPageRequested: root.openPage(page)
            }

            Feature {
                id: isolation
                title: i18n("Isolate Windows Programs")
                detail: i18n("They cannot change your documents")
                iconName: "medleyos-isolation"
                page: "kcm_medleyos_protection"
                program: "medleyos-protection"
                onArguments: ["isolate", "on"]
                offArguments: ["isolate", "off"]
                turnedOn: values.isolated === "yes"
                onPageRequested: root.openPage(page)
            }

            Feature {
                id: copies
                title: i18n("Automatic Copies")
                detail: values.supported === "no" ? i18n("The home folder of this computer does not use Btrfs") : i18n("Of your home folder, to recover files")
                iconName: "medleyos-copies"
                page: "kcm_medleyos_protection"
                program: "medleyos-protection"
                asRoot: true
                onArguments: ["copies", "on"]
                offArguments: ["copies", "off"]
                turnedOn: values.copies === "yes"
                needsPage: values.supported === "no"
                questionOff: i18n("Turn Off Automatic Copies?")
                textOff: i18n("The copies that exist now are deleted, for all the users of this computer. Your current files do not change.")
                onPageRequested: root.openPage(page)
            }

            Feature {
                id: antivirus
                title: i18n("Antivirus")
                detail: i18n("Scans with a right click, or at a fixed time")
                iconName: "medleyos-protection"
                page: "kcm_medleyos_protection"
                program: "medleyos-antivirus"
                onArguments: ["enable"]
                offArguments: ["disable"]
                turnedOn: values.enabled === "yes"
                onPageRequested: root.openPage(page)
            }

            Feature {
                id: remote
                title: i18n("Remote Access")
                detail: i18n("Use this computer from another one")
                iconName: "medleyos-remote"
                page: "kcm_medleyos_remote"
                program: "medleyos-remote"
                asRoot: true
                offArguments: ["off"]
                turnedOn: values.enabled === "yes"
                needsPage: true
                questionOff: i18n("Turn Off Remote Access?")
                textOff: i18n("If you are using this computer from another one now, the connection is lost.")
                onPageRequested: root.openPage(page)
            }

            Feature {
                id: wallpaper
                title: i18n("Wallpaper Engine")
                detail: values.installed === "no" ? i18n("Not installed in Steam, so it does nothing now") : i18n("Shows on the desktop the wallpaper that you choose in it")
                iconName: "medleyos-wallpaper"
                page: "kcm_medleyos_wallpaper"
                program: "medleyos-wallpaper-engine"
                onArguments: ["enable"]
                offArguments: ["disable"]
                turnedOn: values.enabled === "yes"
                onPageRequested: root.openPage(page)
            }
        }
    }
}
