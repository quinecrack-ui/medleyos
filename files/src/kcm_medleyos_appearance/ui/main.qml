// SPDX-License-Identifier: Apache-2.0
//
// Look and Bars page in System Settings > MedleyOS: dark or light colors, the
// Mosaic desktop for those who had MedleyOS before it, its top bar, its dock and
// its application menu. It only runs medleyos-appearance and, for the buttons of the
// apps that draw their own, medleyos-window-buttons.

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM
import org.medleyos.cards
import org.medleyos.settings

KCM.SimpleKCM {
    id: root

    readonly property string theme: status.values.theme ?? ""
    readonly property string desktop: status.values.desktop ?? ""
    readonly property string menu: status.values.menu ?? ""
    readonly property string bar: status.values.bar ?? "none"
    readonly property bool busy: change.running || status.running || buttons.running

    Command {
        id: status
        program: "medleyos-appearance"
        Component.onCompleted: run(["status", "--machine"])
        // Also after an error, put the buttons back to the real state.
        onFinished: {
            darkButton.checked = Qt.binding(() => root.theme === "dark");
            lightButton.checked = Qt.binding(() => root.theme === "light");
            [barBox, barHidingBox, dockBox, dockHidingBox, dockSizeBox].forEach(box => box.reset());
            floatingSwitch.checked = Qt.binding(() => status.values.dockfloating === "on");
            menuSwitch.checked = Qt.binding(() => root.menu === "medleyos");
        }
    }

    Command {
        id: change
        program: "medleyos-appearance"
        onFinished: status.run(["status", "--machine"])
    }

    Command {
        id: buttonsStatus
        program: "medleyos-window-buttons"
        Component.onCompleted: run(["status", "--machine"])
        onFinished: buttonsSwitch.checked = Qt.binding(() => buttonsStatus.values.buttons === "on")
    }

    Command {
        id: buttons
        program: "medleyos-window-buttons"
        onFinished: buttonsStatus.run(["status", "--machine"])
    }

    // A list with the value that the command says. "option" is what goes before it.
    component Choice: QQC2.ComboBox {
        property string value
        property var option: []

        function reset() {
            currentIndex = indexOfValue(value);
        }

        textRole: "text"
        valueRole: "value"
        enabled: !root.busy
        onValueChanged: reset()
        Component.onCompleted: reset()
        onActivated: change.run([...option, currentValue])
    }

    component HidingChoice: Choice {
        model: [
            { value: "always", text: i18n("Always visible") },
            { value: "auto", text: i18n("Hide automatically") },
            { value: "dodge", text: i18n("Dodge windows") }
        ]
    }

    QQC2.ButtonGroup {
        id: themes
    }

    SettingsColumn {
        Kirigami.InlineMessage {
            Layout.fillWidth: true
            type: Kirigami.MessageType.Error
            visible: text !== ""
            text: change.errorText || buttons.errorText || status.errorText
        }

        Section {
            title: i18n("Colors")

            RadioOption {
                id: darkButton
                text: i18n("Dark")
                group: themes
                checked: root.theme === "dark"
                enabled: !root.busy
                onClicked: change.run(["theme", "dark"])
            }

            RadioOption {
                id: lightButton
                text: i18n("Light")
                group: themes
                checked: root.theme === "light"
                enabled: !root.busy
                onClicked: change.run(["theme", "light"])
            }
        }

        Section {
            title: i18n("Mosaic desktop")
            text: i18n("A bar at the top with the app in use, the system icons and the clock, and a dock at the bottom.")

            Option {
                visible: root.desktop !== "mosaic"
                text: i18n("You are using another desktop")
                detail: i18n("Mosaic replaces the panels, the icons and the window buttons. A wallpaper that you chose does not change. The panels that you have now are saved, and you can go back to them from here. If you had Mosaic before, its bar and its dock come back as you left them.")

                QQC2.Button {
                    visible: !change.running
                    enabled: !root.busy && root.desktop === "other"
                    icon.name: "medleyos-appearance"
                    text: i18n("Use Mosaic")
                    onClicked: change.run(["desktop", "mosaic"])
                }

                QQC2.BusyIndicator {
                    visible: change.running
                    running: visible
                }
            }

            Option {
                visible: root.desktop === "mosaic"
                text: i18n("You are using Mosaic")
                detail: status.values.previous === "yes" ? i18n("The desktop that you had before is saved.") : ""

                QQC2.Button {
                    visible: status.values.previous === "yes" && !change.running
                    enabled: !root.busy
                    icon.name: "edit-undo"
                    text: i18n("Go Back to the Previous Desktop")
                    onClicked: change.run(["desktop", "previous"])
                }

                QQC2.BusyIndicator {
                    visible: change.running
                    running: visible
                }
            }

            SwitchOption {
                id: buttonsSwitch
                visible: root.desktop === "mosaic"
                text: i18n("Window buttons of Mosaic in all apps")
                detail: i18n("Also in Firefox, in the browsers made from it and in the apps of GNOME, which draw their own. Close and open an app to see the change. Some apps, such as Steam, do not allow it.")
                checked: buttonsStatus.values.buttons === "on"
                enabled: !root.busy && buttonsStatus.values.buttons !== undefined
                onToggled: buttons.run([checked ? "on" : "off"])
            }
        }

        Section {
            title: i18n("Top bar")
            visible: root.desktop === "mosaic" && root.bar !== "none"

            Option {
                text: i18n("Background")
                detail: i18n("The wallpaper is seen through it without blur, which would use the graphics card all the time. With Transparent, the text can be hard to read on some wallpapers.")

                Choice {
                    id: barBox
                    value: root.bar
                    option: ["bar"]
                    Accessible.name: i18n("Background")
                    model: [
                        { value: "opaque", text: i18n("Opaque") },
                        { value: "translucent", text: i18n("Translucent") },
                        { value: "transparent", text: i18n("Transparent") }
                    ]
                }
            }

            Option {
                text: i18n("Visibility")
                detail: i18n("When it is hidden, it shows with the pointer at the edge of the screen.")

                HidingChoice {
                    id: barHidingBox
                    value: status.values.barhiding ?? ""
                    option: ["bar", "hiding"]
                    Accessible.name: i18n("Visibility")
                }
            }
        }

        Section {
            title: i18n("Dock")
            note: i18n("To move the dock or change its apps, right-click it.")
            visible: root.desktop === "mosaic" && status.values.dock === "yes"

            Option {
                text: i18n("Background")
                detail: i18n("Plasma blurs what is behind a translucent dock, which uses the graphics card a little with a wallpaper that moves. Adaptive is translucent until a window touches the dock.")

                Choice {
                    id: dockBox
                    value: status.values.dockbackground ?? ""
                    option: ["dock", "background"]
                    Accessible.name: i18n("Background")
                    model: [
                        { value: "opaque", text: i18n("Opaque") },
                        { value: "adaptive", text: i18n("Adaptive") },
                        { value: "translucent", text: i18n("Translucent") }
                    ]
                }
            }

            Option {
                text: i18n("Visibility")
                detail: i18n("When it is hidden, it shows with the pointer at the edge of the screen.")

                HidingChoice {
                    id: dockHidingBox
                    value: status.values.dockhiding ?? ""
                    option: ["dock", "hiding"]
                    Accessible.name: i18n("Visibility")
                }
            }

            Option {
                text: i18n("Size")

                Choice {
                    id: dockSizeBox
                    value: status.values.docksize ?? ""
                    option: ["dock", "size"]
                    // Another size, chosen in Plasma's own editor.
                    displayText: value === "other" && currentIndex < 0 ? i18n("Custom") : currentText
                    Accessible.name: i18n("Size")
                    model: [
                        { value: "small", text: i18n("Small") },
                        { value: "medium", text: i18n("Medium") },
                        { value: "large", text: i18n("Large") }
                    ]
                }
            }

            SwitchOption {
                id: floatingSwitch
                text: i18n("Leave a gap between the dock and the edge")
                checked: status.values.dockfloating === "on"
                enabled: !root.busy
                onToggled: change.run(["dock", "floating", checked ? "on" : "off"])
            }
        }

        Section {
            title: i18n("Application menu")

            SwitchOption {
                id: menuSwitch
                text: i18n("Menu with an area for Linux, Windows and Android")
                detail: root.menu === "other"
                    ? i18n("No bar has an application menu that can be changed here.")
                    : i18n("Turned off, the menu is the one of Plasma. The bars close for a moment when you change it.")
                checked: root.menu === "medleyos"
                enabled: !root.busy && root.menu !== "" && root.menu !== "other"
                onToggled: change.run(["menu", checked ? "medleyos" : "plasma"])
            }
        }
    }
}
