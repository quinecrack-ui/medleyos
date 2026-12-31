// SPDX-License-Identifier: Apache-2.0
//
// A title, an explanation, a card with the options, and a note below it. All
// are optional.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

ColumnLayout {
    id: root

    property string title
    property string text
    property string note
    default property alias options: rows.data

    component Paragraph: QQC2.Label {
        Layout.fillWidth: true
        Layout.leftMargin: Kirigami.Units.largeSpacing
        Layout.rightMargin: Kirigami.Units.largeSpacing
        visible: text !== ""
        opacity: 0.75
        textFormat: Text.PlainText
        wrapMode: Text.WordWrap
    }

    Layout.fillWidth: true
    spacing: Kirigami.Units.largeSpacing

    Kirigami.Heading {
        Layout.fillWidth: true
        Layout.leftMargin: Kirigami.Units.largeSpacing
        visible: text !== ""
        level: 3
        font.weight: Font.Bold
        wrapMode: Text.WordWrap
        text: root.title
    }

    Paragraph {
        text: root.text
    }

    Rectangle {
        Layout.fillWidth: true
        visible: rows.children.length > 0
        opacity: rows.implicitHeight > 0 ? 1 : 0
        implicitHeight: rows.implicitHeight
        radius: Kirigami.Units.cornerRadius * 2
        color: Kirigami.Theme.backgroundColor
        border.width: 1
        border.color: Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.15)
        Kirigami.Theme.colorSet: Kirigami.Theme.View
        Kirigami.Theme.inherit: false

        ColumnLayout {
            id: rows
            anchors.left: parent.left
            anchors.right: parent.right
            spacing: 0
        }
    }

    Paragraph {
        font: Kirigami.Theme.smallFont
        text: root.note
    }
}
