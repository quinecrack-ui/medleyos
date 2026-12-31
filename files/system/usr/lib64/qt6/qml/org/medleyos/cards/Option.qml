// SPDX-License-Identifier: Apache-2.0
//
// A row of a section: icon, text and detail at the left, and what is written
// inside it (buttons, a list…) at the right.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

Item {
    id: root

    property string text
    property string detail
    property bool bold: false
    property int elide: Text.ElideNone
    property string iconName
    property int iconSize: Kirigami.Units.iconSizes.medium
    // "ok", "warning" or "error": the icon of a check.
    property string level
    // Pressing the row does something: activated().
    property bool interactive: false
    property alias leading: before.data
    default property alias controls: after.data

    // There is a line between two rows, and not above the first one.
    readonly property bool first: {
        for (const item of parent?.children ?? []) {
            if (item === root) {
                break;
            }
            if (item.visible && item.implicitHeight > 0) {
                return false;
            }
        }
        return true;
    }

    signal activated()

    Layout.fillWidth: true
    implicitWidth: row.implicitWidth + Kirigami.Units.gridUnit * 2
    implicitHeight: Math.max(row.implicitHeight + Kirigami.Units.largeSpacing * 3, Kirigami.Units.gridUnit * 3)

    Rectangle {
        anchors.fill: parent
        anchors.margins: 1
        radius: Kirigami.Units.cornerRadius * 2
        visible: root.interactive && root.enabled && (hover.hovered || root.activeFocus)
        color: Kirigami.Theme.hoverColor
        opacity: 0.15
    }

    Kirigami.Separator {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.leftMargin: Kirigami.Units.gridUnit
        anchors.rightMargin: Kirigami.Units.gridUnit
        visible: !root.first
    }

    HoverHandler {
        id: hover
        enabled: root.interactive
    }

    TapHandler {
        enabled: root.interactive
        onTapped: root.activated()
    }

    RowLayout {
        id: row
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.leftMargin: Kirigami.Units.gridUnit
        anchors.rightMargin: Kirigami.Units.gridUnit
        anchors.verticalCenter: parent.verticalCenter
        spacing: Kirigami.Units.gridUnit

        RowLayout {
            id: before
            visible: children.length > 0
        }

        Kirigami.Icon {
            visible: source !== ""
            implicitWidth: root.level ? Kirigami.Units.iconSizes.smallMedium : root.iconSize
            implicitHeight: implicitWidth
            source: {
                switch (root.level) {
                case "ok":
                    return "emblem-success";
                case "warning":
                    return "emblem-warning";
                case "error":
                    return "emblem-error";
                default:
                    return root.iconName;
                }
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            // So that the controls keep their size and the text wraps.
            Layout.preferredWidth: 1
            Layout.minimumWidth: Kirigami.Units.gridUnit * 6
            spacing: Kirigami.Units.smallSpacing / 2

            QQC2.Label {
                Layout.fillWidth: true
                visible: text !== ""
                font.weight: root.bold ? Font.Bold : Font.Normal
                textFormat: Text.PlainText
                wrapMode: root.elide === Text.ElideNone ? Text.Wrap : Text.NoWrap
                elide: root.elide
                text: root.text
            }

            QQC2.Label {
                Layout.fillWidth: true
                visible: text !== ""
                opacity: 0.75
                font: Kirigami.Theme.smallFont
                textFormat: Text.PlainText
                wrapMode: Text.Wrap
                text: root.detail
            }
        }

        RowLayout {
            id: after
            visible: children.length > 0
            spacing: Kirigami.Units.largeSpacing
        }
    }
}
