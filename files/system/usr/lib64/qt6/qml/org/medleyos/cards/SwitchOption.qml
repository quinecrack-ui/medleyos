// SPDX-License-Identifier: Apache-2.0

import QtQuick
import QtQuick.Controls as QQC2

Option {
    id: root

    // toggled() is only sent when the user changes it. Pages set "checked" again
    // to the real state when their command ends.
    property alias checked: control.checked
    signal toggled()

    interactive: true
    onActivated: {
        control.checked = !control.checked;
        root.toggled();
    }

    QQC2.Switch {
        id: control
        // No "On" or "Off" text: the color says it.
        Accessible.name: root.text
        Accessible.description: root.detail
        onToggled: root.toggled()
    }
}
