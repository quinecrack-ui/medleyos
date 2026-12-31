// SPDX-License-Identifier: Apache-2.0

import QtQuick
import QtQuick.Controls as QQC2

Option {
    id: root

    property alias checked: control.checked
    // The same one in the options that exclude each other.
    property QQC2.ButtonGroup group
    signal clicked()

    interactive: true
    onActivated: {
        if (!control.checked) {
            control.checked = true;
            root.clicked();
        }
    }

    leading: QQC2.RadioButton {
        id: control
        autoExclusive: false
        QQC2.ButtonGroup.group: root.group
        Accessible.name: root.text
        Accessible.description: root.detail
        onClicked: root.clicked()
    }
}
