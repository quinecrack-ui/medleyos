export DBUS_SYSTEM_BUS_ADDRESS=$DBUS_SESSION_BUS_ADDRESS
B=com.usebottles.bottles; BB=$HOME/.var/app/$B/data/bottles; O=files/system/usr/bin/medleyos-open; C="flatpak run --command=bottles-cli $B"
flatpak info --show-permissions $B; D="$(flatpak info --show-location $B)/files/share/bottles/bottles"
grep -rn 'def create_desktop_entry' -A75 $D | sed 's/.*bottles.bottles.//' | cut -c1-240
grep -n 'def get_programs' -A190 $D/backend/managers/manager.py
echo "#### bottle"; time $C new --bottle-name 'Mis cosas' --environment application 2>&1 | tail -5; ls -a $BB/bottles
echo "#### npp"; time timeout 200 flatpak run --filesystem=$HOME/Downloads --command=bottles-cli $B run -b 'Mis cosas' -e $HOME/Downloads/npp.exe -- /S 2>&1 | tail -5; sleep 5
timeout 60 $C --json programs -b 'Mis cosas' 2>/dev/null; echo; find $BB/bottles/*/drive_c -name '*.lnk'
timeout 60 $C add -b 'Mis cosas' -n 'Mi bloc de notas con un nombre bastante largo' -p "$BB/bottles/Mis-cosas/drive_c/Program Files/Notepad++/notepad++.exe" 2>&1 | tail -3
cat $BB/bottles/Mis-cosas/bottle.yml; ls -la ~/.local/share/applications
echo "#### putty"; (timeout 500 python3 $O $HOME/Downloads/putty.msi; echo rc $?) & 
for i in $(seq 60); do sleep 8; ls ~/.local/share/medleyos/apps/*.json && break; done 2>/dev/null; sleep 30
import -window root /tmp/s.png; convert /tmp/s.png -resize 800 /tmp/s.jpg; for w in $(xdotool search --onlyvisible --name .); do xdotool getwindowname $w; xdotool windowclose $w; done; sleep 12
tail -20 ~/.local/state/medleyos/open.log | cut -c1-300; cat ~/.local/share/medleyos/apps/*.json; grep -a -n -A14 -i 'CurrentVersion.*Uninstall' $BB/bottles/MedleyOS/system.reg | cut -c1-200 | head -50
timeout 60 $C --json programs -b MedleyOS 2>/dev/null
