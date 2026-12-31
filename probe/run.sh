set -x
sudo apt-get update -q >/dev/null; sudo apt-get install -y -q flatpak xvfb openbox dbus-x11 xdotool x11-utils x11-apps imagemagick gcc-mingw-w64-x86-64 python3-yaml >/dev/null
sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0
sudo flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
sudo flatpak install --system -y --noninteractive flathub com.usebottles.bottles | tail -1
sudo cp -a files/system/usr/lib/medleyos /usr/lib/; sudo cp files/system/usr/bin/medleyos-{bridge,open,protection} /usr/bin/
sudo files/src/medleyos_bridge/build.sh /usr/lib/medleyos/bridge; sudo chmod -R a+rX /usr/lib/medleyos
export XDG_RUNTIME_DIR=/run/user/$(id -u); sudo loginctl enable-linger $USER; sleep 2; sudo mkdir -p $XDG_RUNTIME_DIR; sudo chown $USER $XDG_RUNTIME_DIR
Xvfb :9 -screen 0 1280x800x24 >/dev/null 2>&1 & export DISPLAY=:9; sleep 2; openbox >/dev/null 2>&1 & sleep 1
xsetroot -solid '#803020'
timeout 1500 dbus-run-session -- bash probe/facts.sh
