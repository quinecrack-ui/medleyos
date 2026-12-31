export DBUS_SYSTEM_BUS_ADDRESS=$DBUS_SESSION_BUS_ADDRESS
mkdir -p /tmp/shots ~/Downloads ~/Documents ~/.config; sudo mkdir -p /var/home
printf 'XDG_DOCUMENTS_DIR="$HOME/Documents"\nXDG_DOWNLOAD_DIR="$HOME/Downloads"\n' > ~/.config/user-dirs.dirs
flatpak --version
B=com.usebottles.bottles; BP=~/.var/app/$B/data/bottles/bottles/MedleyOS
wins() { echo "## $1"; for w in $(xwininfo -root -tree | grep -oE '^ +0x[0-9a-f]+' ); do i=$(xwininfo -id $w); grep -q IsViewable <<<"$i" || continue; xprop -id $w WM_CLASS | grep -q '"' || continue; echo "  $w $(grep -oE 'geometry.*' <<<"$i") $(grep -oE 'Redirect State: .*' <<<"$i") $(xprop -id $w _NET_WM_NAME _NET_WM_WINDOW_TYPE _NET_WM_STATE _NET_WM_STRUT_PARTIAL | grep -v 'not found' | sed 's/.*= //' | tr '\n' ' ')"; done
  for p in $(pgrep -f 'x11.py|\.exe|wineserver'); do echo "  ps $p ns=$(sudo readlink /proc/$p/ns/pid) $(tr '\0' ' ' </proc/$p/cmdline | cut -c1-110)"; done | grep -v 'winedevice\|svchost\|plugplay'; flatpak ps 2>/dev/null | head; }
cat > /tmp/r.py <<'P'
import sys; sys.path.insert(0, "/usr/lib/medleyos")
from pathlib import Path
from launcher import windows
windows.ensure_bottle()
print(windows.start(sys.argv[1], sys.argv[2], folder=Path.home()/"Downloads"))
P
cd ~/Downloads
curl -fsSL -o rm.exe https://github.com/rainmeter/rainmeter/releases/download/v4.5.28.3936/Rainmeter-4.5.28.exe
timeout 700 python3 /tmp/r.py ~/Downloads/rm.exe "/S" >/tmp/o 2>&1
R="$BP/drive_c/Program Files/Rainmeter/Rainmeter.exe"
stop() { flatpak kill $B; sleep 4; pkill -f x11.py; }
f() { grep -vE 'dbus|dconf|lsteam|INFO|^$' $1 | cut -c1-220 | tail -25; }
stop
echo "#### 1 bar, then widget"
(time timeout 60 medleyos-bridge test bar 25) >/tmp/a 2>&1 & sleep 12; wins "bar alone"
(time timeout 60 medleyos-bridge test widget 25) >/tmp/b 2>&1 & sleep 10; wins "bar and widget"; sleep 12; wins "after the bar"; wait; f /tmp/a; f /tmp/b; stop
echo "#### 2 bar, then Rainmeter"
(time timeout 90 medleyos-bridge test bar 50) >/tmp/a 2>&1 & sleep 12; (time timeout 40 python3 /tmp/r.py "$R" "") >/tmp/b 2>&1 & sleep 22; wins "bar and Rainmeter"; wait; f /tmp/a; f /tmp/b; stop
echo "#### 3 Rainmeter, then bar"
(time timeout 90 python3 /tmp/r.py "$R" "") >/tmp/b 2>&1 & sleep 20; wins Rainmeter; (time timeout 50 medleyos-bridge test bar 25) >/tmp/a 2>&1 & sleep 15; wins "Rainmeter and bar"; sleep 20; wins "after the bar";  stop; wait; f /tmp/a; f /tmp/b
echo "#### 4 Rainmeter, then bar again after closing"
