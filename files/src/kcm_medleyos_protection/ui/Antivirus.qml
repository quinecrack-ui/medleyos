// SPDX-License-Identifier: Apache-2.0

// The antivirus in the Virus Protection page: everything that
// medleyos-antivirus can do. It never asks for a password, because it only
// uses files of the user.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.medleyos.cards
import org.medleyos.settings

ColumnLayout {
    id: root

    readonly property bool loaded: status.values.enabled !== undefined
    readonly property bool turnedOn: status.values.enabled === "yes"
    // A scan that this page or the right click menu started.
    readonly property bool scanning: scan.running || status.values.scanning === "yes"
    readonly property bool busy: change.running || update.running
    // {id, state, virus, path} of each file.
    property list<var> found: []

    function refresh() {
        status.run(["status", "--machine"]);
    }

    function moment(text) {
        return text ? Qt.formatDateTime(Date.fromLocaleString(Qt.locale("C"), text, "yyyy-MM-dd HH:mm"), Qt.locale().dateTimeFormat(Locale.ShortFormat)) : i18n("never");
    }

    spacing: Math.round(Kirigami.Units.gridUnit * 1.5)

    QQC2.ButtonGroup {
        id: engines
    }

    Command {
        id: status
        program: "medleyos-antivirus"
        Component.onCompleted: root.refresh()
        onFinished: {
            // Also after an error, put everything back to the real state.
            turnedOnSwitch.checked = Qt.binding(() => root.turnedOn);
            clamscanButton.checked = Qt.binding(() => status.values.engine === "clamscan");
            clamdButton.checked = Qt.binding(() => status.values.engine === "clamd");
            scansSwitch.checked = Qt.binding(() => status.values.scans === "yes");
            daysBox.currentIndex = daysBox.indexOfValue(Number(status.values.updatedays));
            updateTime.time = status.values.updatetime ?? "00:00";
            scanTime.time = status.values.scantime ?? "00:00";
            root.found = status.all("found").map(line => {
                const [id, state, virus, ...path] = line.split("|");
                return { id, state, virus, path: path.join("|") };
            });
        }
    }

    // While another program scans or clamd loads, look now and then if it has
    // finished.
    Timer {
        interval: 5000
        repeat: true
        running: root.visible && !scan.running && (status.values.scanning === "yes"
            || (root.turnedOn && status.values.engine === "clamd" && status.values.ready === "no"))
        onTriggered: root.refresh()
    }

    Command {
        id: change
        program: "medleyos-antivirus"
        onFinished: root.refresh()
    }

    Command {
        id: update
        program: "medleyos-antivirus"
        onFinished: root.refresh()
    }

    Command {
        id: scan
        program: "medleyos-antivirus"
        onFinished: root.refresh()
    }

    Command {
        id: stop
        property bool asked: false
        program: "medleyos-antivirus"
        onFinished: root.refresh()
    }

    Kirigami.InlineMessage {
        Layout.fillWidth: true
        type: Kirigami.MessageType.Error
        visible: text !== ""
        // A scan that the user stops ends without an explanation.
        text: status.errorText || change.errorText || update.errorText || (stop.asked ? "" : scan.errorText)
    }

    Section {
        title: i18n("Antivirus")
        text: i18n("Right click on a file or folder and choose \"Scan for Viruses\". ClamAV is free and open source, and recognizes fewer viruses than paid antivirus programs. Nothing is deleted or moved unless you ask.")
        note: i18n("Both ways to scan find the same viruses, and take about the same time to scan all your files.")

        SwitchOption {
            id: turnedOnSwitch
            text: i18n("Look for viruses with ClamAV")
            detail: change.running && change.values.step === "signatures" ? i18n("Downloading the list of viruses…") : i18n("It does not check files when you open them.")
            checked: root.turnedOn
            enabled: root.loaded && !root.busy && !status.running
            onToggled: change.run([checked ? "enable" : "disable"])
        }

        RadioOption {
            id: clamscanButton
            text: i18n("Save memory (clamscan)")
            detail: i18n("It loads the list of viruses for each scan. Each one takes about 6 seconds to start, more with a hard disk, and uses about 1 GB of memory until it ends. The rest of the time it uses nothing.")
            group: engines
            checked: status.values.engine === "clamscan"
            enabled: root.loaded && !root.busy && !status.running
            onClicked: change.run(["engine", "clamscan"])
        }

        RadioOption {
            id: clamdButton
            text: i18n("Scan at once (clamd)")
            detail: root.turnedOn && status.values.engine === "clamd" && status.values.ready === "no"
                ? i18n("clamd is loading the list of viruses. Until it finishes, scans use clamscan.")
                : i18n("It keeps the list of viruses loaded, so a small file takes less than a second. In exchange, about 1 GB of memory is in use all the time, also when there is no scan.")
            group: engines
            checked: status.values.engine === "clamd"
            enabled: root.loaded && !root.busy && !status.running
            onClicked: change.run(["engine", "clamd"])
        }
    }

    Section {
        visible: root.turnedOn
        title: i18n("Updates and scans")
        note: i18n("The daily scan looks at the files that changed, and once a week at all of them. It skips Steam, music, video, pictures and files larger than 400 MB. If the computer is off at that time, it is done later.")

        Option {
            enabled: !update.running
            text: i18n("List of viruses")
            detail: i18n("Updated: %1", root.moment(status.values.updated))

            QQC2.Button {
                text: update.running ? i18n("Updating…") : i18n("Update Now")
                icon.name: "view-refresh"
                onClicked: update.run(["update"])
            }
        }

        Option {
            enabled: !root.busy
            text: i18n("Update it")

            QQC2.ComboBox {
                id: daysBox
                textRole: "text"
                valueRole: "value"
                Accessible.name: i18n("Update it")
                model: [
                    { value: 1, text: i18n("Every day") },
                    { value: 2, text: i18n("Every 2 days") },
                    { value: 3, text: i18n("Every 3 days") },
                    { value: 7, text: i18n("Every week") },
                    { value: 0, text: i18n("Only when I ask") }
                ]
                onActivated: change.run(["schedule", "updates", currentValue, updateTime.time])
            }

            TimeField {
                id: updateTime
                enabled: daysBox.currentValue !== 0
                name: i18n("Update it")
                onEdited: time => change.run(["schedule", "updates", daysBox.currentValue, time])
            }
        }

        Option {
            text: i18n("All my files")
            detail: i18n("Last scan: %1", root.moment(status.values.scanned))

            QQC2.ProgressBar {
                Layout.preferredWidth: Kirigami.Units.gridUnit * 7
                visible: root.scanning
                // Before the first file, ClamAV reads the list of viruses.
                indeterminate: scan.values.progress === undefined
                from: 0
                to: 100
                value: Number(scan.values.progress ?? 0)
            }

            QQC2.Button {
                text: root.scanning ? i18n("Stop") : i18n("Scan Now")
                icon.name: root.scanning ? "process-stop" : "edit-find"
                enabled: !root.busy && !stop.running
                onClicked: {
                    stop.asked = root.scanning;
                    if (root.scanning) {
                        stop.run(["stop"]);
                    } else {
                        scan.run(["scan-home"]);
                    }
                }
            }
        }

        Option {
            enabled: !root.busy
            text: i18n("Scan them every day")

            TimeField {
                id: scanTime
                enabled: scansSwitch.checked
                name: i18n("Scan them every day")
                onEdited: time => change.run(["schedule", "scans", "on", time])
            }

            QQC2.Switch {
                id: scansSwitch
                checked: status.values.scans === "yes"
                Accessible.name: i18n("Scan them every day")
                onToggled: change.run(["schedule", "scans", checked ? "on" : "off", scanTime.time])
            }
        }
    }

    // --- What was found ---

    Kirigami.InlineMessage {
        Layout.fillWidth: true
        type: Kirigami.MessageType.Warning
        visible: root.found.some(file => file.state === "found")
        text: i18n("ClamAV thinks that these files are viruses. It can be wrong. If you do not know a file, move it to quarantine, where it cannot be opened.")
    }

    Section {
        visible: root.found.length > 0
        title: i18n("Files found")

        Repeater {
            model: root.found

            Option {
                id: file

                required property var modelData
                readonly property bool quarantined: modelData.state === "quarantined"

                text: modelData.path
                detail: quarantined ? i18n("%1, in quarantine", modelData.virus) : modelData.virus

                QQC2.Button {
                    visible: !file.quarantined
                    enabled: !root.busy
                    text: i18n("Move to Quarantine")
                    icon.name: "object-locked"
                    onClicked: change.run(["quarantine", file.modelData.id])
                }

                QQC2.Button {
                    enabled: !root.busy
                    text: file.quarantined ? i18n("Restore") : i18n("Ignore")
                    icon.name: file.quarantined ? "edit-undo" : "dialog-cancel"
                    onClicked: change.run([file.quarantined ? "restore" : "ignore", file.modelData.id])
                }

                QQC2.Button {
                    enabled: !root.busy
                    text: i18n("Delete")
                    icon.name: "edit-delete"
                    onClicked: {
                        deleteDialog.file = file.modelData;
                        deleteDialog.open();
                    }
                }
            }
        }
    }

    Kirigami.PromptDialog {
        id: deleteDialog

        property var file: ({ id: "", path: "" })

        title: i18n("Delete This File?")
        subtitle: i18n("%1\n\nIt cannot be recovered from the trash.", file.path)
        standardButtons: Kirigami.Dialog.NoButton
        customFooterActions: [
            Kirigami.Action {
                text: i18n("Delete")
                icon.name: "edit-delete"
                onTriggered: {
                    deleteDialog.close();
                    change.run(["delete", deleteDialog.file.id]);
                }
            },
            Kirigami.Action {
                text: i18n("Cancel")
                icon.name: "dialog-cancel"
                onTriggered: deleteDialog.close()
            }
        ]
    }
}
