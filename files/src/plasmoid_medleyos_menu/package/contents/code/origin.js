// SPDX-License-Identifier: Apache-2.0
//
// Which system an app comes from, by the name of its menu entry.
// medleyos-open calls its Windows entries medleyos-windows-*.desktop and
// Waydroid calls its own waydroid.*.desktop. The dock has the same rule
// (files/scripts/mosaic/dock-marks.patch).
.pragma library

const colors = { linux: "#1fa89a", windows: "#3b82c4", android: "#e5a83b" };

function of(id) {
    // The model puts "applications:" or a folder before the name.
    const name = String(id ?? "").split(/[/:]/).pop();
    if (/^medleyos-windows-/.test(name)) {
        return "windows";
    }
    return /^waydroid\./.test(name) ? "android" : "linux";
}
