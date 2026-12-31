// SPDX-License-Identifier: Apache-2.0
//
// Android Apps page in System Settings > MedleyOS: downloads Android, with or
// without Google Apps, and turns on the translator for ARM apps.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import org.medleyos.cards
import org.medleyos.settings

KCM.SimpleKCM {
    id: root

    readonly property bool loaded: status.values.android !== undefined
    readonly property bool ready: status.values.android === "yes"
    readonly property bool google: status.values.google === "yes"
    readonly property bool armOn: status.values.arm === "yes"
    readonly property bool busy: setup.running || arm.running

    function refresh() {
        status.run(["status", "--machine"]);
    }

    function download(google) {
        setup.run(["setup", "--machine"].concat(google ? ["--google"] : []));
    }

    Command {
        id: status
        program: "medleyos-android"
        Component.onCompleted: root.refresh()
        // After a cancelled password prompt or an error, put the switch back
        // to the real state.
        onFinished: {
            armSwitch.checked = Qt.binding(() => root.armOn);
            googleSwitch.checked = Qt.binding(() => root.google);
        }
    }

    Command {
        id: setup
        program: "medleyos-android"
        asRoot: true
        onFinished: root.refresh()
    }

    Command {
        id: arm
        program: "medleyos-android"
        asRoot: true
        onFinished: root.refresh()
    }

    SettingsColumn {
        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            visible: text !== ""
            text: status.errorText || setup.errorText || arm.errorText
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Warning
            visible: status.values.rendering === "software"
            text: i18n("Android cannot use the graphics card of this computer. That happens with Nvidia cards and in virtual machines. Android draws with the processor, so simple apps work, but games and video are slow.")
        }

        Section {
            title: i18n("Android")
            text: i18n("Open an .apk file with a double click to install an Android app. The first time, Android itself is downloaded, without Google Apps. You can also do it here.")
            // Waydroid's own words, to look them up or report them.
            note: setup.errorText !== "" && setup.values.detail !== undefined ? i18n("Waydroid said: %1", setup.values.detail) : ""

            Option {
                visible: !setup.running
                iconName: "medleyos-android"
                text: !root.loaded ? i18n("Looking at the state of Android…")
                    : !root.ready ? i18n("Android is not set up")
                    : root.google ? i18n("Android is set up, with Google Apps") : i18n("Android is set up, without Google Apps")
                detail: root.ready ? i18n("Downloading it again repairs it. Your apps and their data are kept. The download is more than 1 GB.")
                                   : i18n("The download is more than 1 GB and needs an internet connection.")

                QQC2.Button {
                    enabled: root.loaded && !root.busy
                    text: root.ready ? i18n("Download Again") : i18n("Download and Set Up")
                    icon.name: "download"
                    onClicked: root.download(googleSwitch.checked)
                }
            }

            ProgressOption {
                readonly property bool downloading: setup.values.step === "system" || setup.values.step === "vendor"

                visible: setup.running
                text: {
                    switch (setup.values.step) {
                    case "system":
                        return i18n("Downloading Android (part 1 of 2)…");
                    case "vendor":
                        return i18n("Downloading Android (part 2 of 2)…");
                    case "configure":
                        return i18n("Configuring Android…");
                    default:
                        return i18n("Preparing the download…");
                    }
                }
                detail: i18n("Do not close this page until it finishes.")
                // At 100 it is being checked and extracted, which takes a while.
                indeterminate: !downloading || setup.values.progress === undefined || Number(setup.values.progress) >= 100
                value: Number(setup.values.progress ?? 0)
            }

            Option {
                visible: root.ready
                iconName: "window-duplicate"
                text: i18n("Several apps at once")
                detail: i18n("An app that is maximized hides the other Android apps, and stays maximized the next time. To see several at once, press F11 or its maximize button again, and drag its edges to make it larger.")
            }
        }

        Section {
            title: i18n("Google Apps")

            SwitchOption {
                id: googleSwitch
                text: i18n("Google Apps")
                detail: i18n("Play Store and Google services, for the apps that need them")
                checked: root.google
                enabled: root.loaded && !root.busy && !status.running
                // Before Android is set up there is nothing to change: the
                // switch only chooses what the button downloads.
                onToggled: {
                    if (root.ready) {
                        googleDialog.turnOn = checked;
                        googleDialog.open();
                    }
                }
            }

            Option {
                visible: googleSwitch.checked
                text: i18n("Register this device")
                detail: i18n("Google does not certify Waydroid. To use the Play Store you have to register this device with your Google account; the Waydroid documentation explains how.")

                QQC2.Button {
                    text: i18n("How to Register the Device")
                    icon.name: "internet-services"
                    onClicked: Qt.openUrlExternally("https://docs.waydro.id/faq/google-play-certification")
                }
            }
        }

        Section {
            title: i18n("Apps for 64-bit ARM processors")
            text: i18n("Many apps are made only for the processors of phones, and Android rejects them as not compatible. Turn this on to install them: it downloads Teto (8 MB), an open source translator.")
            note: i18n("It is experimental. Some of these apps do not work or are slow, and apps made only for 32-bit ARM processors still cannot be installed. If Android stops starting, turn it off. The apps that already worked, 32-bit ones included, keep working the same with it on or off.")

            SwitchOption {
                id: armSwitch
                text: i18n("Translator for apps made only for phones")
                detail: arm.running ? i18n("This can take a minute…") : i18n("Changing it closes the Android apps that are open. Your apps and their data are kept.")
                checked: root.armOn
                enabled: root.ready && !root.busy && !status.running
                onToggled: arm.run(["arm", checked ? "on" : "off"])
            }
        }
    }

    Kirigami.PromptDialog {
        id: googleDialog

        property bool turnOn: false
        property bool accepted: false

        title: turnOn ? i18n("Turn On Google Apps?") : i18n("Turn Off Google Apps?")
        subtitle: turnOn ? i18n("Android is downloaded again (more than 1 GB) and the Android apps that are open are closed. Your apps and their data are kept. If you turn Google Apps off later, the apps that need them stop working.") : i18n("Android is downloaded again (more than 1 GB) and the Android apps that are open are closed. Your apps and their data are kept, but the apps that need Google Apps stop working, and the Play Store and its session are removed.")
        standardButtons: Kirigami.Dialog.NoButton
        customFooterActions: [
            Kirigami.Action {
                text: googleDialog.turnOn ? i18n("Turn On Anyway") : i18n("Turn Off Anyway")
                icon.name: "download"
                onTriggered: {
                    googleDialog.accepted = true;
                    googleDialog.close();
                    root.download(googleDialog.turnOn);
                }
            },
            Kirigami.Action {
                text: i18n("Cancel")
                icon.name: "dialog-cancel"
                onTriggered: googleDialog.close()
            }
        ]
        onOpened: accepted = false
        // Closed in any other way, the switch goes back to the real state.
        onClosed: {
            if (!accepted) {
                googleSwitch.checked = Qt.binding(() => root.google);
            }
        }
    }
}
