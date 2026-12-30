// SPDX-License-Identifier: Apache-2.0
//
// Virus Protection page in System Settings > MedleyOS: the antivirus
// (Antivirus.qml), the isolation of Windows programs and the copies of the home
// folder, with medleyos-protection. The assistant has the same three switches
// (medleyos_welcome/ui/ProtectionStep.qml).

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import org.medleyos.settings

KCM.SimpleKCM {
    id: root

    readonly property bool loaded: status.values.copies !== undefined
    readonly property bool isolated: status.values.isolated === "yes"
    readonly property bool copiesOn: status.values.copies === "yes"
    readonly property bool busy: status.running || isolate.running || copies.running
    // {id, isolated, name} of each installed Windows program.
    property list<var> programs: []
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
        // After a cancelled password prompt or an error, put the switches
        // back to the real state.
        onFinished: {
            isolateSwitch.checked = Qt.binding(() => root.isolated);
            copiesSwitch.checked = Qt.binding(() => root.copiesOn);
            root.programs = status.all("program").map(line => {
                const [id, isolated, ...name] = line.split("|");
                return { id, isolated: isolated === "yes", name: name.join("|") };
            });
            root.found = status.all("copy");
            everyBox.currentIndex = everyBox.indexOfValue(Number(status.values.every));
            keepBox.value = Number(status.values.keep);
            freeBox.value = Number(status.values.minfree);
        }
    }

    Command {
        id: isolate
        program: "medleyos-protection"
        onFinished: status.run(["status", "--machine"])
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

    function changed() {
        return Number(everyBox.currentValue) !== Number(status.values.every)
            || keepBox.value !== Number(status.values.keep) || freeBox.value !== Number(status.values.minfree);
    }

    function askToDelete(name) {
        deleteDialog.name = name;
        deleteDialog.open();
    }

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        Paragraph {
            text: i18n("Viruses made for Windows can also damage your files in MedleyOS. The antivirus can find some of them, the isolation keeps Windows programs away from your documents, and with the copies you can recover your files. None of them stops every virus, so open only programs that you trust.")
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            visible: text !== ""
            text: status.errorText || isolate.errorText || copies.errorText || show.errorText
        }

        Antivirus {
            Layout.fillWidth: true
        }

        Kirigami.Heading {
            Layout.topMargin: Kirigami.Units.gridUnit
            level: 3
            text: i18n("Isolate Windows programs")
        }

        RowLayout {
            spacing: Kirigami.Units.largeSpacing

            QQC2.Switch {
                id: isolateSwitch
                checked: root.isolated
                enabled: root.loaded && !root.busy
                Accessible.name: isolateLabel.text
                onToggled: isolate.run(["isolate", checked ? "on" : "off"])
            }

            Paragraph {
                id: isolateLabel
                text: i18n("Windows programs cannot change your documents")
            }
        }

        Paragraph {
            text: i18n("It affects the programs that you open with a double click. They can only save in their own space and in the folder \"Windows\" of your home folder, which they see as drive W:. Put there the documents that you want to open with them. They can still read the folder of the file that you open.")
        }

        Paragraph {
            text: i18n("Programs that are already open keep their access until you close them. Steam games do not change.")
        }

        Paragraph {
            visible: root.isolated && root.programs.length > 0
            text: i18n("These programs are installed. Turn off the isolation of the ones that need your documents, such as 7-Zip, and that you trust.")
        }

        Repeater {
            model: root.isolated ? root.programs : []

            RowLayout {
                id: program

                required property var modelData
                spacing: Kirigami.Units.largeSpacing

                QQC2.Switch {
                    checked: program.modelData.isolated
                    enabled: !root.busy
                    Accessible.name: programLabel.text
                    onToggled: isolate.run(["isolate-app", program.modelData.id, checked ? "on" : "off"])
                }

                Paragraph {
                    id: programLabel
                    text: program.modelData.isolated ? i18n("%1: isolated", program.modelData.name) : i18n("%1: works normally", program.modelData.name)
                }
            }
        }

        Paragraph {
            visible: isolate.running
            text: i18n("This can take a minute…")
        }

        Paragraph {
            visible: root.isolated && root.programs.length > 0
            opacity: 0.75
            text: i18n("MedleyOS makes a copy of the Windows folders for each of them, so that the isolated programs cannot change it. It protects them from that moment: if there was a virus already, it is copied too. Programs that you open without installing them are always isolated.")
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
                text: copies.running ? i18n("This can take a minute…") : i18n("Copy your files from time to time")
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
            text: i18n("If a virus damages your files, you can get them back from an earlier day. What you change or delete takes up space until its copies expire. Games, Android and Windows programs are not copied.")
        }

        Paragraph {
            text: i18n("The copies are on the same disk, so they do not replace a backup on another one.")
        }

        GridLayout {
            columns: 2
            columnSpacing: Kirigami.Units.largeSpacing
            enabled: root.loaded && !root.busy && status.values.supported === "yes"

            QQC2.Label {
                text: i18n("Make a copy:")
            }

            QQC2.ComboBox {
                id: everyBox
                textRole: "text"
                valueRole: "value"
                Accessible.name: i18n("Make a copy:")
                model: [
                    { value: 6, text: i18n("Every 6 hours") },
                    { value: 12, text: i18n("Every 12 hours") },
                    { value: 24, text: i18n("Every day") },
                    { value: 48, text: i18n("Every 2 days") },
                    { value: 168, text: i18n("Every week") }
                ]
            }

            QQC2.Label {
                text: i18n("Keep each copy (days):")
            }

            QQC2.SpinBox {
                id: keepBox
                from: 1
                to: 365
                editable: true
                Accessible.name: i18n("Keep each copy (days):")
            }

            QQC2.Label {
                text: i18n("Free disk space needed to make one (%):")
            }

            QQC2.SpinBox {
                id: freeBox
                from: 1
                to: 50
                editable: true
                Accessible.name: i18n("Free disk space needed to make one (%):")
            }

            Item {}

            QQC2.Button {
                text: i18n("Apply")
                icon.name: "dialog-ok-apply"
                enabled: root.changed()
                onClicked: copies.run(["copies", "set", everyBox.currentValue, keepBox.value, freeBox.value])
            }
        }

        Paragraph {
            opacity: 0.75
            text: i18n("The two newest copies are never deleted by themselves, even if they are older.")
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

                QQC2.Button {
                    text: i18n("Delete")
                    icon.name: "edit-delete"
                    enabled: !root.busy
                    Accessible.name: i18n("Delete the copy of %1", modelData)
                    onClicked: root.askToDelete(modelData)
                }
            }
        }

        Paragraph {
            visible: root.found.length > 0
            opacity: 0.75
            text: i18n("To recover a file, open a copy and drag the file to your folder.")
        }

        QQC2.Button {
            visible: root.found.length > 1
            enabled: !root.busy
            text: i18n("Delete All Copies")
            icon.name: "edit-delete"
            onClicked: root.askToDelete("all")
        }
    }

    Kirigami.PromptDialog {
        id: deleteDialog

        property string name

        title: name === "all" ? i18n("Delete All Copies?") : i18n("Delete This Copy?")
        subtitle: i18n("It is deleted for all the users of this computer, and cannot be recovered. Your current files do not change.")
        standardButtons: Kirigami.Dialog.NoButton
        customFooterActions: [
            Kirigami.Action {
                text: i18n("Delete")
                icon.name: "edit-delete"
                onTriggered: {
                    deleteDialog.close();
                    copies.run(["copies", "delete", deleteDialog.name]);
                }
            },
            Kirigami.Action {
                text: i18n("Cancel")
                icon.name: "dialog-cancel"
                onTriggered: deleteDialog.close()
            }
        ]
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
