// SPDX-License-Identifier: Apache-2.0
//
// The rotated square of the logo, with the color of a system.
import QtQuick
import "../code/origin.js" as Origin

Item {
    id: tile

    property string origin: "linux"

    Rectangle {
        anchors.centerIn: parent
        width: Math.round(Math.min(tile.width, tile.height) * 0.7)
        height: width
        radius: width * 0.25
        rotation: 45
        antialiasing: true
        color: Origin.colors[tile.origin]
    }
}
