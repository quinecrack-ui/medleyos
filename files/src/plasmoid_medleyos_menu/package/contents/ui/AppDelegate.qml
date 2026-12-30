// SPDX-License-Identifier: Apache-2.0
//
// An app of an area: icon and name.
import QtQuick
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents

Item {
    id: delegate

    required property int index
    required property var modelData

    signal launched()
    signal menuRequested()

    width: GridView.view.cellWidth
    height: GridView.view.cellHeight

    Accessible.role: Accessible.Button
    Accessible.name: modelData.name
    Accessible.onPressAction: launched()

    Rectangle {
        anchors.fill: parent
        anchors.margins: 2
        radius: Kirigami.Units.cornerRadius
        color: Kirigami.Theme.textColor
        opacity: mouse.pressed ? 0.2 : 0.12
        visible: mouse.containsMouse || (delegate.GridView.isCurrentItem && delegate.GridView.view.activeFocus)
    }

    Kirigami.Icon {
        id: icon
        anchors {
            top: parent.top
            topMargin: Kirigami.Units.smallSpacing * 2
            horizontalCenter: parent.horizontalCenter
        }
        width: Kirigami.Units.iconSizes.large
        height: width
        source: delegate.modelData.icon
    }

    PlasmaComponents.Label {
        id: label
        anchors {
            top: icon.bottom
            topMargin: Kirigami.Units.smallSpacing
            left: parent.left
            right: parent.right
            leftMargin: Kirigami.Units.smallSpacing
            rightMargin: Kirigami.Units.smallSpacing
        }
        horizontalAlignment: Text.AlignHCenter
        maximumLineCount: 2
        wrapMode: Text.Wrap
        elide: Text.ElideRight
        textFormat: Text.PlainText
        font.pointSize: Kirigami.Theme.smallFont.pointSize
        text: delegate.modelData.name
    }

    PlasmaComponents.ToolTip.text: label.text
    PlasmaComponents.ToolTip.visible: label.truncated && mouse.containsMouse
    PlasmaComponents.ToolTip.delay: Kirigami.Units.toolTipDelay

    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        onClicked: event => {
            delegate.GridView.view.currentIndex = delegate.index;
            if (event.button === Qt.RightButton) {
                delegate.menuRequested();
            } else {
                delegate.launched();
            }
        }
    }
}
