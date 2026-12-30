export DBUS_SYSTEM_BUS_ADDRESS=$DBUS_SESSION_BUS_ADDRESS
B=com.usebottles.bottles; BB=$HOME/.var/app/$B/data/bottles; O=files/system/usr/bin/medleyos-open; P=files/system/usr/bin/medleyos-protection; C="flatpak run --command=bottles-cli $B"
D="$(flatpak info --show-location $B)/files/share/bottles/bottles"
mkdir -p ~/.config; printf 'XDG_DOCUMENTS_DIR="$HOME/Documents"\nXDG_DOWNLOAD_DIR="$HOME/Downloads"\n' > ~/.config/user-dirs.dirs; sudo mkdir -p /var/home
win() { for i in $(seq ${2:-40}); do sleep 2; xdotool search --onlyvisible --name "$1" >/dev/null && { echo "WINDOW $1 after $((i*2))s"; return; }; done; echo "NO WINDOW $1"; }
closeall() { for w in $(xdotool search --onlyvisible --name .); do echo "close $(xdotool getwindowname $w)"; xdotool windowclose $w; done; sleep 8; pgrep -a wineserver; }
echo "#### mine"; $C new --bottle-name 'Mis cosas' --environment application 2>&1 | tail -1 | cut -c1-200
timeout 200 flatpak run --filesystem=$HOME/Downloads --command=bottles-cli $B run -b 'Mis cosas' -e $HOME/Downloads/npp.exe -- /S >/dev/null 2>&1; sleep 5
$C add -b 'Mis cosas' -n 'Mi bloc de notas con un nombre bastante largo' -p "$BB/bottles/Mis-cosas/drive_c/Program Files/Notepad++/notepad++.exe" >/dev/null 2>&1
echo "#### putty"; timeout 700 python3 $O $HOME/Downloads/putty.msi >/tmp/o 2>&1 & 
win "PuTTY.*Setup" 200; sleep 25; import -window root -resize 700 /tmp/s.jpg; echo "IMG $(base64 -w0 /tmp/s.jpg)"; flatpak kill com.usebottles.bottles; sleep 5; kill %1
sed -n '/kind == "msi"/,/+12p/p' files/system/usr/lib/medleyos/launcher/windows.py | head -5
python3 -c '
import sys, os; sys.path.insert(0, "files/system/usr/lib/medleyos")
from pathlib import Path
from launcher import windows
windows.ensure_bottle(); d=Path.home()/"Downloads"
windows.execute(windows.MSIEXEC, "/i \"Z:" + str(d/"putty.msi").replace("/", "\\") + "\" /qn", d, "putty.msi", "abc")' 2>&1 | grep -v dbus | tail -5
python3 $O list --machine; python3 $P isolate on; python3 $P status --machine | head -9
echo hola > ~/Documents/a.txt
cat > /tmp/w.py <<'X'
import sys; sys.path.insert(0, "files/system/usr/lib/medleyos")
from launcher import windows
def cmd(app, what):
    print(windows.permissions(app=app)); out = windows.start(r"C:\windows\system32\cmd.exe", '/c "' + what + '"', app=app); print(out[-400:])
app = next(a for a in windows.all_programs() if any(sys.argv[1] in p["name"] for p in a["programs"]))
print(app["name"], "free" if windows.is_free(app) else "isolated", app.get("bottle"))
cmd(app, rf"copy H:\Documents\a.txt H:\Documents\{sys.argv[2]}.txt")
X
t() { timeout 200 python3 /tmp/w.py "$1" $2 2>&1 | tail -3; ls ~/Documents; ls -l $BB/bottles/*/dosdevices | grep -E "[hw]: "; }
ID() { python3 $P status --machine | grep "|$1" | head -1 | cut -d= -f2 | cut -d'|' -f1; }
echo "#### isolated"; t PuTTY putty-isolated
for n in PuTTY "Mi bloc"; do echo "#### free $n"; sleep 12; flatpak ps; time python3 $P isolate-app $(ID "$n") off; echo rc $?; done
t PuTTY putty-free; t "Mi bloc" npp-free
python3 $P status --machine | head -9; head -20 ~/.local/share/applications/*npp* ~/.local/share/applications/*bottle*; ls ~/.local/share/applications
echo "#### run"; timeout 100 python3 $O run $(ID "Mi bloc") 0 >/tmp/o2 2>&1 & win "Notepad"; import -window root /tmp/n.png; closeall
timeout 100 python3 $O run $(ID "PuTTY") 2 >/tmp/o2 2>&1 & win "PuTTY"; closeall
echo "#### back"; sleep 10; python3 $P isolate-app $(ID "Mi bloc") on; python3 $P isolate-app $(ID "PuTTY") on; python3 $P status --machine | head -9; t PuTTY putty-again; ls ~/.local/share/applications; python3 $O list --machine
