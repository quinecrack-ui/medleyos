// SPDX-License-Identifier: Apache-2.0
//
// Games page in System Settings > MedleyOS: the installed Steam games whose
// anti-cheat does not work on Linux, and the restart into Windows for them.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import org.medleyos.cards
import org.medleyos.settings

KCM.SimpleKCM {
    id: root

    property var failing: []
    property var unofficial: []

    function reason(game) {
        const anticheat = game.anticheats || i18n("its anti-cheat");
        switch (game.status) {
        case "denied":
            return i18n("Its developer blocks Linux (%1).", anticheat);
        case "planned":
            return i18n("It does not work yet, but its developer has said it will (%1).", anticheat);
        default:
            return i18n("Its anti-cheat does not work on Linux (%1).", anticheat);
        }
    }

    Command {
        id: games
        program: "medleyos-games"
        Component.onCompleted: run(["--machine"])
        onSucceeded: {
            const listed = all("game").map(line => {
                const fields = line.split("|");
                return { status: fields[0], name: fields[1], anticheats: fields[2] };
            });
            root.failing = listed.filter(g => ["denied", "broken", "planned"].includes(g.status));
            root.unofficial = listed.filter(g => g.status === "running");
        }
    }

    Command {
        id: windows
        program: "medleyos-windows"
        Component.onCompleted: run(["status", "--machine"])
    }

    Command {
        id: windowsNext
        program: "medleyos-windows"
        asRoot: true
        onSucceeded: kcm.restart()
    }

    SettingsColumn {
        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            visible: text !== ""
            text: games.errorText || windowsNext.errorText
        }

        Section {
            title: i18n("Anti-cheat of your games")
            text: i18n("Some online games have an anti-cheat that only works on Windows, such as Vanguard (Valorant), Ricochet (Call of Duty), FACEIT or EA Javelin (Battlefield). MedleyOS does not try to bypass them.")
            note: games.values.list !== undefined ? i18n("List of %1.", new Date(games.values.list + "T12:00:00").toLocaleDateString(Qt.locale(), Locale.LongFormat)) : ""

            Option {
                level: games.running || games.values.installed === undefined ? "" : root.failing.length > 0 ? "warning" : games.values.installed === "0" ? "" : "ok"
                text: games.running ? i18n("Looking at your games…")
                    : root.failing.length > 0 ? i18np("One of your games will not work, or not online", "%1 of your games will not work, or not online", root.failing.length)
                    : games.values.installed === "0" ? i18n("There are no Steam games installed yet.")
                    : games.values.installed !== undefined ? i18n("None of your installed Steam games is known to fail because of its anti-cheat.")
                    : i18n("Your games could not be checked")

                QQC2.Button {
                    text: i18n("Look Again")
                    icon.name: "view-refresh"
                    enabled: !games.running
                    onClicked: games.run(["--machine"])
                }
            }

            Repeater {
                model: root.failing

                Option {
                    required property var modelData
                    level: "error"
                    text: modelData.name
                    detail: root.reason(modelData)
                }
            }

            Repeater {
                model: root.unofficial

                Option {
                    required property var modelData
                    level: "warning"
                    text: modelData.name
                    detail: i18n("It works, but its developer does not support Linux officially.")
                }
            }

            Option {
                text: i18n("All games with an anti-cheat")

                QQC2.Button {
                    text: i18n("See the Full List")
                    icon.name: "internet-services"
                    onClicked: Qt.openUrlExternally("https://areweanticheatyet.com")
                }
            }
        }

        Section {
            title: i18n("Restart into Windows")
            text: windows.values.windows === "yes" ? i18n("Use this to play the games that only work on Windows, such as Valorant. The computer restarts straight into the Windows that you already have, so you do not have to choose it in the boot menu or in the BIOS.") : ""

            Option {
                text: windows.values.windows === "yes" ? i18n("Only the next start") : i18n("This computer has no Windows to restart into.")
                detail: windows.values.windows === "yes" ? i18n("When you finish playing, restart from Windows as usual, and the system that normally starts on this computer opens. Nothing on your disks changes.") : ""

                QQC2.Button {
                    visible: windows.values.windows === "yes"
                    text: i18n("Restart into Windows…")
                    icon.name: "system-reboot"
                    enabled: !windowsNext.running
                    onClicked: windowsDialog.open()
                }
            }
        }
    }

    Kirigami.PromptDialog {
        id: windowsDialog
        title: i18n("Restart into Windows")
        subtitle: i18n("The computer will restart now. Save your work first.")
        standardButtons: Kirigami.Dialog.NoButton
        customFooterActions: [
            Kirigami.Action {
                text: i18n("Restart into Windows")
                icon.name: "system-reboot"
                onTriggered: {
                    windowsDialog.close();
                    windowsNext.run(["next"]);
                }
            },
            Kirigami.Action {
                text: i18n("Cancel")
                icon.name: "dialog-cancel"
                onTriggered: windowsDialog.close()
            }
        ]
    }
}
