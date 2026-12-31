export DBUS_SYSTEM_BUS_ADDRESS=$DBUS_SESSION_BUS_ADDRESS
mkdir -p /tmp/shots ~/Downloads ~/Documents ~/.config; sudo mkdir -p /var/home
printf 'XDG_DOCUMENTS_DIR="$HOME/Documents"\nXDG_DOWNLOAD_DIR="$HOME/Downloads"\n' > ~/.config/user-dirs.dirs
look() { for w in $(xwininfo -root -tree | grep -oE '^ +0x[0-9a-f]+' ); do xwininfo -id $w | grep -q IsViewable || continue; xprop -id $w WM_CLASS _NET_WM_NAME _NET_WM_WINDOW_TYPE _NET_WM_STATE _NET_WM_STRUT_PARTIAL | grep -E '\.exe' >/dev/null || continue; echo "-- $w $(xwininfo -id $w | grep -E 'geometry|Override' | tr -d '\n')"; xprop -id $w WM_CLASS _NET_WM_NAME _NET_WM_WINDOW_TYPE _NET_WM_STATE _NET_WM_STRUT_PARTIAL | grep -v 'not found'; done; xprop -root _NET_WORKAREA; import -window root /tmp/shots/$1.png; }
running() { pgrep -af 'x11.py|wineserver|medleyos-bridge.exe' | grep -v pgrep | cut -c1-150; }
echo "#### first"; time timeout 700 medleyos-bridge test wallpaper 25 >/tmp/o1 2>&1 & for i in $(seq 330); do sleep 2; pgrep -f test-wallpaper.exe >/dev/null && break; done; sleep 12; look wallpaper; running; wait %1; sleep 6; echo "after:"; running; tail -5 /tmp/o1
go() { n=$1; shift; echo "#### $n"; "$@" >/tmp/o 2>&1 & p=$!; sleep 22; look $n; wait $p; echo rc $?; grep -vE 'dbus|fixme' /tmp/o | tail -${L:-6} | cut -c1-200; sleep 5; running; }
go bar timeout 120 medleyos-bridge test bar top 25
go widget timeout 120 medleyos-bridge test widget 25
export WINEDEBUG=+appbar; go debug timeout 120 medleyos-bridge test bar left 25; grep -c trace:appbar /tmp/o; unset WINEDEBUG
medleyos-protection isolate on; medleyos-protection status --machine | head -3
go isolated timeout 120 medleyos-bridge test widget 25
medleyos-protection isolate off
cd ~/Downloads
get() { u=$(curl -fsSL https://api.github.com/repos/$1/releases | grep -oE "https://[^\"]*$2" | head -1); echo "$u"; curl -fsSL -o $3 "$u"; ls -l $3; }
get rainmeter/rainmeter 'Rainmeter-[0-9.]+\.exe' rm.exe
timeout 200 flatpak run --filesystem=$HOME/Downloads --command=bottles-cli com.usebottles.bottles run -b MedleyOS -e $HOME/Downloads/rm.exe -- /S >/tmp/o 2>&1; tail -3 /tmp/o | cut -c1-200
B=$(ls -d ~/.var/app/com.usebottles.bottles/data/bottles/bottles/*/ | head -1); R="$B/drive_c/Program Files/Rainmeter/Rainmeter.exe"; ls "$B" "$(dirname "$R")"
medleyos-bridge check "$R"
timeout 100 medleyos-open list --machine | head
echo "#### rainmeter"; (timeout 90 python3 -c '
import sys; sys.path.insert(0, "/usr/lib/medleyos")
from launcher import windows
print(windows.start(sys.argv[1]))' "$R" >/tmp/o 2>&1 &); sleep 45; look rainmeter; running; sleep 10; look rainmeter2; grep -vE 'dbus|fixme' /tmp/o | tail; flatpak kill com.usebottles.bottles
