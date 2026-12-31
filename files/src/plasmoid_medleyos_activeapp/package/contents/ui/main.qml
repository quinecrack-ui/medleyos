// SPDX-License-Identifier: Apache-2.0
//
// The MedleyOS logo and the name of the app in use, for the top bar. It only
// follows Plasma's list of windows: nothing runs while it does not change.
//
// It also draws the background of the bar when it is not opaque. Plasma's own
// translucent panels blur what is behind them, all the time if the wallpaper
// moves. Without a background of its own, Plasma does not blur the panel.
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.core as PlasmaCore
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.plasmoid
import org.kde.taskmanager as TaskManager

PlasmoidItem {
    id: root

    property string appName: ""
    readonly property bool inPanel: Plasmoid.formFactor === PlasmaCore.Types.Horizontal || Plasmoid.formFactor === PlasmaCore.Types.Vertical
    readonly property string background: inPanel ? Plasmoid.configuration.background : "opaque"

    preferredRepresentation: fullRepresentation

    function update() {
        const task = tasks.activeTask;
        appName = task.valid ? (tasks.data(task, TaskManager.AbstractTasksModel.AppName) ?? "") : "";
    }

    TaskManager.TasksModel {
        id: tasks
        groupMode: TaskManager.TasksModel.GroupDisabled
        onActiveTaskChanged: root.update()
        onDataChanged: root.update()
        Component.onCompleted: root.update()
    }

    Binding {
        target: Plasmoid.containment
        property: "backgroundHints"
        value: PlasmaCore.Types.NoBackground
        when: root.background === "translucent" || root.background === "transparent"
    }

    Rectangle {
        parent: root.Window.window?.contentItem ?? root
        anchors.fill: parent
        z: -1
        visible: root.background === "translucent"
        color: Qt.alpha(Kirigami.Theme.backgroundColor, 0.6)
    }

    fullRepresentation: RowLayout {
        spacing: Kirigami.Units.largeSpacing
        Layout.minimumWidth: implicitWidth
        Layout.maximumWidth: implicitWidth

        Kirigami.Icon {
            Layout.leftMargin: Kirigami.Units.largeSpacing
            Layout.preferredWidth: Math.min(root.height - 4, Kirigami.Units.iconSizes.smallMedium)
            Layout.preferredHeight: Layout.preferredWidth
            source: "medleyos-logo"
        }

        PlasmaComponents.Label {
            // A name longer than this is cut, so that the bar has room.
            Layout.maximumWidth: Kirigami.Units.gridUnit * 20
            elide: Text.ElideRight
            font.weight: Font.Bold
            textFormat: Text.PlainText
            text: root.appName !== "" ? root.appName : i18n("Desktop")
        }
    }
}
