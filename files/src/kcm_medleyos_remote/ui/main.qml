// SPDX-License-Identifier: Apache-2.0
//
// Remote Access page in System Settings > Security: turns on and off what
// medleyos-remote does, and shows how to connect. The README explains the rest.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import org.medleyos.settings

KCM.SimpleKCM {
    id: root

    readonly property bool turnedOn: status.values.enabled === "yes"
    readonly property string address: status.values.address ?? ""
    readonly property string user: status.values.user ?? ""

    component Paragraph: QQC2.Label {
        Layout.fillWidth: true
        textFormat: Text.PlainText
        wrapMode: Text.WordWrap
    }

    // Text that can be selected and copied.
    component Value: Kirigami.SelectableLabel {
        Layout.fillWidth: true
    }

    Command {
        id: status
        program: "medleyos-remote"
        Component.onCompleted: run(["status", "--machine"])
        // After a cancelled password prompt or an error, put the switch back
        // to the real state.
        onFinished: turnedOnSwitch.checked = Qt.binding(() => root.turnedOn)
    }

    Command {
        id: change
        program: "medleyos-remote"
        asRoot: true
        onFinished: status.run(["status", "--machine"])
    }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Paragraph {
            text: i18n("See and use the desktop of this computer from another one, over the internet. It works with Tailscale, a private network between your own devices: this computer does not answer on any other network, and nothing has to be opened in the router.")
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            visible: text !== ""
            text: status.errorText || change.errorText
        }

        RowLayout {
            spacing: Kirigami.Units.largeSpacing

            QQC2.Switch {
                id: turnedOnSwitch
                // No "On" or "Off" text: the color says it.
                checked: root.turnedOn
                enabled: status.values.enabled !== undefined && !change.running && !status.running
                Accessible.name: label.text
                onToggled: checked ? onDialog.open() : change.run(["off", "--machine"])
            }

            Paragraph {
                id: label
                text: change.running ? i18n("This can take a minute…") : i18n("Let me use this computer from another one")
            }

            QQC2.BusyIndicator {
                visible: change.running
                running: visible
            }
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Information
            visible: change.running && change.values.link !== undefined
            text: i18n("Sign in to Tailscale, or create an account, to continue. This page waits for you.")
            actions: Kirigami.Action {
                text: i18n("Sign In")
                icon.name: "internet-services"
                onTriggered: Qt.openUrlExternally(change.values.link)
            }
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Warning
            visible: root.turnedOn && root.address === "" && !change.running
            text: i18n("It is on, but this computer is not connected to Tailscale.")
            actions: Kirigami.Action {
                text: i18n("Connect")
                icon.name: "network-connect"
                onTriggered: change.run(["on", "--machine"])
            }
        }

        Kirigami.Heading {
            Layout.topMargin: Kirigami.Units.gridUnit
            visible: root.address !== ""
            level: 3
            text: i18n("How to connect")
        }

        Paragraph {
            visible: root.address !== ""
            text: i18n("On the other computer, install Tailscale and sign in with the same account. Then use a remote desktop (RDP) program with this address, and the name and password of your account in MedleyOS. The screen appears locked, and the same password unlocks it. Try it before you need it.")
        }

        GridLayout {
            visible: root.address !== ""
            columns: 2
            columnSpacing: Kirigami.Units.largeSpacing

            QQC2.Label {
                text: i18n("Address:")
            }
            Value {
                text: root.address
            }
            QQC2.Label {
                text: i18n("User:")
            }
            Value {
                text: root.user
            }
            QQC2.Label {
                text: i18n("SSH:")
            }
            Value {
                text: `ssh ${root.user}@${root.address}`
            }
        }

        Paragraph {
            visible: root.address !== ""
            opacity: 0.75
            text: i18n("If the picture freezes, run \"medleyos-remote repair\" through SSH and connect again.")
        }

        Kirigami.Heading {
            Layout.topMargin: Kirigami.Units.gridUnit
            level: 3
            text: i18n("What changes while it is on")
        }

        Paragraph {
            text: i18n("The computer does not sleep. When it starts, it signs in by itself and locks the screen, because the remote desktop only works inside a session.")
        }

        Paragraph {
            text: i18n("After an update, MedleyOS asks whether the new version works. If nobody answers in 20 minutes, the computer restarts into the version it had.")
        }

        Paragraph {
            text: i18n("Do not shut it down or restart into Windows from far away: only somebody in front of it could bring it back.")
        }
    }

    Kirigami.PromptDialog {
        id: onDialog

        property bool accepted: false

        title: i18n("Turn On Remote Access?")
        subtitle: i18n("Whoever gets into your Tailscale account can try your password. Use a good password in MedleyOS, and turn on two-step verification in the account that you use for Tailscale.")
        standardButtons: Kirigami.Dialog.NoButton
        customFooterActions: [
            Kirigami.Action {
                text: i18n("Turn On")
                icon.name: "medleyos-remote"
                onTriggered: {
                    onDialog.accepted = true;
                    onDialog.close();
                    change.run(["on", "--machine"]);
                }
            },
            Kirigami.Action {
                text: i18n("Cancel")
                icon.name: "dialog-cancel"
                onTriggered: onDialog.close()
            }
        ]
        onOpened: accepted = false
        // Closed in any other way, the switch goes back to the real state.
        onClosed: {
            if (!accepted) {
                turnedOnSwitch.checked = Qt.binding(() => root.turnedOn);
            }
        }
    }
}
