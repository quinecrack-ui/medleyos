// Icon next to the clock while an older version of MedleyOS is running and a
// newer one is on the disk. Asks which one the computer starts by default.
//
// It is only a front end: it reads `medleyos-update newer --machine` and runs
// `pkexec medleyos-update rollback NAME`. medleyos-version-icon puts it in the
// panel at login, only if it is needed. The widget takes itself out.
import QtQuick
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.kde.plasma.components as PlasmaComponents
import org.kde.plasma.plasma5support as Plasma5Support
import org.kde.plasma.plasmoid

PlasmoidItem {
    id: root

    property var current: ({ name: "", date: "", number: "" })
    property var newer: ({ name: "", date: "", number: "" })
    // "current", "newer" or "other": what starts after a restart.
    property string startsBy: ""
    // "ask", "working" or "restart".
    property string step: "ask"
    property string errorText: ""

    readonly property string updateCommand: "/usr/bin/medleyos-update"
    readonly property string iconCommand: "/usr/libexec/medleyos-version-icon"

    Plasmoid.icon: "system-software-update"
    toolTipMainText: i18n("Newer Version Installed")
    toolTipSubText: i18n("You are using an older version of MedleyOS. Choose which one the computer starts.")
    switchWidth: Kirigami.Units.gridUnit * 14
    switchHeight: Kirigami.Units.gridUnit * 10

    Component.onCompleted: read()
    onExpandedChanged: function (expanded) {
        if (expanded && step === "ask") {
            errorText = "";
            read();
        }
    }

    function read() {
        shell.run(updateCommand + " newer --machine", (code, output) => {
            if (code !== 0) {
                return;
            }
            const values = {};
            for (const line of output.split("\n")) {
                const at = line.indexOf("=");
                if (at > 0) {
                    values[line.slice(0, at)] = line.slice(at + 1);
                }
            }
            startsBy = values.default ?? "";
            current = version(values.current ?? "");
            newer = version(values.newer ?? "");
            if (newer.name === "") {
                // The newest version is running now, or an update was installed
                // after login. Nothing else removes the icon in the first case:
                // see medleyos-version-icon.
                leave("hide");
            }
        });
    }

    // NAME|TIME|NUMBER. The name goes to a command, so only the expected one is used.
    function version(text) {
        const [name, time, number] = text.split("|");
        if (!/^[A-Za-z0-9._:-]+$/.test(name)) {
            return { name: "", date: "", number: "" };
        }
        return {
            name: name,
            number: number ?? "",
            date: time ? new Date(Number(time) * 1000).toLocaleString(Qt.locale(), Locale.ShortFormat) : i18n("Unknown date")
        };
    }

    function choose(which) {
        const name = which === "newer" ? newer.name : current.name;
        errorText = "";
        if (startsBy === which) {
            chosen(which);
            return;
        }
        step = "working";
        shell.run("pkexec " + updateCommand + " rollback " + name, (code, output) => {
            step = "ask";
            if (code === 0) {
                startsBy = which;
                chosen(which);
            } else if (code !== 126) { // 126: the password dialog was closed
                errorText = i18n("The version could not be changed. Try it from MedleyOS Updates, in System Settings.");
            }
        });
    }

    function chosen(which) {
        if (which === "newer") {
            step = "restart";
            return;
        }
        leave("keep " + newer.name);
    }

    // Takes the icon out of the panel: "hide" until the next login, or
    // "keep NAME" until there is another newer version.
    function leave(how) {
        expanded = false;
        shell.run(iconCommand + " " + how, () => {});
    }

    Plasma5Support.DataSource {
        id: shell

        property var callbacks: ({})

        function run(command, callback) {
            callbacks[command] = callback;
            connectSource(command);
        }

        engine: "executable"
        onNewData: (source, data) => {
            disconnectSource(source);
            const callback = callbacks[source];
            delete callbacks[source];
            if (callback) {
                callback(data["exit code"], data.stdout);
            }
        }
    }

    fullRepresentation: Item {
        Layout.preferredWidth: Kirigami.Units.gridUnit * 20
        Layout.minimumWidth: Layout.preferredWidth
        Layout.preferredHeight: content.implicitHeight + 2 * content.anchors.margins
        Layout.minimumHeight: Layout.preferredHeight
        Layout.maximumHeight: Layout.preferredHeight

        ColumnLayout {
            id: content

            anchors {
                left: parent.left
                right: parent.right
                top: parent.top
                margins: Kirigami.Units.largeSpacing
            }
            spacing: Kirigami.Units.largeSpacing

            Kirigami.Heading {
                Layout.fillWidth: true
                level: 3
                wrapMode: Text.WordWrap
                text: root.step === "restart" ? i18n("Restart to Use the Newest Version")
                                              : i18n("Which version should the computer start?")
            }

            PlasmaComponents.Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                // The versions published before 2026-12-30 may have no number.
                readonly property bool numbered: root.current.number !== "" && root.newer.number !== ""
                text: root.step === "restart"
                    ? (numbered ? i18n("The computer will start MedleyOS v%1 from now on.", root.newer.number)
                                : i18n("The computer will start the version of %1 from now on.", root.newer.date))
                    : numbered ? i18n("You are using MedleyOS v%1. A newer one, v%2, is also installed.", root.current.number, root.newer.number)
                    : i18n("You are using the version of %1. A newer one, of %2, is also installed.", root.current.date, root.newer.date)
            }

            PlasmaComponents.Label {
                Layout.fillWidth: true
                visible: root.step !== "restart" && text !== ""
                wrapMode: Text.WordWrap
                opacity: 0.75
                text: root.startsBy === "newer" ? i18n("Now the newest one starts by default.")
                    : root.startsBy === "current" ? i18n("Now the one in use starts by default.") : ""
            }

            PlasmaComponents.Label {
                Layout.fillWidth: true
                visible: root.errorText !== ""
                wrapMode: Text.WordWrap
                color: Kirigami.Theme.negativeTextColor
                text: root.errorText
            }

            PlasmaComponents.Button {
                Layout.fillWidth: true
                visible: root.step !== "restart"
                enabled: root.step === "ask"
                icon.name: "system-software-update"
                text: i18n("Start the Newest One")
                onClicked: root.choose("newer")
            }

            PlasmaComponents.Button {
                Layout.fillWidth: true
                visible: root.step !== "restart"
                enabled: root.step === "ask"
                icon.name: "object-locked"
                text: i18n("Keep the One in Use")
                onClicked: root.choose("current")
            }

            PlasmaComponents.Button {
                Layout.fillWidth: true
                visible: root.step === "restart"
                icon.name: "system-reboot"
                text: i18n("Restart Now")
                // The same call as in the MedleyOS Updates page.
                onClicked: shell.run("busctl --user call org.kde.Shutdown /Shutdown org.kde.Shutdown logoutAndReboot", () => {})
            }

            PlasmaComponents.Button {
                Layout.fillWidth: true
                visible: root.step === "restart"
                icon.name: "chronometer"
                text: i18n("Restart Later")
                onClicked: root.leave("hide")
            }
        }
    }
}
