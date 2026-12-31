// SPDX-License-Identifier: Apache-2.0
//
// The content of a MedleyOS page in System Settings: sections, one below
// another, in a column that does not reach the edges of the window. These
// files are only the look of the pages; docs/decisions.md explains them.

import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

Item {
    id: root

    default property alias content: column.data
    readonly property real margin: Kirigami.Units.gridUnit

    implicitWidth: Kirigami.Units.gridUnit * 28
    implicitHeight: column.implicitHeight + margin * 2

    ColumnLayout {
        id: column
        y: root.margin
        anchors.horizontalCenter: parent.horizontalCenter
        width: Math.min(root.width - root.margin * 2, Kirigami.Units.gridUnit * 38)
        spacing: Math.round(Kirigami.Units.gridUnit * 1.5)
    }
}
