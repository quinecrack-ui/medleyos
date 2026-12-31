// SPDX-License-Identifier: Apache-2.0
//
// Work in progress. Without a known progress, the bar only moves.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

Option {
    id: root

    property real value: 0
    property bool indeterminate: true

    QQC2.ProgressBar {
        Layout.preferredWidth: Kirigami.Units.gridUnit * 10
        from: 0
        to: 100
        indeterminate: root.indeterminate
        value: root.value
        Accessible.name: root.text
    }
}
