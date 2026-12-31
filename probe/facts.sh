export DBUS_SYSTEM_BUS_ADDRESS=$DBUS_SESSION_BUS_ADDRESS
mkdir -p /tmp/shots ~/Downloads ~/Documents ~/.config; sudo mkdir -p /var/home
printf 'XDG_DOCUMENTS_DIR="$HOME/Documents"\nXDG_DOWNLOAD_DIR="$HOME/Downloads"\n' > ~/.config/user-dirs.dirs
look() { for w in $(xwininfo -root -tree | grep -oE '^ +0x[0-9a-f]+' ); do xwininfo -id $w | grep -q IsViewable || continue; xprop -id $w WM_CLASS | grep -q '"' || continue; echo "-- $w $(xwininfo -id $w | grep -E 'geometry|Override' | tr -d '\n') $(xprop -id $w _NET_WM_NAME _NET_WM_STATE | grep -v 'not found' | tr '\n' ' ')"; done; import -window root -resize 50% /tmp/shots/$1.jpg; echo "@@ $1"; base64 -w0 /tmp/shots/$1.jpg; echo; echo "@@"; }
B=com.usebottles.bottles; BP=~/.var/app/$B/data/bottles/bottles/MedleyOS
runit() { timeout $1 python3 -c '
import sys; sys.path.insert(0, "/usr/lib/medleyos")
from pathlib import Path
from launcher import windows
windows.ensure_bottle()
print(windows.start(sys.argv[1], sys.argv[2], folder=Path.home()/"Downloads"))' "${@:2}"; }
cd ~/Downloads
curl -fsSL -o rm.exe https://github.com/rainmeter/rainmeter/releases/download/v4.5.28.3936/Rainmeter-4.5.28.exe
curl -fsSL -o lv.exe https://github.com/lively-community/lively/releases/download/v2.2.1.0/lively_setup_x86_full_v2210.exe
runit 700 ~/Downloads/rm.exe "/S" >/tmp/o 2>&1
ls "$BP/drive_c/windows/Fonts" | head -40
R="$BP/drive_c/Program Files/Rainmeter/Rainmeter.exe"
echo "#### rainmeter"; (runit 60 "$R" "" >/tmp/o 2>&1 &); sleep 45; look rainmeter; flatpak kill $B; sleep 3; grep bridge: /tmp/o
echo "#### winedebug"
flatpak run --command=bottles-cli $B edit -b MedleyOS --env-var WINEDEBUG=+appbar 2>&1 | tail -2; grep -A3 Environment_Var $BP/bottle.yml
timeout 90 medleyos-bridge test bar left 8 >/tmp/o 2>&1; echo "traces: $(grep -c trace:appbar /tmp/o)"
flatpak run --command=bottles-cli $B edit -b MedleyOS --env-var WINEDEBUG= 2>&1 | tail -2; grep -A3 Environment_Var $BP/bottle.yml
timeout 90 medleyos-bridge test bar left 8 >/tmp/o 2>&1; echo "after: $(grep -c trace:appbar /tmp/o) $(grep -c fixme /tmp/o) lines $(wc -l </tmp/o)"
echo "#### lively"; runit 300 ~/Downloads/lv.exe "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART" >/tmp/o 2>&1; tail -3 /tmp/o | cut -c1-200
L=$(find $BP/drive_c -name 'Lively.exe' | head -1); ls "$BP/drive_c/Program Files/dotnet/shared" 2>&1
(runit 100 "$L" "" >/tmp/o 2>&1 &); sleep 70; look lively; flatpak kill $B; sleep 3; grep -vE 'dbus|dconf|lsteam' /tmp/o | tail -30 | cut -c1-250
