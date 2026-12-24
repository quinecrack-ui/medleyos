// SPDX-License-Identifier: Apache-2.0

import QtQuick
import org.kde.kirigami as Kirigami

Step {
    iconName: "medleyos-logo"
    heading: i18n("Welcome to MedleyOS")

    Paragraph {
        text: i18n("This assistant sets up what MedleyOS includes but does not configure by itself: the look of the desktop, Android apps, Windows programs that need a real Windows, and games with anti-cheat.")
    }

    Paragraph {
        text: i18n("Every step is optional. Nothing is installed or changed unless you choose it, and you can go past any step with Next.")
    }

    Paragraph {
        text: i18n("You can open this assistant again at any time: it is called MedleyOS Assistant in the application menu.")
    }
}
