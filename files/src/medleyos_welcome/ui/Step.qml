// SPDX-License-Identifier: Apache-2.0

// Common layout of the steps: icon, title and a scrolling column.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

QQC2.ScrollView {
    id: root

    property string iconName
    property string heading
    default property alias content: column.data

    // The window decides the size; the content adapts to it.
    implicitWidth: Kirigami.Units.gridUnit * 30
    contentWidth: availableWidth
    contentHeight: column.implicitHeight + Kirigami.Units.gridUnit * 3

    Item {
        width: root.availableWidth
        implicitHeight: column.implicitHeight + Kirigami.Units.gridUnit * 3

        ColumnLayout {
            id: column

            anchors.top: parent.top
            anchors.topMargin: Kirigami.Units.gridUnit * 1.5
            anchors.horizontalCenter: parent.horizontalCenter
            width: Math.min(parent.width - Kirigami.Units.gridUnit * 3, Kirigami.Units.gridUnit * 34)
            spacing: Kirigami.Units.largeSpacing

            RowLayout {
                Layout.fillWidth: true
                Layout.bottomMargin: Kirigami.Units.smallSpacing
                spacing: Kirigami.Units.largeSpacing

                Kirigami.Icon {
                    implicitWidth: Kirigami.Units.iconSizes.large
                    implicitHeight: implicitWidth
                    source: root.iconName
                    fallback: "preferences-system"
                }

                Kirigami.Heading {
                    Layout.fillWidth: true
                    level: 1
                    text: root.heading
                    wrapMode: Text.WordWrap
                }
            }
        }
    }
}
