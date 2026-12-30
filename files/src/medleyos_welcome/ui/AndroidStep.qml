// SPDX-License-Identifier: Apache-2.0

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.medleyos.welcome

Step {
    id: root

    readonly property bool ready: status.values.android === "yes"

    iconName: "medleyos-android"
    heading: i18n("Android apps")

    Command {
        id: status
        program: "medleyos-android"
        Component.onCompleted: run(["status", "--machine"])
    }

    Command {
        id: setup
        program: "medleyos-android"
        asRoot: true
        onFinished: status.run(["status", "--machine"])
    }

    Paragraph {
        text: i18n("Waydroid runs Android apps in windows, next to the others. MedleyOS includes Waydroid, but Android itself has to be downloaded.")
    }

    Kirigami.InlineMessage {
        Layout.fillWidth: true
        type: Kirigami.MessageType.Warning
        visible: status.values.rendering === "software"
        text: i18n("Android cannot use the graphics card of this computer. That happens with Nvidia cards and in virtual machines. Android will draw with the processor, so simple apps work, but games and video will be slow. The assistant configures it that way.")
    }

    Kirigami.InlineMessage {
        Layout.fillWidth: true
        type: Kirigami.MessageType.Positive
        visible: root.ready && !setup.running
        text: status.values.google === "yes" ? i18n("Android is set up, with Google Apps. Open Waydroid from the application menu.")
                                             : i18n("Android is set up, without Google Apps. Open Waydroid from the application menu.")
    }

    Kirigami.InlineMessage {
        Layout.fillWidth: true
        type: Kirigami.MessageType.Error
        visible: setup.errorText !== ""
        text: setup.errorText
    }

    // Waydroid's own words, to look them up or report them.
    Paragraph {
        visible: setup.errorText !== "" && setup.values.detail !== undefined
        opacity: 0.75
        text: i18n("Waydroid said: %1", setup.values.detail ?? "")
    }

    ColumnLayout {
        Layout.fillWidth: true
        visible: !root.ready && !setup.running && status.values.android !== undefined
        spacing: Kirigami.Units.largeSpacing

        QQC2.RadioButton {
            id: plain
            checked: true
            text: i18n("Without Google Apps")
        }

        QQC2.RadioButton {
            id: google
            text: i18n("With Google Apps (Play Store)")
        }

        Paragraph {
            visible: google.checked
            text: i18n("Google does not certify Waydroid. To use the Play Store you have to register this device with your Google account; the Waydroid documentation explains how.")
        }

        QQC2.Button {
            visible: google.checked
            text: i18n("How to Register the Device")
            icon.name: "internet-services"
            onClicked: Qt.openUrlExternally("https://docs.waydro.id/faq/google-play-certification")
        }

        Paragraph {
            text: i18n("The download is more than 1 GB and needs an internet connection. If you do not have one now, leave this step for later.")
        }

        QQC2.Button {
            text: setup.errorText !== "" ? i18n("Try Again") : i18n("Download and Set Up")
            icon.name: setup.errorText !== "" ? "view-refresh" : "download"
            onClicked: setup.run(["setup", "--machine"].concat(google.checked ? ["--google"] : []))
        }
    }

    ColumnLayout {
        Layout.fillWidth: true
        visible: setup.running

        Paragraph {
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
        }

        QQC2.ProgressBar {
            Layout.fillWidth: true
            readonly property bool downloading: setup.values.step === "system" || setup.values.step === "vendor"

            // At 100 it is being checked and extracted, which takes a while.
            indeterminate: !downloading || setup.values.progress === undefined || Number(setup.values.progress) >= 100
            from: 0
            to: 100
            value: Number(setup.values.progress ?? 0)
        }

        Paragraph {
            opacity: 0.75
            text: i18n("You can go on with the other steps. Do not close the assistant until it finishes.")
        }
    }
}
