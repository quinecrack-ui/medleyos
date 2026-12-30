// SPDX-License-Identifier: Apache-2.0
//
// A result of the search. Apps of Windows and Android have the tile of their
// system.
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents
import "../code/origin.js" as Origin

Item {
    id: delegate

    required property int index
    required property var model
    readonly property string favoriteId: model.favoriteId ?? ""
    readonly property var actionList: model.hasActionList ? model.actionList : []
    readonly property string origin: Origin.of(favoriteId)

    signal launched()
    signal menuRequested()

    width: ListView.view.width
    height: Kirigami.Units.gridUnit * 2.4

    Accessible.role: Accessible.Button
    Accessible.name: model.display ?? ""
    Accessible.onPressAction: launched()

    Rectangle {
        anchors.fill: parent
        anchors.margins: 1
        radius: Kirigami.Units.cornerRadius
        color: Kirigami.Theme.highlightColor
        opacity: delegate.ListView.isCurrentItem ? 0.35 : 0.15
        visible: delegate.ListView.isCurrentItem || mouse.containsMouse
    }

    RowLayout {
        anchors.fill: parent
        anchors.leftMargin: Kirigami.Units.largeSpacing
        anchors.rightMargin: Kirigami.Units.largeSpacing
        spacing: Kirigami.Units.largeSpacing

        Kirigami.Icon {
            Layout.preferredWidth: Kirigami.Units.iconSizes.medium
            Layout.preferredHeight: Layout.preferredWidth
            source: delegate.model.decoration
        }
        PlasmaComponents.Label {
            Layout.maximumWidth: delegate.width * 0.6
            elide: Text.ElideRight
            textFormat: Text.PlainText
            text: delegate.model.display ?? ""
        }
        Tile {
            Layout.preferredWidth: Kirigami.Units.iconSizes.small
            Layout.preferredHeight: Layout.preferredWidth
            visible: delegate.origin !== "linux"
            origin: delegate.origin
        }
        PlasmaComponents.Label {
            Layout.fillWidth: true
            horizontalAlignment: Text.AlignRight
            elide: Text.ElideRight
            opacity: 0.7
            textFormat: Text.PlainText
            text: delegate.model.group ?? ""
        }
    }

    MouseArea {
        id: mouse
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.RightButton
        onClicked: event => event.button === Qt.RightButton ? delegate.menuRequested() : delegate.launched()
    }
}
