// SPDX-License-Identifier: Apache-2.0
//
// The apps of one system.
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents
import "../code/origin.js" as Origin

Rectangle {
    id: zone

    required property string origin
    required property string title
    // What it says when there are no apps.
    property string emptyText: ""
    // [{ row, name, icon, favoriteId }], already in order.
    property var apps: []
    property alias grid: grid
    readonly property int columns: Math.max(1, Math.floor(grid.width / (Kirigami.Units.gridUnit * 5.6)))

    signal launched(var app)
    signal menuRequested(var item, var app)
    signal leave(int direction)

    function reset() {
        grid.currentIndex = 0;
        grid.positionViewAtBeginning();
    }

    radius: Kirigami.Units.cornerRadius * 2
    color: Qt.alpha(Origin.colors[origin], 0.22)

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: Kirigami.Units.largeSpacing
        spacing: Kirigami.Units.smallSpacing

        RowLayout {
            Layout.leftMargin: Kirigami.Units.smallSpacing
            spacing: Kirigami.Units.smallSpacing

            Tile {
                Layout.preferredWidth: Kirigami.Units.iconSizes.small
                Layout.preferredHeight: Layout.preferredWidth
                origin: zone.origin
            }
            Kirigami.Heading {
                Layout.fillWidth: true
                level: 4
                font.weight: Font.Bold
                elide: Text.ElideRight
                text: zone.title
            }
        }

        PlasmaComponents.ScrollView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            PlasmaComponents.ScrollBar.horizontal.policy: PlasmaComponents.ScrollBar.AlwaysOff

            GridView {
                id: grid

                clip: true
                boundsBehavior: Flickable.StopAtBounds
                keyNavigationEnabled: true
                cellWidth: Math.floor(width / zone.columns)
                cellHeight: Kirigami.Units.iconSizes.large + Kirigami.Units.gridUnit * 2.6
                model: zone.apps
                currentIndex: 0

                delegate: AppDelegate {
                    onLaunched: zone.launched(modelData)
                    onMenuRequested: zone.menuRequested(this, modelData)
                }

                Keys.onPressed: event => {
                    const left = event.key === Qt.Key_Left;
                    if ((left && currentIndex % zone.columns === 0)
                            || (event.key === Qt.Key_Right
                                && (currentIndex % zone.columns === zone.columns - 1 || currentIndex === count - 1))) {
                        zone.leave(left ? -1 : 1);
                        event.accepted = true;
                    } else if ([Qt.Key_Return, Qt.Key_Enter].includes(event.key) && currentIndex >= 0) {
                        zone.launched(zone.apps[currentIndex]);
                        event.accepted = true;
                    } else if (event.key === Qt.Key_Menu && currentItem) {
                        currentItem.menuRequested();
                        event.accepted = true;
                    }
                }

                PlasmaComponents.Label {
                    anchors.centerIn: parent
                    width: parent.width - Kirigami.Units.gridUnit
                    visible: grid.count === 0
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.Wrap
                    opacity: 0.8
                    text: zone.emptyText
                }
            }
        }
    }
}
