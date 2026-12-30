// SPDX-License-Identifier: Apache-2.0

import QtQuick
import QtQuick.Controls as QQC2
import QtQuick.Layouts
import org.kde.kirigami as Kirigami
import org.medleyos.welcome

Step {
    id: root

    signal restartNeeded

    readonly property string now: status.values.now ?? ""
    readonly property string next: status.values.next ?? ""
    readonly property string blocker: status.values.blocker ?? ""
    readonly property bool restartPending: now !== next
    property var results: []
    readonly property int failures: results.filter(r => !r.ok).length

    // The same texts as the Anti-Cheat page of System Settings.
    function blockerText(code) {
        switch (code) {
        case "secure-boot-nvidia":
            return i18n("Secure Boot is off. With it off, the anti-cheat settings stop the Nvidia driver from loading and the computer would start with a black screen. Enable Secure Boot in the firmware setup, then come back here.");
        case "unsigned-modules":
            return i18n("Unsigned kernel modules were loaded during this session, and the anti-cheat settings would stop them from loading. Remove them and restart the computer, then come back here.");
        case "iommu-off":
            return i18n("The IOMMU is turned off with a kernel argument, usually because this hardware has problems with it on. Support cannot be turned on while it is off.");
        default:
            return code;
        }
    }

    function checkName(id) {
        switch (id) {
        case "secure-boot":
            return i18n("Secure Boot is on");
        case "moks":
            return i18n("No unknown Secure Boot keys");
        case "tpm":
            return i18n("TPM 2.0 security chip");
        case "measured-boot":
            return i18n("The startup is recorded in the TPM");
        case "kernel":
            return i18n("Signed system kernel");
        case "modules":
            return i18n("Signed drivers");
        case "iommu-off":
            return i18n("The IOMMU is on");
        case "iommu-passthrough":
            return i18n("The IOMMU protects the memory");
        case "lockdown":
            return i18n("The kernel is locked down");
        case "kexec":
            return i18n("The kernel cannot be replaced while running");
        case "bpf":
            return i18n("The security module that the anti-cheat uses is active");
        default:
            return id;
        }
    }

    function checkHelp(id) {
        switch (id) {
        case "secure-boot":
            return i18n("Restart, open the firmware setup (usually with Del, F2 or F10 just after turning the computer on) and enable Secure Boot with the factory keys.");
        case "moks":
            return i18n("Someone added a Secure Boot key that Epic does not know, for example for a driver built on this computer. The keys are shared by all the systems installed. Remove the key only if you know what used it.");
        case "tpm":
            return i18n("Enable it in the firmware setup. It is called fTPM on AMD and PTT on Intel.");
        case "measured-boot":
            return i18n("It needs the TPM. If the TPM is enabled and this still fails, check that the computer starts in UEFI mode, with CSM or Legacy turned off in the firmware setup.");
        case "kernel":
            return i18n("The kernel is not the one of MedleyOS. Update the system or go back to the previous version from the boot menu.");
        case "modules":
            return i18n("A driver without a signature is loaded. If you installed one by hand, remove it and restart.");
        case "iommu-off":
            return i18n("Enable it in the firmware setup. It is called IOMMU or AMD-Vi on AMD, and VT-d on Intel.");
        case "iommu-passthrough":
        case "lockdown":
        case "kexec":
            return i18n("The anti-cheat support sets it. Turn the support on and restart; if it is already on, restart.");
        case "bpf":
            return i18n("MedleyOS has it active by default. If you changed the kernel argument \"lsm\", remove it.");
        default:
            return "";
        }
    }

    iconName: "medleyos-anticheat"
    heading: root.resumed ? i18n("Is this computer ready for Easy Anti-Cheat?") : i18n("Games with Easy Anti-Cheat")
    readonly property bool resumed: Assistant.resumeAntiCheat

    Command {
        id: status
        program: "medleyos-anticheat"
        Component.onCompleted: run(["status", "--machine"])
    }

    Command {
        id: enable
        program: "medleyos-anticheat"
        asRoot: true
        onSucceeded: {
            Assistant.rememberAntiCheat();
            root.restartNeeded();
        }
        onFinished: status.run(["status", "--machine"])
    }

    Command {
        id: check
        program: "medleyos-check-anticheat"
        asRoot: true
        onSucceeded: root.results = all("check").map(line => {
            const fields = line.split("|");
            return { id: fields[0], ok: fields[1] === "ok" };
        })
    }

    Paragraph {
        visible: !root.resumed
        text: i18n("Do you play games that use Easy Anti-Cheat for Linux, such as Fortnite? They need some kernel settings that MedleyOS leaves off, because they disable hibernation and block undervolting and some fan control tools.")
    }

    Paragraph {
        visible: root.resumed
        text: i18n("You turned on the support for Easy Anti-Cheat and the computer has restarted. Now you can check whether something else is missing. The check needs your password, because it reads the keys of the firmware, and it does not change anything.")
    }

    Paragraph {
        visible: !root.resumed && root.next === "off"
        text: i18n("If you do not play them, go to the next step. You can change it later in System Settings, on the Anti-Cheat page.")
    }

    Kirigami.InlineMessage {
        Layout.fillWidth: true
        type: Kirigami.MessageType.Warning
        visible: status.values.next !== undefined && root.next !== "on" && root.blocker !== ""
        text: root.blockerText(root.blocker)
    }

    Kirigami.InlineMessage {
        Layout.fillWidth: true
        type: Kirigami.MessageType.Error
        visible: text !== ""
        text: enable.errorText || check.errorText || status.errorText
    }

    QQC2.Button {
        visible: status.values.next !== undefined && root.next !== "on" && root.blocker === ""
        enabled: !enable.running && !status.running
        text: i18n("Yes, Turn On the Support")
        icon.name: "security-high"
        onClicked: enable.run(["enable", "--yes"])
    }

    QQC2.ProgressBar {
        Layout.fillWidth: true
        visible: enable.running || check.running
        indeterminate: true
    }

    CheckRow {
        visible: root.next === "on"
        level: root.restartPending ? "warning" : "ok"
        text: root.restartPending ? i18n("The support will be on after a restart") : i18n("The support is on")
        detail: root.restartPending ? i18n("After the restart, this assistant opens again to check the other requirements.") : ""
    }

    QQC2.Button {
        visible: root.next === "on" && root.restartPending
        text: i18n("Restart Now")
        icon.name: "system-reboot"
        enabled: Assistant.busy === 0
        onClicked: Assistant.restart()
    }

    QQC2.Button {
        visible: root.now === "on" && !root.restartPending
        text: root.results.length > 0 ? i18n("Check Again") : i18n("Check This Computer")
        icon.name: "view-refresh"
        enabled: !check.running
        onClicked: check.run(["--machine"])
    }

    Kirigami.InlineMessage {
        Layout.fillWidth: true
        visible: root.results.length > 0
        type: root.failures === 0 ? Kirigami.MessageType.Positive : Kirigami.MessageType.Warning
        text: root.failures === 0 ? i18n("This computer meets every requirement. For Fortnite, install the Epic Games Launcher.")
                                  : i18np("One requirement is missing. The games will not start until it is fixed.",
                                          "%1 requirements are missing. The games will not start until they are fixed.", root.failures)
    }

    QQC2.Button {
        visible: root.results.length > 0 && root.failures === 0
        text: i18n("Install the Epic Games Launcher")
        icon.name: "download"
        onClicked: {
            Assistant.launch("/usr/bin/medleyos-install-epic-launcher");
            enabled = false;
        }
    }

    // What fails goes first.
    Repeater {
        model: root.results.filter(r => !r.ok).concat(root.results.filter(r => r.ok))

        CheckRow {
            required property var modelData
            level: modelData.ok ? "ok" : "error"
            text: root.checkName(modelData.id)
            detail: modelData.ok ? "" : root.checkHelp(modelData.id)
        }
    }
}
