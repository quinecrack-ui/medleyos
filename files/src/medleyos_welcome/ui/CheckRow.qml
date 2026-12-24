// SPDX-License-Identifier: Apache-2.0

// A requirement or a result: icon, name and, below, what to do about it.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

RowLayout {
    id: root

    // "ok", "warning" or "error"
    property string level: "ok"
    property string text
    property string detail

    Layout.fillWidth: true
    spacing: Kirigami.Units.largeSpacing

    Kirigami.Icon {
        Layout.alignment: Qt.AlignTop
        implicitWidth: Kirigami.Units.iconSizes.smallMedium
        implicitHeight: implicitWidth
        source: root.level === "ok" ? "emblem-success" : root.level === "warning" ? "emblem-warning" : "emblem-error"
    }

    ColumnLayout {
        Layout.fillWidth: true
        spacing: 0

        Paragraph {
            text: root.text
        }

        Paragraph {
            visible: root.detail !== ""
            text: root.detail
            opacity: 0.75
        }
    }
}
