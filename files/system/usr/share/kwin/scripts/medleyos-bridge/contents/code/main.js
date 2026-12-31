/* SPDX-License-Identifier: Apache-2.0
 *
 * Part of the desktop bridge (docs/decisions.md). The desktop of Plasma and the
 * wallpaper of a Windows program are both windows of type desktop, in the same
 * layer. KWin puts a new one at the bottom, and raises that of Plasma with each
 * click on it. This puts the one of the Windows program above again.
 *
 * Without such a program it only looks at the type of each new window. */

function isPlasma(window) {
    return window.resourceClass === "plasmashell";
}

function isWallpaper(window) {
    return window.desktopWindow && window.resourceClass !== "plasmashell";
}

function raiseWallpapers() {
    const desktops = workspace.stackingOrder.filter(window => window.desktopWindow);
    const wallpapers = desktops.filter(isWallpaper);
    // From bottom to top. Only when it is needed, because raising calls this again.
    if (desktops.slice(-wallpapers.length).some(isPlasma)) {
        wallpapers.forEach(window => workspace.raiseWindow(window));
    }
}

function added(window) {
    if (isWallpaper(window)) {
        // Its place changes when that of Plasma goes above.
        window.stackingOrderChanged.connect(raiseWallpapers);
        workspace.raiseWindow(window);
    }
}

workspace.windowAdded.connect(added);
workspace.stackingOrder.forEach(added);
