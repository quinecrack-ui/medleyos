// SPDX-License-Identifier: Apache-2.0
//
// Remote Access page in System Settings > Security: turns on and off what
// medleyos-remote does, and shows how to connect. The README explains the rest.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import org.medleyos.cards
import org.medleyos.settings

KCM.SimpleKCM {
    id: root

    readonly property bool turnedOn: status.values.enabled === "yes"
    readonly property string address: status.values.address ?? ""
    readonly property string user: status.values.user ?? ""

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

    SettingsColumn {
        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            visible: text !== ""
            text: status.errorText || change.errorText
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

        Section {
            text: i18n("See and use the desktop of this computer from another one, over the internet. It works with Tailscale, a private network between your own devices: this computer does not answer on any other network, and nothing has to be opened in the router.")

            SwitchOption {
                id: turnedOnSwitch
                text: i18n("Let me use this computer from another one")
                detail: change.running ? i18n("This can take a minute…") : ""
                checked: root.turnedOn
                enabled: status.values.enabled !== undefined && !change.running && !status.running
                onToggled: checked ? onDialog.open() : change.run(["off", "--machine"])
            }
        }

        Section {
            visible: root.address !== ""
            title: i18n("How to connect")
            text: i18n("On the other computer, install Tailscale and sign in with the same account. Then use a remote desktop (RDP) program with this address, and the name and password of your account in MedleyOS. The screen appears locked, and the same password unlocks it. Try it before you need it.")
            note: i18n("If the picture freezes, run \"medleyos-remote repair\" through SSH and connect again.")

            Option {
                text: i18n("Address")

                Kirigami.SelectableLabel {
                    text: root.address
                }
            }

            Option {
                text: i18n("User")

                Kirigami.SelectableLabel {
                    text: root.user
                }
            }

            Option {
                text: i18n("SSH")

                Kirigami.SelectableLabel {
                    text: `ssh ${root.user}@${root.address}`
                }
            }
        }

        Section {
            title: i18n("What changes while it is on")

            Option {
                iconName: "system-suspend"
                text: i18n("The computer does not sleep")
                detail: i18n("When it starts, it signs in by itself and locks the screen, because the remote desktop only works inside a session.")
            }

            Option {
                iconName: "medleyos-updates"
                text: i18n("Updates are tried first")
                detail: i18n("After an update, MedleyOS asks whether the new version works. If nobody answers in 20 minutes, the computer restarts into the version it had.")
            }

            Option {
                iconName: "system-shutdown"
                text: i18n("Do not shut it down from far away")
                detail: i18n("If you shut it down or restart into Windows, only somebody in front of it can bring it back.")
            }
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
