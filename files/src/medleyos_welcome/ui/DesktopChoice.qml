// SPDX-License-Identifier: Apache-2.0

// A choice of look, with a small drawing of the desktop.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

QQC2.AbstractButton {
    id: root

    property bool dark: true
    property bool panelOnTop: false
    // The Mosaic desktop: a thin bar at the top and a dock.
    property bool mosaic: false

    checkable: false
    Accessible.role: Accessible.RadioButton
    Accessible.checked: checked
    Accessible.name: text
    padding: Kirigami.Units.smallSpacing

    // Keyboard: Tab reaches it and Space chooses it.
    focusPolicy: Qt.StrongFocus

    background: Rectangle {
        color: "transparent"
        radius: Kirigami.Units.cornerRadius
        border.width: root.checked || root.visualFocus ? 2 : 1
        border.color: root.checked || root.visualFocus || root.hovered ? Kirigami.Theme.highlightColor
                                                                        : Kirigami.ColorUtils.linearInterpolation(Kirigami.Theme.backgroundColor, Kirigami.Theme.textColor, 0.25)
    }

    contentItem: ColumnLayout {
        spacing: Kirigami.Units.smallSpacing

        // The colors are those of MedleyOSDark and MedleyOSLight.
        Rectangle {
            implicitWidth: Kirigami.Units.gridUnit * 11
            implicitHeight: Kirigami.Units.gridUnit * 6.2
            Layout.fillWidth: true
            radius: Kirigami.Units.cornerRadius
            color: "#23404a"

            Rectangle {
                x: parent.width * 0.2
                y: parent.height * 0.24
                width: parent.width * 0.6
                height: parent.height * 0.5
                radius: 3
                color: root.dark ? "#1c2128" : "#eef1f3"

                Rectangle {
                    width: parent.width
                    height: parent.height * 0.18
                    radius: 3
                    color: root.dark ? "#1a1e24" : "#e2e6ea"
                }

                Rectangle {
                    x: parent.width * 0.08
                    y: parent.height * 0.36
                    width: parent.width * 0.5
                    height: 3
                    color: root.dark ? "#e6e8eb" : "#1c2128"
                }

                Rectangle {
                    x: parent.width * 0.08
                    y: parent.height * 0.62
                    width: parent.width * 0.26
                    height: parent.height * 0.2
                    radius: 2
                    color: root.dark ? "#1fa89a" : "#14857a"
                }
            }

            Rectangle {
                visible: root.mosaic
                width: parent.width
                height: parent.height * 0.08
                color: root.dark ? "#1c2128" : "#eef1f3"
            }

            Rectangle {
                visible: root.mosaic
                x: parent.width * 0.31
                y: parent.height * 0.83
                width: parent.width * 0.38
                height: parent.height * 0.12
                radius: 3
                color: root.dark ? "#1c2128" : "#eef1f3"
            }

            Rectangle {
                visible: !root.mosaic
                x: parent.width * 0.04
                y: root.panelOnTop ? parent.height * 0.05 : parent.height * 0.83
                width: parent.width * 0.92
                height: parent.height * 0.12
                radius: 3
                color: root.dark ? "#1c2128" : "#eef1f3"
            }
        }

        RowLayout {
            Layout.alignment: Qt.AlignHCenter

            Kirigami.Icon {
                visible: root.checked
                implicitWidth: Kirigami.Units.iconSizes.small
                implicitHeight: implicitWidth
                source: "checkmark"
            }

            QQC2.Label {
                text: root.text
            }
        }
    }
}
