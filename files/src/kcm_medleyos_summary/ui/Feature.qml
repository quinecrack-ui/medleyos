// SPDX-License-Identifier: Apache-2.0

// A feature of MedleyOS in the Summary page: its switch, or a button to its
// page when it needs something first.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.medleyos.settings

Kirigami.AbstractCard {
    id: feature

    required property string title
    required property string detail
    required property string iconName
    // Page of System Settings with all its options.
    required property string page
    // Command of the feature, and what turns it on and off.
    required property string program
    property list<string> onArguments
    property list<string> offArguments
    property bool asRoot: false
    // Whether it is on, from what `status --machine` prints.
    required property bool turnedOn
    // It needs something that is done in its page, so there is no switch.
    property bool needsPage: false
    // Title and text of the question before changing it. Without a title, it
    // changes at once.
    property string questionOn
    property string textOn
    property string questionOff
    property string textOff

    readonly property alias values: status.values
    readonly property bool loaded: Object.keys(status.values).length > 0
    readonly property bool busy: change.running
    readonly property string errorText: change.errorText || status.errorText

    signal changed()
    signal pageRequested()

    function refresh() {
        status.run(["status", "--machine"]);
    }

    function apply(on) {
        change.run(on ? onArguments : offArguments);
    }

    function resetSwitch() {
        control.checked = Qt.binding(() => feature.turnedOn);
    }

    Layout.fillWidth: true
    Layout.fillHeight: true

    contentItem: RowLayout {
        spacing: Kirigami.Units.largeSpacing

        Kirigami.Icon {
            implicitWidth: Kirigami.Units.iconSizes.medium
            implicitHeight: implicitWidth
            source: feature.iconName
        }

        ColumnLayout {
            Layout.fillWidth: true
            spacing: 0

            Kirigami.LinkButton {
                Layout.fillWidth: true
                horizontalAlignment: Text.AlignLeft
                color: Kirigami.Theme.textColor
                font.weight: Font.Bold
                font.underline: hover.hovered || activeFocus
                elide: Text.ElideRight
                text: feature.title
                Accessible.description: i18n("Open its page")
                onClicked: feature.pageRequested()

                HoverHandler {
                    id: hover
                }
            }

            QQC2.Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                textFormat: Text.PlainText
                opacity: 0.75
                font.pointSize: Kirigami.Theme.smallFont.pointSize
                text: change.running ? i18n("This can take a minute…") : feature.detail
            }
        }

        QQC2.Button {
            visible: feature.loaded && feature.needsPage && !feature.turnedOn
            text: i18n("Set Up…")
            Accessible.name: i18n("Set up %1", feature.title)
            onClicked: feature.pageRequested()
        }

        QQC2.Switch {
            id: control
            // No "On" or "Off" text: the color says it.
            visible: !feature.needsPage || feature.turnedOn || !feature.loaded
            checked: feature.turnedOn
            enabled: feature.loaded && !change.running && !status.running
            Accessible.name: feature.title
            onToggled: {
                if (checked ? feature.questionOn : feature.questionOff) {
                    question.turnOn = checked;
                    question.open();
                } else {
                    feature.apply(checked);
                }
            }
        }
    }

    Command {
        id: status
        program: feature.program
        Component.onCompleted: feature.refresh()
        // After a cancelled password prompt or an error, put the switch back
        // to the real state.
        onFinished: feature.resetSwitch()
    }

    Command {
        id: change
        program: feature.program
        asRoot: feature.asRoot
        onSucceeded: feature.changed()
        onFinished: feature.refresh()
    }

    Kirigami.PromptDialog {
        id: question

        property bool turnOn: true
        property bool accepted: false

        parent: feature.QQC2.Overlay.overlay
        title: turnOn ? feature.questionOn : feature.questionOff
        subtitle: turnOn ? feature.textOn : feature.textOff
        standardButtons: Kirigami.Dialog.NoButton
        customFooterActions: [
            Kirigami.Action {
                text: question.turnOn ? i18n("Turn On") : i18n("Turn Off")
                icon.name: "dialog-ok-apply"
                onTriggered: {
                    question.accepted = true;
                    question.close();
                    feature.apply(question.turnOn);
                }
            },
            Kirigami.Action {
                text: i18n("Cancel")
                icon.name: "dialog-cancel"
                onTriggered: question.close()
            }
        ]
        onOpened: accepted = false
        onClosed: {
            if (!accepted) {
                feature.resetSwitch();
            }
        }
    }
}
