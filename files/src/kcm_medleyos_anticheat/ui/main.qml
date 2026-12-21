// SPDX-License-Identifier: Apache-2.0
//
// Anti-Cheat page in System Settings > Security & Privacy. A single switch
// turns the Easy Anti-Cheat kernel arguments on or off for the next boot.
// The switch uses the theme's highlight color when on (with the MedleyOS
// color scheme, the teal of the wallpaper hexagons, #1fa89a) and gray when off.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

KCM.SimpleKCM {
    id: root

    readonly property bool loaded: kcm.nextState !== ""
    readonly property bool supportOn: kcm.nextState === "on"
    readonly property bool restartPending: loaded && kcm.nowState !== kcm.nextState
    // Turning it on is blocked; turning it off is always allowed.
    readonly property bool canTurnOn: kcm.blocker === ""

    function blockerText(code) {
        switch (code) {
        case "secure-boot-nvidia":
            return i18n("Secure Boot is off. With it off, the anti-cheat settings stop the Nvidia driver from loading and the computer would start with a black screen. Enable Secure Boot in the firmware setup, then come back here.");
        case "unsigned-modules":
            return i18n("Unsigned kernel modules were loaded during this session, and the anti-cheat settings would stop them from loading. Remove them and restart the computer, then come back here.");
        case "iommu-off":
            return i18n("The IOMMU is turned off with a kernel argument, usually because this hardware has problems with it on. Support cannot be turned on while it is off.");
        default:
            return code;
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

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Information
            visible: root.restartPending && !kcm.busy
            text: i18n("Restart the computer to apply the change.")
            actions: Kirigami.Action {
                text: i18n("Restart Now")
                icon.name: "system-reboot"
                onTriggered: kcm.restartNow()
            }
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Warning
            visible: root.loaded && !root.canTurnOn && !root.supportOn
            text: root.blockerText(kcm.blocker)
        }
    }

    Kirigami.FormLayout {
        RowLayout {
            Kirigami.FormData.label: i18n("Support for games with Easy Anti-Cheat:")
            spacing: Kirigami.Units.largeSpacing

            QQC2.Switch {
                id: supportSwitch
                // No "On" or "Off" text: the color says it.
                checked: root.supportOn
                // Disabled while the command runs, and when it cannot be
                // turned on (it can always be turned off).
                enabled: root.loaded && !kcm.busy && (root.supportOn || root.canTurnOn)
                Accessible.name: i18n("Support for games with Easy Anti-Cheat")
                onToggled: kcm.setSupport(checked)
            }

            QQC2.BusyIndicator {
                visible: kcm.busy
                running: visible
                implicitHeight: supportSwitch.implicitHeight
                implicitWidth: implicitHeight
            }
        }

        QQC2.Label {
            Layout.maximumWidth: Kirigami.Units.gridUnit * 26
            wrapMode: Text.WordWrap
            text: i18n("Needed by games that use Easy Anti-Cheat on Linux, such as Fortnite. It turns on kernel lockdown and other kernel settings, which disable hibernation and block undervolting and some fan control tools. Leave it off if you do not play these games.")
        }

        QQC2.Label {
            Layout.maximumWidth: Kirigami.Units.gridUnit * 26
            visible: kcm.nextState === "partial"
            wrapMode: Text.WordWrap
            text: i18n("Some of these settings are set and others are not. Turn the switch on to set all of them.")
        }

        QQC2.Button {
            Kirigami.FormData.label: i18n("Other requirements:")
            text: i18n("Check This Computer…")
            icon.name: "security-high"
            onClicked: kcm.checkRequirements()
        }
    }

    Connections {
        target: kcm

        // After a cancelled password prompt or an error, put the switch back
        // to the real state.
        function onStateRefreshed() {
            supportSwitch.checked = Qt.binding(() => root.supportOn);
        }

        function onRestartNeeded() {
            restartDialog.open();
        }
    }

    Kirigami.PromptDialog {
        id: restartDialog
        title: i18n("Restart Required")
        subtitle: i18n("To apply this change, you need to restart the computer.")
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
