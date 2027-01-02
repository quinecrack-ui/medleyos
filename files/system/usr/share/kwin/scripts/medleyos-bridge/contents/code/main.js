/* SPDX-License-Identifier: Apache-2.0
 *
 * Part of the desktop bridge (docs/decisions.md). The desktop of Plasma and the
 * wallpaper of a Windows program are both windows of type desktop, in the same
 * layer. KWin puts a new one at the bottom, and raises that of Plasma with each
 * click on it. This puts the one of the Windows program above again.
 *
 * The bars of Windows programs and the panels of Plasma share a layer too. A
 * panel that hides comes out on the edge that the bar has, so it goes above. One
 * that dodges windows does not dodge bars, and only KWin knows where it is: the
 * bar is moved next to it, and x11.py reserves the space up to there.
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

function isBar(window) {
    return window.dock && window.resourceClass !== "plasmashell";
}

function raisePanels() {
    const docks = workspace.stackingOrder.filter(window => window.dock);
    const panels = docks.filter(isPlasma);
    if (docks.slice(-panels.length).some(isBar)) {
        panels.forEach(window => workspace.raiseWindow(window));
    }
}

const MOST_MOVES = 20;  // for a program that puts its bar back each time

function overlap(a, b) {
    return a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height;
}

// Where a bar goes so that a panel does not cover it, or null if it does not.
function nextTo(bar, panel, screen) {
    if (!overlap(bar, panel)) {
        return null;
    }
    const place = {x: bar.x, y: bar.y, width: bar.width, height: bar.height};
    if (panel.width >= panel.height) {
        const top = panel.y + panel.height / 2 < screen.y + screen.height / 2;
        place.y = top ? panel.y + panel.height : panel.y - bar.height;
    } else {
        const left = panel.x + panel.width / 2 < screen.x + screen.width / 2;
        place.x = left ? panel.x + panel.width : panel.x - bar.width;
    }
    return place;
}

const moves = {};

// With the mouse in it, a panel can be one that hides and has come out for a
// moment. This looks again when the mouse has been out of it for a while.
const again = new QTimer();
let looks = 0;
again.interval = 700;
again.singleShot = true;
again.timeout.connect(() => {
    looks -= 1;
    placeBars();
});

function hasMouse(panel) {
    return overlap({x: workspace.cursorPos.x, y: workspace.cursorPos.y, width: 1, height: 1}, panel.frameGeometry);
}

function placeBar(bar) {
    for (const panel of workspace.stackingOrder.filter(window => window.dock && isPlasma(window))) {
        const place = nextTo(bar.frameGeometry, panel.frameGeometry, panel.output.geometry);
        const times = moves[bar.internalId] || 0;
        if (!place || panel.hidden || panel.output !== bar.output || times >= MOST_MOVES) {
            continue;
        }
        if (hasMouse(panel)) {
            looks = 2;
        }
        if (looks > 0) {
            again.start();
            continue;
        }
        moves[bar.internalId] = times + 1;
        bar.frameGeometry = place;
    }
}

function placeBars() {
    workspace.stackingOrder.filter(isBar).forEach(placeBar);
}

function added(window) {
    if (isBar(window)) {
        window.stackingOrderChanged.connect(raisePanels);
        window.frameGeometryChanged.connect(() => placeBar(window));
        window.closed.connect(() => delete moves[window.internalId]);
        placeBar(window);
    } else if (window.dock) {
        window.hiddenChanged.connect(placeBars);
        window.frameGeometryChanged.connect(placeBars);
    }
    if (window.dock) {
        raisePanels();
    }
    if (isWallpaper(window)) {
        // Its place changes when that of Plasma goes above.
        window.stackingOrderChanged.connect(raiseWallpapers);
        workspace.raiseWindow(window);
    }
}

workspace.windowAdded.connect(added);
workspace.stackingOrder.forEach(added);
