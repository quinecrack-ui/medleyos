// SPDX-License-Identifier: Apache-2.0
//
// Games page in System Settings > MedleyOS: the installed Steam games whose
// anti-cheat does not work on Linux, and the restart into Windows for them.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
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

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Paragraph {
            text: i18n("Some online games have an anti-cheat that only works on Windows, such as Vanguard (Valorant), Ricochet (Call of Duty), FACEIT or EA Javelin (Battlefield). MedleyOS does not try to bypass them.")
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            visible: games.errorText !== ""
            text: games.errorText
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: games.values.installed !== undefined && !games.running && root.failing.length === 0
            type: games.values.installed === "0" ? Kirigami.MessageType.Information : Kirigami.MessageType.Positive
            text: games.values.installed === "0" ? i18n("There are no Steam games installed yet.")
                                                 : i18n("None of your installed Steam games is known to fail because of its anti-cheat.")
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            visible: root.failing.length > 0
            type: Kirigami.MessageType.Warning
            text: i18np("One of your games will not work, or not online:", "%1 of your games will not work, or not online:", root.failing.length)
        }

        Repeater {
            model: root.failing

            Check {
                required property var modelData
                level: "error"
                text: modelData.name
                detail: root.reason(modelData)
            }
        }

        Repeater {
            model: root.unofficial

            Check {
                required property var modelData
                level: "warning"
                text: modelData.name
                detail: i18n("It works, but its developer does not support Linux officially.")
            }
        }

        RowLayout {
            spacing: Kirigami.Units.smallSpacing

            QQC2.Button {
                text: i18n("Look Again")
                icon.name: "view-refresh"
                enabled: !games.running
                onClicked: games.run(["--machine"])
            }

            QQC2.Button {
                text: i18n("See the Full List")
                icon.name: "internet-services"
                onClicked: Qt.openUrlExternally("https://areweanticheatyet.com")
            }
        }

        Paragraph {
            visible: games.values.list !== undefined
            opacity: 0.75
            text: i18n("List of %1.", new Date(games.values.list + "T12:00:00").toLocaleDateString(Qt.locale(), Locale.LongFormat))
        }

        Kirigami.Heading {
            Layout.topMargin: Kirigami.Units.gridUnit
            level: 3
            text: i18n("Restart into Windows")
        }

        Paragraph {
            visible: windows.values.windows === "no"
            text: i18n("This computer has no Windows to restart into.")
        }

        ColumnLayout {
            Layout.fillWidth: true
            visible: windows.values.windows === "yes"
            spacing: Kirigami.Units.largeSpacing

            Kirigami.InlineMessage {
                Layout.fillWidth: true
                type: Kirigami.MessageType.Error
                visible: windowsNext.errorText !== ""
                text: windowsNext.errorText
            }

            QQC2.Button {
                text: i18n("Restart into Windows…")
                icon.name: "system-reboot"
                enabled: !windowsNext.running
                onClicked: windowsDialog.open()
            }

            Paragraph {
                text: i18n("Use this to play the games that only work on Windows, such as Valorant. The computer restarts straight into the Windows that you already have, so you do not have to choose it in the boot menu or in the BIOS.")
            }

            Paragraph {
                text: i18n("It works only once. When you finish playing, restart from Windows as usual, and the system that normally starts on this computer opens. Nothing on your disks changes.")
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
