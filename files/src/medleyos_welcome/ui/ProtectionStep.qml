// SPDX-License-Identifier: Apache-2.0
//
// The three switches of the Virus Protection page of System Settings
// (kcm_medleyos_protection). Off unless the user turns them on.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.medleyos.welcome

Step {
    id: root

    readonly property bool loaded: status.values.copies !== undefined
    readonly property bool isolated: status.values.isolated === "yes"
    readonly property bool copiesOn: status.values.copies === "yes"
    readonly property bool antivirusOn: antivirusStatus.values.enabled === "yes"
    readonly property bool busy: status.running || isolate.running || copies.running

    Command {
        id: status
        program: "medleyos-protection"
        Component.onCompleted: run(["status", "--machine"])
        // After a cancelled password prompt or an error, put the switches
        // back to the real state.
        onFinished: {
            isolateSwitch.checked = Qt.binding(() => root.isolated);
            copiesSwitch.checked = Qt.binding(() => root.copiesOn);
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
        id: antivirusStatus
        program: "medleyos-antivirus"
        Component.onCompleted: run(["status", "--machine"])
        onFinished: {
            antivirusSwitch.checked = Qt.binding(() => root.antivirusOn);
            clamscanButton.checked = Qt.binding(() => antivirusStatus.values.engine === "clamscan");
            clamdButton.checked = Qt.binding(() => antivirusStatus.values.engine === "clamd");
        }
    }

    Command {
        id: antivirus
        program: "medleyos-antivirus"
        onFinished: antivirusStatus.run(["status", "--machine"])
    }

    iconName: "medleyos-protection"
    heading: i18n("Protection against viruses")

    Paragraph {
        text: i18n("Viruses made for Windows can also damage your files in MedleyOS. The antivirus can find some of them, the isolation keeps Windows programs away from your documents, and with the copies you can recover your files. None of them stops every virus, so open only programs that you trust.")
    }

    Paragraph {
        text: i18n("All of them are optional, and off unless you turn them on. You can change them later in System Settings > MedleyOS > Virus Protection.")
    }

    Kirigami.InlineMessage {
        Layout.fillWidth: true
        type: Kirigami.MessageType.Error
        visible: text !== ""
        text: antivirusStatus.errorText || antivirus.errorText || status.errorText || isolate.errorText || copies.errorText
    }

    Kirigami.Heading {
        level: 3
        text: i18n("Antivirus")
    }

    RowLayout {
        spacing: Kirigami.Units.largeSpacing

        QQC2.Switch {
            id: antivirusSwitch
            checked: root.antivirusOn
            enabled: antivirusStatus.values.enabled !== undefined && !antivirus.running && !antivirusStatus.running
            Accessible.name: antivirusLabel.text
            onToggled: antivirus.run([checked ? "enable" : "disable"])
        }

        Paragraph {
            id: antivirusLabel
            text: antivirus.running && antivirus.values.step === "signatures" ? i18n("Downloading the list of viruses…") : i18n("Look for viruses with ClamAV")
        }
    }

    Paragraph {
        text: i18n("Right click on a file or folder and choose \"Scan for Viruses\". ClamAV is free and open source, and recognizes fewer viruses than paid antivirus programs. Nothing is deleted or moved unless you ask.")
    }

    Paragraph {
        text: i18n("It also scans your files once a day and updates its list of viruses every two days. You can change when in System Settings.")
    }

    // --- clamscan or clamd ---

    QQC2.RadioButton {
        id: clamscanButton
        text: i18n("Save memory (clamscan)")
        checked: antivirusStatus.values.engine === "clamscan"
        enabled: antivirusStatus.values.enabled !== undefined && !antivirus.running && !antivirusStatus.running
        onClicked: antivirus.run(["engine", "clamscan"])
    }

    Paragraph {
        Layout.leftMargin: Kirigami.Units.gridUnit * 1.5
        text: i18n("It loads the list of viruses for each scan. Each one takes about 6 seconds to start, more with a hard disk, and uses about 1 GB of memory until it ends. The rest of the time it uses nothing.")
    }

    QQC2.RadioButton {
        id: clamdButton
        text: i18n("Scan at once (clamd)")
        checked: antivirusStatus.values.engine === "clamd"
        enabled: antivirusStatus.values.enabled !== undefined && !antivirus.running && !antivirusStatus.running
        onClicked: antivirus.run(["engine", "clamd"])
    }

    Paragraph {
        Layout.leftMargin: Kirigami.Units.gridUnit * 1.5
        text: i18n("It keeps the list of viruses loaded, so a small file takes less than a second. In exchange, about 1 GB of memory is in use all the time, also when there is no scan.")
    }

    Paragraph {
        text: i18n("Both find the same viruses, and take about the same time to scan all your files.")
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
        text: i18n("Programs that are already open keep their access until you close them. Steam games do not change. In System Settings you can choose which programs are not isolated.")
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
        text: i18n("If a virus damages your files, you can get them back from an earlier day. What you change or delete takes up space until its copies expire. In System Settings you can choose how often to copy and for how long. Games, Android and Windows programs are not copied.")
    }

    Paragraph {
        text: i18n("The copies are on the same disk, so they do not replace a backup on another one.")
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
