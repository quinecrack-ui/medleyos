// SPDX-License-Identifier: Apache-2.0
//
// All the Windows programs, with a switch to isolate each one.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

Kirigami.Dialog {
    id: dialog

    // {id, isolated, bottle, name}. bottle: only if the user made it in Bottles.
    // Programs installed together have the same id, and
    // change at the same time.
    property list<var> programs: []
    property bool busy: false
    property bool working: false
    property string errorText: ""

    signal isolateProgram(string id, bool isolated)

    function together(program) {
        return programs.filter(other => other.id === program.id && other.name !== program.name).map(other => other.name);
    }

    title: i18n("Windows Programs")
    preferredWidth: Kirigami.Units.gridUnit * 28
    padding: Kirigami.Units.largeSpacing
    standardButtons: Kirigami.Dialog.Close

    ColumnLayout {
        spacing: Kirigami.Units.largeSpacing

        QQC2.Label {
            Layout.fillWidth: true
            textFormat: Text.PlainText
            wrapMode: Text.WordWrap
            text: i18n("With the switch on, the program is isolated. Turn it off only for programs that you trust and that need your documents. They find your personal folders in drive H:.")
        }

        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            visible: dialog.errorText !== ""
            text: dialog.errorText
        }

        Repeater {
            model: dialog.programs

            RowLayout {
                id: row

                required property var modelData
                readonly property list<string> others: dialog.together(modelData)

                spacing: Kirigami.Units.largeSpacing

                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 0

                    QQC2.Label {
                        id: nameLabel
                        Layout.fillWidth: true
                        textFormat: Text.PlainText
                        wrapMode: Text.WordWrap
                        text: row.modelData.name
                    }

                    QQC2.Label {
                        Layout.fillWidth: true
                        opacity: 0.75
                        font: Kirigami.Theme.smallFont
                        textFormat: Text.PlainText
                        wrapMode: Text.WordWrap
                        text: {
                            const state = row.modelData.isolated ? i18n("Isolated") : i18n("Works normally");
                            const place = row.modelData.bottle ? i18n("%1, in the bottle \"%2\"", state, row.modelData.bottle) : state;
                            return row.others.length === 0 ? place : i18n("%1. Changes together with %2", place, row.others.join(", "));
                        }
                    }
                }

                QQC2.Switch {
                    checked: row.modelData.isolated
                    enabled: !dialog.busy
                    Accessible.name: nameLabel.text
                    onToggled: dialog.isolateProgram(row.modelData.id, checked)
                }
            }
        }

        QQC2.Label {
            visible: dialog.working
            text: i18n("This can take a minute…")
        }

        QQC2.Label {
            Layout.fillWidth: true
            visible: dialog.programs.some(program => program.bottle)
            opacity: 0.75
            textFormat: Text.PlainText
            wrapMode: Text.WordWrap
            text: i18n("The programs of a bottle that you made in Bottles work normally if you open them from the application menu. From the window of Bottles, they are always isolated.")
        }

        QQC2.Label {
            Layout.fillWidth: true
            opacity: 0.75
            textFormat: Text.PlainText
            wrapMode: Text.WordWrap
            text: i18n("The first time that you turn one off, MedleyOS makes a copy of the Windows folders for it, so that the isolated programs cannot change it. It protects it from that moment: if there was a virus already, it is copied too. Programs that you open without installing them are always isolated.")
        }
    }
}
