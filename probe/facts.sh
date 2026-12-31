export DBUS_SYSTEM_BUS_ADDRESS=$DBUS_SESSION_BUS_ADDRESS
mkdir -p /tmp/shots ~/Downloads ~/Documents ~/.config; sudo mkdir -p /var/home
printf 'XDG_DOCUMENTS_DIR="$HOME/Documents"\nXDG_DOWNLOAD_DIR="$HOME/Downloads"\n' > ~/.config/user-dirs.dirs
look() { for w in $(xwininfo -root -tree | grep -oE '^ +0x[0-9a-f]+' ); do xwininfo -id $w | grep -q IsViewable || continue; xprop -id $w WM_CLASS | grep -q '"' || continue; echo "-- $w $(xwininfo -id $w | grep -E 'geometry|Override' | tr -d '\n')"; xprop -id $w WM_CLASS _NET_WM_NAME _NET_WM_WINDOW_TYPE _NET_WM_STATE _NET_WM_STRUT_PARTIAL | grep -v 'not found'; done; import -window root /tmp/shots/$1.png; }
B=com.usebottles.bottles; BP=~/.var/app/$B/data/bottles/bottles/MedleyOS
grep -rn WINEDEBUG "$(flatpak info --show-location $B)/files/share/bottles/bottles" --include=*.py | head
WINEDEBUG=+appbar timeout 700 medleyos-bridge test bar left 25 >/tmp/o 2>&1 & for i in $(seq 330); do sleep 2; pgrep -f test-bar.exe >/dev/null && break; done; sleep 8
for p in $(pgrep -f 'test-bar.exe|wineserver|x11.py|bottles-cli'); do echo "$p $(tr '\0' ' ' </proc/$p/cmdline | cut -c1-60) :: $(sudo tr '\0' '\n' </proc/$p/environ | grep WINEDEBUG)"; done; look bar; wait; grep -c trace /tmp/o; head -c 1500 /tmp/o
cd ~/Downloads
get() { u=$(curl -fsSL "https://api.github.com/repos/$1/releases?per_page=60" | grep -oE "https://[^\"]*$2" | head -1); echo "$u"; curl -fsSL -o $3 "$u"; ls -l $3; }
runit() { python3 -c '
import sys; sys.path.insert(0, "/usr/lib/medleyos")
from pathlib import Path
from launcher import windows
print(windows.start(sys.argv[1], folder=Path.home()/"Downloads", *([sys.argv[2]] if sys.argv[2:] else [])))' "$@"; }
get rainmeter/rainmeter 'Rainmeter-4[0-9.]+\.exe' rm.exe
get rocksdanister/lively 'lively_setup_x86_full[^"]*\.exe' lv.exe
timeout 200 python3 -c 1; (timeout 150 python3 -c '
import sys; sys.path.insert(0, "/usr/lib/medleyos")
from pathlib import Path
from launcher import windows
print(windows.start(Path.home()/"Downloads/rm.exe", "/S", Path.home()/"Downloads"))' >/tmp/o 2>&1); tail -3 /tmp/o | cut -c1-200
R="$BP/drive_c/Program Files/Rainmeter/Rainmeter.exe"; medleyos-bridge check "$R"
echo "#### rainmeter"; (timeout 90 python3 -c '
import sys; sys.path.insert(0, "/usr/lib/medleyos")
from launcher import windows
print(windows.start(sys.argv[1]))' "$R" >/tmp/o 2>&1 &); sleep 50; look rainmeter; sleep 5; xdotool mousemove 1200 100; look rainmeter2 | head -40; flatpak kill $B; sleep 3; grep -vE 'dbus|fixme' /tmp/o | tail | cut -c1-200
echo "#### lively"; (timeout 300 python3 -c '
import sys; sys.path.insert(0, "/usr/lib/medleyos")
from pathlib import Path
from launcher import windows
print(windows.start(Path.home()/"Downloads/lv.exe", "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART", Path.home()/"Downloads"))' >/tmp/o 2>&1); tail -5 /tmp/o | cut -c1-200
L=$(find $BP/drive_c -name 'Lively.exe' | head -1); echo "$L"; ls "$(dirname "$L")" | head -20; medleyos-bridge check "$L"
(timeout 120 python3 -c '
import sys; sys.path.insert(0, "/usr/lib/medleyos")
from launcher import windows
print(windows.start(sys.argv[1]))' "$L" >/tmp/o 2>&1 &); sleep 80; look lively; sleep 5; flatpak kill $B; sleep 3; grep -vE 'dbus' /tmp/o | tail -30 | cut -c1-250
