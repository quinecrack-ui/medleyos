// SPDX-License-Identifier: Apache-2.0

// Window of the assistant: one step at a time, with Back and Next. Any step
// can be passed without choosing anything, and closing is always possible.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.medleyos.welcome

Kirigami.AbstractApplicationWindow {
    id: root

    // A step has changed something that needs a restart.
    property bool restartNeeded: false
    property bool closeAnyway: false
    readonly property var steps: [welcome, appearance, android, windowsApps, protection, antiCheat, games, finish]
    readonly property int antiCheatIndex: 5

    title: i18n("MedleyOS Assistant")
    width: Kirigami.Units.gridUnit * 44
    height: Kirigami.Units.gridUnit * 34
    minimumWidth: Kirigami.Units.gridUnit * 26
    minimumHeight: Kirigami.Units.gridUnit * 24
    visible: true

    onClosing: close => {
        if (Assistant.busy > 0 && !root.closeAnyway) {
            close.accepted = false;
            busyDialog.open();
        }
    }

    Component { id: welcome; WelcomeStep {} }
    Component { id: appearance; AppearanceStep {} }
    Component { id: android; AndroidStep {} }
    Component { id: windowsApps; WindowsAppsStep { onRestartNeeded: root.restartNeeded = true } }
    Component { id: protection; ProtectionStep {} }
    Component { id: antiCheat; AntiCheatStep { onRestartNeeded: root.restartNeeded = true } }
    Component { id: games; GamesStep {} }
    Component { id: finish; FinishStep { restartNeeded: root.restartNeeded } }

    StackLayout {
        id: stack
        anchors.fill: parent
        currentIndex: Assistant.resumeAntiCheat ? root.antiCheatIndex : 0

        Repeater {
            model: root.steps

            // Steps are created when they are first shown and then kept, so
            // that a download goes on while the user looks at other steps.
            Loader {
                required property int index
                required property var modelData
                property bool visited: false
                readonly property bool current: stack.currentIndex === index

                onCurrentChanged: visited = visited || current
                Component.onCompleted: visited = current
                active: visited
                sourceComponent: modelData
            }
        }
    }

    footer: QQC2.ToolBar {
        position: QQC2.ToolBar.Footer

        RowLayout {
            anchors.fill: parent
            spacing: Kirigami.Units.smallSpacing

            QQC2.Button {
                text: stack.currentIndex === 0 ? i18n("Skip Everything") : i18n("Back")
                icon.name: stack.currentIndex === 0 ? "" : "go-previous"
                onClicked: stack.currentIndex === 0 ? root.close() : stack.currentIndex--
            }

            Item { Layout.fillWidth: true }

            QQC2.PageIndicator {
                count: stack.count
                currentIndex: stack.currentIndex
                interactive: false
            }

            Item { Layout.fillWidth: true }

            QQC2.Button {
                readonly property bool last: stack.currentIndex === stack.count - 1

                text: last ? i18n("Close") : stack.currentIndex === 0 ? i18n("Start") : i18n("Next")
                icon.name: last ? "dialog-ok" : "go-next"
                highlighted: true
                onClicked: last ? root.close() : stack.currentIndex++
            }
        }
    }

    Kirigami.PromptDialog {
        id: busyDialog
        title: i18n("Still Working")
        subtitle: i18n("Something is still being downloaded or configured. If you close the assistant now it may stop halfway, and you would have to start it again.")
        standardButtons: Kirigami.Dialog.NoButton
        customFooterActions: [
            Kirigami.Action {
                text: i18n("Keep Open")
                icon.name: "dialog-ok"
                onTriggered: busyDialog.close()
            },
            Kirigami.Action {
                text: i18n("Close Anyway")
                icon.name: "window-close"
                onTriggered: {
                    root.closeAnyway = true;
                    root.close();
                }
            }
        ]
    }

    Connections {
        target: Assistant

        function onRestartFailed() {
            root.showPassiveNotification(i18n("Could not restart the computer. Restart it from the application menu."), "long");
        }
    }
}
