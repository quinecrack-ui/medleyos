// SPDX-License-Identifier: Apache-2.0
//
// Opens one page of each kind with the files of settings-cards.patch, while
// the image is built. build-mosaic.sh reads what it prints.

import QtQuick
import QtQuick.Controls as QQC2
import org.kde.kirigami as Kirigami
import org.kde.kcmutils as KCM

Window {
    width: 900
    height: 700
    visible: true

    KCM.SimpleKCM {
        width: 800
        height: 300

        Kirigami.FormLayout {
            id: form

            QQC2.CheckBox {
                Kirigami.FormData.label: "Label:"
            }
            Kirigami.Separator {
                Kirigami.FormData.label: "Section"
                Kirigami.FormData.isSection: true
            }
            QQC2.CheckBox {
                Kirigami.FormData.label: "Label:"
            }
        }
    }

    KCM.SimpleKCM {
        y: 300
        width: 800
        height: 200

        Kirigami.Form {
            Kirigami.FormGroup {
                title: "Section"

                Kirigami.FormEntry {
                    title: "Label:"
                    contentItem: QQC2.CheckBox {}
                }
                Kirigami.FormSeparator {}
            }
        }
    }

    KCM.ScrollViewKCM {
        y: 500
        width: 400
        height: 200
        view: ListView {}
    }

    KCM.GridViewKCM {
        x: 400
        y: 500
        width: 400
        height: 200
    }

    Component.onCompleted: Application.name = "systemsettings"

    Timer {
        interval: 1500
        running: true
        onTriggered: {
            // "cards" exists only in the changed file. Not console.log: Fedora
            // turns off the debug messages of Qt.
            console.warn("cards:", form.cards, form.height > 0);
            Qt.quit();
        }
    }
}
