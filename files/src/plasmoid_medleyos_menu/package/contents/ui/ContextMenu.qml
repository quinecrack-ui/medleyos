// SPDX-License-Identifier: Apache-2.0
//
// The menu of the right click on an app: favorites, and what Plasma offers for
// it (add to the dock or to the desktop, its own actions, uninstall).
import QtQuick
import org.kde.plasma.extras as PlasmaExtras

Item {
    id: context

    property var favoritesModel: null
    property var model: null
    property int row: -1
    property var actions: []

    signal closeRequested()

    function show(item, model, row, favoriteId, actionList) {
        const list = [];
        if (favoriteId) {
            const favorite = favoritesModel.isFavorite(favoriteId);
            list.push({
                text: favorite ? i18n("Remove from Favorites") : i18n("Add to Favorites"),
                icon: favorite ? "bookmark-remove" : "bookmark-new",
                favoriteId,
                favorite,
            });
        }
        if (actionList?.length > 0) {
            if (list.length > 0) {
                list.push({ type: "separator" });
            }
            list.push(...actionList);
        }
        if (list.length === 0) {
            return;
        }
        // The entries of the last time have to go first.
        actions = [];
        context.model = model;
        context.row = row;
        actions = list;
        menu.visualParent = item;
        menu.openRelative();
    }

    function run(action) {
        if (action.favoriteId) {
            if (action.favorite) {
                favoritesModel.removeFavorite(action.favoriteId);
            } else {
                favoritesModel.addFavorite(action.favoriteId);
            }
        } else if (model.trigger(row, action.actionId, action.actionArgument)) {
            closeRequested();
        }
    }

    visible: false

    PlasmaExtras.Menu {
        id: menu
        placement: PlasmaExtras.Menu.BottomPosedLeftAlignedPopup
    }

    Instantiator {
        model: context.actions
        delegate: entry
        onObjectAdded: (index, object) => menu.addMenuItem(object)
        onObjectRemoved: (index, object) => menu.removeMenuItem(object)
    }

    Component {
        id: submenu
        PlasmaExtras.Menu {}
    }

    Component {
        id: entry

        PlasmaExtras.MenuItem {
            id: item

            required property var modelData
            readonly property var children: modelData.subActions
                ? submenu.createObject(item, { visualParent: item.action }) : null
            readonly property Instantiator filler: Instantiator {
                active: item.children !== null
                model: item.modelData.subActions
                delegate: entry
                onObjectAdded: (index, object) => item.children.addMenuItem(object)
                onObjectRemoved: (index, object) => item.children.removeMenuItem(object)
            }

            text: modelData.text ?? ""
            icon: modelData.icon ?? null
            separator: modelData.type === "separator"
            section: modelData.type === "title"
            enabled: modelData.type !== "title" && (modelData.enabled ?? true)
            checkable: modelData.checkable ?? false
            checked: modelData.checked ?? false
            onClicked: context.run(modelData)
        }
    }
}
