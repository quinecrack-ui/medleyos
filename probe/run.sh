set -x
sudo apt-get update -q >/dev/null; sudo apt-get install -y -q flatpak xvfb dbus-x11 xdotool imagemagick >/dev/null
sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0
sudo flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
time sudo flatpak install --system -y --noninteractive flathub com.usebottles.bottles | tail -3
mkdir -p ~/Downloads ~/Documents; cd ~/Downloads
curl -fsSL -o putty.msi https://the.earth.li/~sgtatham/putty/latest/w64/putty-64bit-installer.msi
U=$(curl -fsSL https://api.github.com/repos/notepad-plus-plus/notepad-plus-plus/releases/latest | grep -o 'https://[^"]*Installer.x64.exe' | head -1); curl -fsSL -o npp.exe "$U"
export XDG_RUNTIME_DIR=/run/user/$(id -u); sudo loginctl enable-linger $USER; sleep 2; sudo mkdir -p $XDG_RUNTIME_DIR; sudo chown $USER $XDG_RUNTIME_DIR
Xvfb :9 -screen 0 1280x800x24 >/dev/null 2>&1 & export DISPLAY=:9; sleep 2
cd $GITHUB_WORKSPACE; timeout 1800 dbus-run-session -- bash probe/$PART.sh
