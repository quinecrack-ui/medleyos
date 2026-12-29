#!/usr/bin/bash
# Checks "medleyos-android arm" with a real Android, in the virtual machine of
# GitHub Actions (.github/workflows/android-arm.yml). It installs Waydroid and
# changes the system, so do not run it on your own computer.
set -euo pipefail

COMMAND=$PWD/files/system/usr/bin/medleyos-android
APPS=https://get.videolan.org/vlc-android
PACKAGE=org.videolan.vlc
export XDG_RUNTIME_DIR=/run/user/$UID WAYLAND_DISPLAY=wayland-medleyos
export DBUS_SESSION_BUS_ADDRESS=unix:path=$XDG_RUNTIME_DIR/bus

android() { sudo waydroid shell -- "$@"; }

start_android() {
    waydroid session start > "session-$1.log" 2>&1 &
    for _ in $(seq 60); do
        if [ "$(android getprop sys.boot_completed 2>/dev/null | tr -d '\r')" = 1 ]; then
            sleep 10
            echo "== Android started ($1): $(android getprop ro.product.cpu.abilist)"
            return
        fi
        kill -0 $! 2>/dev/null || break
        sleep 5
    done
    echo "::error::Android did not start ($1)"
    tail -20 "session-$1.log"
    sudo tail -40 /var/lib/waydroid/waydroid.log
    android logcat -d -b crash | tail -60 || true
    return 1
}

install_app() {
    sudo mkdir -p ~/.local/share/waydroid/data/local/tmp
    sudo cp app.apk ~/.local/share/waydroid/data/local/tmp/app.apk
    sudo chmod 644 ~/.local/share/waydroid/data/local/tmp/app.apk
    android pm install -r /data/local/tmp/app.apk 2>&1 || true
}

stop_android() { waydroid session stop || true; sleep 5; }

echo "== App"
version=$(curl -fsSL "$APPS/" | grep -oE 'href="[0-9]+\.[0-9]+\.[0-9]+/"' | grep -oE '[0-9.]+' | sort -V | tail -1)
curl -fsSL -o app.apk "$APPS/$version/VLC-Android-$version-arm64-v8a.apk"
unzip -l app.apk | grep -oE 'lib/[^/]+/' | sort | uniq -c

echo "== Android"
sudo "$COMMAND" setup | grep -v Downloading
"$COMMAND" status

start_android before
result=$(install_app)
echo "Without the translator: $result"
grep -q INSTALL_FAILED_NO_MATCHING_ABIS <<< "$result"
stop_android

sudo "$COMMAND" arm on
"$COMMAND" status
start_android on
android logcat -d | grep -iE 'nbpoke|berberis' | head -20 || true
result=$(install_app)
echo "With the translator: $result"
grep -q Success <<< "$result"
android dumpsys package "$PACKAGE" | grep primaryCpuAbi
android logcat -c
android settings put system screen_off_timeout 1800000  # Waydroid pauses Android with it
waydroid app launch "$PACKAGE"
sleep 45
android logcat -d -b crash | head -80
android dumpsys activity activities | grep -E 'topResumedActivity|ResumedActivity' || true
echo "== Libraries of the app that are loaded"
pid=$(android pidof "$PACKAGE" | tr -d '\r') || {
    echo "::error::The app is not running"
    android logcat -d | grep -iE "$PACKAGE|AndroidRuntime|nbpoke|berberis" | tail -60
    exit 1
}
android cat "/proc/$pid/maps" | grep -E 'berberis|vlc|\.apk' | awk '{print $6}' | sort -u | tee maps.log
grep -q libberberis_arm64_real.so maps.log
android screencap -p /data/local/tmp/screen.png || true
sudo cp ~/.local/share/waydroid/data/local/tmp/screen.png . || true
sudo chown "$UID" screen.png || true
stop_android

sudo "$COMMAND" arm off
start_android off
[ "$(android getprop ro.product.cpu.abilist | tr -d '\r')" = x86_64,x86 ]
stop_android
echo "== All correct"
