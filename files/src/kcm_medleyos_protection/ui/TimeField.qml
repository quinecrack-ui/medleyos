// SPDX-License-Identifier: Apache-2.0

// An hour and a minute. edited() comes a moment after the last change.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami

RowLayout {
    id: root

    // "HH:MM"
    property string time: "00:00"
    property string name
    signal edited(string time)

    function pad(number) {
        return String(number).padStart(2, "0");
    }

    onTimeChanged: {
        const parts = time.split(":");
        hour.value = Number(parts[0]);
        minute.value = Number(parts[1]);
    }

    spacing: Kirigami.Units.smallSpacing

    QQC2.SpinBox {
        id: hour
        to: 23
        wrap: true
        editable: true
        textFromValue: value => root.pad(value)
        Accessible.name: i18n("%1: hour", root.name)
        onValueModified: delay.restart()
    }

    QQC2.Label {
        text: ":"
    }

    QQC2.SpinBox {
        id: minute
        to: 59
        stepSize: 5
        wrap: true
        editable: true
        textFromValue: value => root.pad(value)
        Accessible.name: i18n("%1: minute", root.name)
        onValueModified: delay.restart()
    }

    Timer {
        id: delay
        interval: 800
        onTriggered: root.edited(root.pad(hour.value) + ":" + root.pad(minute.value))
    }
}
