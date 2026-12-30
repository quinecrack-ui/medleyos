// SPDX-License-Identifier: Apache-2.0
//
// The MedleyOS logo and the name of the app in use, for the top bar. It only
// follows Plasma's list of windows: nothing runs while it does not change.
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.plasmoid
import org.kde.taskmanager as TaskManager

PlasmoidItem {
    id: root

    property string appName: ""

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
