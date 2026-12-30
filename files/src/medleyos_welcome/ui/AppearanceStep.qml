// SPDX-License-Identifier: Apache-2.0

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.medleyos.welcome

Step {
    id: root

    readonly property string theme: status.values.theme ?? ""
    readonly property string panel: status.values.panel ?? ""
    readonly property bool mosaic: status.values.desktop === "mosaic"

    iconName: "medleyos-appearance"
    heading: i18n("Look")

    Command {
        id: status
        program: "medleyos-appearance"
        Component.onCompleted: run(["status", "--machine"])
    }

    Command {
        id: change
        program: "medleyos-appearance"
        onFinished: status.run(["status", "--machine"])
    }

    Paragraph {
        text: i18n("The change is applied at once, only for your user. There are many more options in System Settings.")
    }

    Kirigami.InlineMessage {
        Layout.fillWidth: true
        type: Kirigami.MessageType.Error
        visible: change.errorText !== ""
        text: change.errorText
    }

    Kirigami.Heading {
        level: 3
        text: i18n("Colors")
    }

    Flow {
        Layout.fillWidth: true
        spacing: Kirigami.Units.largeSpacing

        DesktopChoice {
            text: i18n("Dark")
            dark: true
            panelOnTop: root.panel === "top"
            mosaic: root.mosaic
            checked: root.theme === "dark"
            enabled: !change.running
            onClicked: change.run(["theme", "dark"])
        }

        DesktopChoice {
            text: i18n("Light")
            dark: false
            panelOnTop: root.panel === "top"
            mosaic: root.mosaic
            checked: root.theme === "light"
            enabled: !change.running
            onClicked: change.run(["theme", "light"])
        }
    }

    // Mosaic already has a bar at each edge, so there is nothing to choose.
    Kirigami.Heading {
        visible: !root.mosaic
        level: 3
        text: i18n("Panel")
    }

    Flow {
        visible: !root.mosaic
        Layout.fillWidth: true
        spacing: Kirigami.Units.largeSpacing

        DesktopChoice {
            text: i18n("Bottom")
            dark: root.theme !== "light"
            panelOnTop: false
            checked: root.panel === "bottom"
            enabled: !change.running
            onClicked: change.run(["panel", "bottom"])
        }

        DesktopChoice {
            text: i18n("Top")
            dark: root.theme !== "light"
            panelOnTop: true
            checked: root.panel === "top"
            enabled: !change.running
            onClicked: change.run(["panel", "top"])
        }
    }
}
