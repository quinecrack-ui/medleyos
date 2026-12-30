// SPDX-License-Identifier: Apache-2.0
//
// Application menu of MedleyOS. The apps, the search and the session buttons
// come from the same models as Plasma's own menus (org.kde.plasma.private.kicker,
// in plasma-workspace). They are in Menu.qml, so nothing is loaded until the
// menu is needed.
import QtQuick
import org.kde.plasma.plasmoid

PlasmoidItem {
    id: root

    Plasmoid.icon: "medleyos-logo"
    toolTipMainText: i18n("Applications")
    toolTipSubText: ""
    preferredRepresentation: compactRepresentation
    hideOnWindowDeactivate: true

    fullRepresentation: Menu {
        open: root.expanded
        applet: root
        onCloseRequested: root.expanded = false
    }
}
