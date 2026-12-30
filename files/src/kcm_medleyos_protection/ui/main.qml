// SPDX-License-Identifier: Apache-2.0
//
// Virus Protection page in System Settings > MedleyOS: copies the home
// folder once a day, with medleyos-protection. The assistant has the same switch
//  (medleyos_welcome/ui/ProtectionStep.qml).

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import org.medleyos.settings

KCM.SimpleKCM {
    id: root

    readonly property bool loaded: status.values.copies !== undefined
    readonly property bool copiesOn: status.values.copies === "yes"
    readonly property bool busy: status.running || copies.running
    // Names of the copies, newest first.
    property list<string> found: []

    component Paragraph: QQC2.Label {
        Layout.fillWidth: true
        textFormat: Text.PlainText
        wrapMode: Text.WordWrap
    }

    Command {
        id: status
        program: "medleyos-protection"
        Component.onCompleted: run(["status", "--machine"])
        // After a cancelled password prompt or an error, put the switch
        // back to the real state.
        onFinished: {
            copiesSwitch.checked = Qt.binding(() => root.copiesOn);
            root.found = status.all("copy");
        }
    }

    Command {
        id: copies
        program: "medleyos-protection"
        asRoot: true
        onFinished: status.run(["status", "--machine"])
    }

    Command {
        id: show
        program: "medleyos-protection"
    }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Paragraph {
            text: i18n("Viruses made for Windows can also damage your files in MedleyOS. With a copy of each day, you can get them back. Copies do not stop viruses, so open only programs that you trust.")
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            visible: text !== ""
            text: status.errorText || copies.errorText || show.errorText
        }

        Kirigami.Heading {
            Layout.topMargin: Kirigami.Units.gridUnit
            level: 3
            text: i18n("Automatic copies")
        }

        RowLayout {
            spacing: Kirigami.Units.largeSpacing

            QQC2.Switch {
                id: copiesSwitch
                checked: root.copiesOn
                enabled: root.loaded && !root.busy && (root.copiesOn || status.values.supported === "yes")
                Accessible.name: copiesLabel.text
                onToggled: checked ? copies.run(["copies", "on"]) : offDialog.open()
            }

            Paragraph {
                id: copiesLabel
                text: copies.running ? i18n("This can take a minute…") : i18n("Copy your files once a day and keep each copy for a week")
            }
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Information
            visible: status.values.supported === "no"
            text: i18n("This computer cannot make these copies, because its home folder does not use the Btrfs file system.")
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Warning
            visible: root.copiesOn && status.values.space === "no"
            text: i18n("The disk is almost full. New copies are not made until there is more free space.")
        }

        Paragraph {
            text: i18n("If a virus damages your files, you can get them back from an earlier day. What you change or delete takes up space until its copies are a week old. Games, Android and Windows programs are not copied.")
        }

        Paragraph {
            text: i18n("The copies are on the same disk, so they do not replace a backup on another one.")
        }

        Repeater {
            model: root.found

            RowLayout {
                required property string modelData
                spacing: Kirigami.Units.largeSpacing

                QQC2.Label {
                    text: Qt.formatDateTime(Date.fromLocaleString(Qt.locale("C"), modelData, "yyyy-MM-dd HH.mm"), Qt.locale().dateTimeFormat(Locale.ShortFormat))
                    textFormat: Text.PlainText
                }

                QQC2.Button {
                    text: i18n("Open")
                    icon.name: "document-open-folder"
                    Accessible.name: i18n("Open the copy of %1", modelData)
                    onClicked: show.run(["open", modelData])
                }
            }
        }

        Paragraph {
            visible: root.found.length > 0
            opacity: 0.75
            text: i18n("To recover a file, open a copy and drag the file to your folder.")
        }
    }

    Kirigami.PromptDialog {
        id: offDialog

        property bool accepted: false

        title: i18n("Turn Off Automatic Copies?")
        subtitle: i18n("The copies that exist now are deleted, for all the users of this computer. Your current files do not change.")
        standardButtons: Kirigami.Dialog.NoButton
        customFooterActions: [
            Kirigami.Action {
                text: i18n("Turn Off and Delete")
                icon.name: "edit-delete"
                onTriggered: {
                    offDialog.accepted = true;
                    offDialog.close();
                    copies.run(["copies", "off"]);
                }
            },
            Kirigami.Action {
                text: i18n("Cancel")
                icon.name: "dialog-cancel"
                onTriggered: offDialog.close()
            }
        ]
        onOpened: accepted = false
        // Closed in any other way, the switch goes back to the real state.
        onClosed: {
            if (!accepted) {
                copiesSwitch.checked = Qt.binding(() => root.copiesOn);
            }
        }
    }
}
