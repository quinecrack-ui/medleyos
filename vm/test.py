import random, os, base64, io, json, re, socket, subprocess, time, collections
from PIL import Image

def connect(path):
    s = socket.socket(socket.AF_UNIX); s.connect(path); return s, s.makefile("rb")
qs, qf = connect("/tmp/qmp"); qf.readline()
def qmp(name, **a):
    qs.sendall(json.dumps({"execute": name, "arguments": a}).encode() + b"\n")
    while True:
        r = json.loads(qf.readline())
        if "return" in r or "error" in r: return r
qmp("qmp_capabilities")
As, Af = connect("/tmp/agent")
def hello():
    As.settimeout(400)
    while b"hello" not in Af.readline(): pass
def sh(c, quiet=False):
    As.sendall(json.dumps(c).encode() + b"\n")
    while True:
        r = json.loads(Af.readline())
        if "rc" in r: break
    if not quiet: print(f"$ {c[:150]}\n{r['out'].strip()[-5000:]}  [rc {r['rc']}]", flush=True)
    return r["out"]
ENV = "XDG_RUNTIME_DIR=/run/user/1000 DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus WAYLAND_DISPLAY=wayland-0 XDG_CURRENT_DESKTOP=KDE"
def user(c, **k):
    b = base64.b64encode(c.encode()).decode()
    print("user:", c[:200])
    return sh(f"cd /; echo {b} | base64 -d > /tmp/c.sh; runuser -u t -- env HOME=/home/t {ENV} bash /tmp/c.sh", **k)
def ev(js):
    return user(f"busctl --user call org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell evaluateScript s '{js}'")
def screen():
    qmp("screendump", filename="/tmp/x.ppm"); time.sleep(1)
    return Image.open("/tmp/x.ppm").convert("RGB")
def shot(name, wait=6):
    time.sleep(wait); i = screen()
    c = collections.Counter(i.resize((160, 100), 0).getdata()).most_common(1)[0]
    print(f"SHOT {name} size={i.size} main={c[0]} share={c[1]/160:.0f}%")
    b = io.BytesIO(); i.resize((960, 600)).save(b, "JPEG", quality=55)
    d = base64.b64encode(b.getvalue()).decode()
    for n in range(0, len(d), 3000): print(f"IMG {name} {d[n:n+3000]}")
def click(x, y, n=1, button="left"):
    w, h = screen().size
    pos = [{"type": "abs", "data": {"axis": a, "value": int(v * 32767 / m)}} for a, v, m in (("x", x, w), ("y", y, h))]
    qmp("input-send-event", events=pos); time.sleep(.4)
    for _ in range(n):
        for down in (True, False):
            qmp("input-send-event", events=[{"type": "btn", "data": {"down": down, "button": button}}]); time.sleep(.1)
def key(*k): qmp("send-key", keys=[{"type": "qcode", "data": x} for x in k])
def words():
    i = screen(); i.resize((i.width * 3, i.height * 3), 3).convert("L").save("/tmp/o.png")
    t = subprocess.run(["tesseract", "/tmp/o.png", "-", "--psm", "11", "tsv"], capture_output=True, text=True).stdout
    out = []
    for l in t.splitlines()[1:]:
        f = l.split("\t")
        if len(f) > 11 and f[11].strip():
            x, y, w, h = map(int, f[6:10]); out.append((f[11].strip(), (x + w / 2) / 3, (y + h / 2) / 3))
    return out
def click_word(rx, dy=0, last=False):
    f = [w for w in words() if re.fullmatch(rx, w[0])]
    print("click", rx, "found", f)
    if not f: print("WORDS", [w[0] for w in words()]); return False
    w = f[-1 if last else 0]; click(w[1], w[2] + dy); time.sleep(1.5); return True


def login(): sh("systemctl restart display-manager")
def wait_plasma(retry=True):
    for _ in range(60):
        if "org.kde.plasmashell" in user("busctl --user list | grep plasmashell", quiet=True): break
        time.sleep(3)
    else:
        print("NO SESSION"); sh("systemctl status display-manager --no-pager -n 0; loginctl; systemctl --failed --no-pager; systemctl list-jobs --no-pager; ls -l /dev/dri /home; getent passwd t"); sh("journalctl -b --no-pager _TRANSPORT=stdout + _TRANSPORT=syslog + _TRANSPORT=journal | grep -vE 'runuser|audit|NetworkManager|flatpak' | tail -n 45 | cut -c1-230"); sh("journalctl -b --no-pager -u display-manager -u plasmalogin -u user@1000 | tail -n 40 | cut -c1-230"); shot("nosession", 1)
        if retry: login(); wait_plasma(False)
    time.sleep(25)
T0=time.time()
def stamp(t): print(f"######## [{int(time.time()-T0)}s] {t}", flush=True)
def windows(name):
    """Windows whose title has that text, from KRunner's list, and a mouse move so that the screen does not turn off."""
    qmp("input-send-event", events=[{"type": "abs", "data": {"axis": "x", "value": random.randint(20000, 21000)}}, {"type": "abs", "data": {"axis": "y", "value": 32000}}])
    return user(f"busctl --user call org.kde.KWin /WindowsRunner org.kde.krunner1 Match s '{name}'", quiet=True)
def wait_window(rx, limit):
    t=time.time()
    while time.time()-t<limit:
        w=windows(rx)
        if rx.lower() in w.lower(): print(f"OK window {rx} after {int(time.time()-t)}s: {w.strip()}"); return True
        time.sleep(4)
    print(f"FAIL no window {rx}: {w}"); return False
def close_window(rx):
    user("""cat > /tmp/w2.js <<'X'
for (const w of workspace.windowList()) if (/%s/.test(w.caption)) w.closeWindow();
X
n=$(busctl --user call org.kde.KWin /Scripting org.kde.kwin.Scripting loadScript s /tmp/w2.js | cut -d' ' -f2); busctl --user call org.kde.KWin /Scripting/Script$n org.kde.kwin.Script run >/dev/null; sleep .5; busctl --user call org.kde.KWin /Scripting org.kde.kwin.Scripting unloadScript s /tmp/w2.js >/dev/null""" % rx, quiet=True); time.sleep(3)
def dolphin(*names):
    """One folder for each file, so that the text is easy to find."""
    user("pkill dolphin; sleep 1; rm -rf ~/f; mkdir ~/f; " + "; ".join(f"cp ~/Downloads/{n} ~/f/" for n in names) + "; systemd-run --user --collect dolphin --new-window ~/f; sleep 7", quiet=True)
def double(name):
    dolphin(name); stem=re.sub(r"\W","",name)
    for _ in range(3):
        f=[w for w in words() if re.sub(r"\W","",w[0]).lower()==stem.lower()]
        if f: click(f[0][1], f[0][2]-45, n=2); print("double click", f[0]); return True
        time.sleep(3)
    print("FAIL not found", name, [w[0] for w in words()]); shot("no-"+name,0); return False
def log(n=40): user(f"tail -n {n} ~/.local/state/medleyos/open.log")
def lst(): return user("medleyos-open list --machine; ls ~/.local/share/applications")


def guard(f):
    try: f()
    except Exception as e: print("FAIL exception", repr(e))
AV="medleyos-antivirus"
def prepare_session():
    user("pkill -f medleyos-welcome; kwriteconfig6 --file kscreenlockerrc --group Daemon --key Autolock false; systemctl --user mask --runtime --now plasma-powerdevil.service; systemd-run --user --collect systemd-inhibit --what=idle:sleep sleep infinity", quiet=True)
hello()
sh("getenforce; findmnt -no FSTYPE /var; ls -la /var/home; systemctl is-enabled clamav-freshclam.service medleyos-protection-copy.timer; ls -la /var/lib/clamav; rpm -qa 'clam*'")
# As Fedora's installer leaves it: /var/home is a subvolume.
sh("rmdir /var/home && btrfs subvolume create /var/home && restorecon -v /var/home; ls -di /var/home")
sh("""touch /etc/plasma-setup-done; useradd -m -u 1000 -G wheel t; echo t:t | chpasswd
for d in sddm.conf.d plasmalogin.conf.d; do mkdir -p /etc/$d; printf '[Autologin]\\nUser=t\\nSession=plasma\\nRelogin=false\\n' > /etc/$d/zz.conf; done; cp /etc/plasmalogin.conf.d/zz.conf /etc/plasmalogin.conf""")
sh("systemd-run --unit=bot flatpak install --system -y --noninteractive flathub com.usebottles.bottles; true")
for _ in range(100):
    if "inactive" in sh("systemctl is-active bot", quiet=True): break
    time.sleep(8)
sh("systemd-run --on-active=2 systemctl reboot"); hello(); time.sleep(15); wait_plasma(); prepare_session()

def page(name, wait=7):
    user("pkill systemsettings; sleep 1; systemd-run --user --collect systemsettings kcm_medleyos_protection", quiet=True); shot(name, wait)

BB="/home/t/.var/app/com.usebottles.bottles/data/bottles"
def bottles():
    for _ in range(80):
        if "inactive" in sh("systemctl is-active bot", quiet=True): break
        time.sleep(8)
def result(what, launch):
    stamp(what); user("echo x > ~/secret.txt; getent passwd t; mkdir -p ~/Documents; echo original > ~/Documents/letter.txt; systemd-run --user --collect -p KillMode=process "+launch, quiet=True)
    wait_window("RESULT", 700); close_window("RESULT"); time.sleep(8); user("cat ~/Documents/letter.txt; echo; tail -n 3 ~/.local/state/medleyos/open.log")
def ids(): return re.findall(r"app=(windows-[^|]*)\|", user("medleyos-open list --machine; medleyos-protection status --machine | grep -E 'isolated|program'; ls -a %s/bottles; du -sh %s/bottles/*" % (BB,BB)))
RUN="gio launch $HOME/.local/share/applications/medleyos-%s-0.desktop"
def programs():
    bottles(); user("mkdir -p ~/Downloads; cp /usr/share/t/* ~/Downloads/; medleyos-protection isolate on")
    stamp("installer"); user("systemd-run --user --collect -p KillMode=process medleyos-open ~/Downloads/installer.exe", quiet=True)
    for _ in range(80):
        time.sleep(8); windows("x")
        if "app=windows" in user("medleyos-open list --machine", quiet=True): break
    time.sleep(15); one=ids()[0]
    result("isolated program", RUN % one)
    stamp("take it out"); user("sync; df -m /var | tail -1; time medleyos-protection isolate-app %s off; sync; df -m /var | tail -1; head -40 %s/bottles/MedleyOS-*/bottle.yml | grep -E '^(Name|Path)'" % (one,BB)); ids()
    result("free program: documents", RUN % one)
    result("isolated file: cannot write in the other bottle", "medleyos-open $HOME/Downloads/probe.exe")
    user("ls %s/bottles/MedleyOS-*/drive_c %s/runners; ls %s/bottles/MedleyOS/drive_c" % (BB,BB,BB))
    user("medleyos-protection isolate-app %s on" % one); result("isolated again", RUN % one)
    user("medleyos-protection isolate-app %s off" % one)
    stamp("installed again"); user("systemd-run --user --collect -p KillMode=process medleyos-open ~/Downloads/installer.exe; sleep 45", quiet=True); ids()
    stamp("remove the free one"); user("timeout 100 medleyos-open remove %s" % one); ids(); page("page-list")
def seven():
    stamp("7-Zip"); user("ls -l ~/Downloads/7z.exe; systemd-run --user --collect -p KillMode=process medleyos-open ~/Downloads/7z.exe", quiet=False)
    wait_window("7-Zip", 90); time.sleep(3); print(click_word("Install")); time.sleep(12); user("pkill systemsettings"); shot("7z", 1); key("ret"); time.sleep(15)
    app=[i for i in ids() if "7-zip" in i]; print(app)
    if not app: return
    user("time medleyos-protection isolate-app %s off; echo hola > ~/Documents/a.txt; systemd-run --user --collect -p KillMode=process medleyos-open run %s 0" % (app[0],app[0])); time.sleep(20); shot("7z-free", 2); page("page-7z"); close_window("7-Zip"); time.sleep(8)
def home_scan(name):
    user("systemd-run --user --unit=hs --collect -p Nice=19 -p CPUSchedulingPolicy=idle -p IOSchedulingClass=idle sh -c 'date +%s > ~/hs; medleyos-antivirus scan-home >> ~/hs 2>&1; echo rc $? >> ~/hs; date +%s >> ~/hs'", quiet=True)
    for _ in range(110):
        time.sleep(8); windows("x")
        if "rc " in user("tail -2 ~/hs", quiet=True): break
    user("grep -v progress ~/hs; tail -1 ~/hs; "+AV+" status --machine | grep -E 'scann|engine|ready|found'"); shot("hs-"+name, 1)
def scans():
    stamp("clamscan home"); user(AV+" enable; "+AV+" status; find ~ -type f | wc -l; du -sh ~"); home_scan("clamscan")
    stamp("clamd home"); user(AV+" engine clamd; sleep 25; "+AV+" status --machine | grep ready"); home_scan("clamd")
    stamp("clamd that ends"); user("systemd-run --user --unit=hs2 sh -c '"+AV+" scan-home > ~/hs2 2>&1; echo rc $? >> ~/hs2'; sleep 12; "+AV+" engine clamscan; sleep 15; tail -4 ~/hs2 | cut -c1-300")

def probe():
    stamp("facts"); sh("python3 -c 'import yaml; print(yaml.__version__)'; flatpak info --show-permissions com.usebottles.bottles; flatpak info com.usebottles.bottles | grep Version")
    D="$(flatpak info --show-location com.usebottles.bottles)/files/share/bottles/bottles"
    sh("grep -rn 'def create_desktop_entry' -A75 "+D+" | cut -c1-260 | sed 's/.*bottles.bottles.//'")
    sh("grep -n 'def get_programs' -A190 "+D+"/backend/managers/manager.py")
    user("mkdir -p ~/Downloads; cp /usr/share/t/* ~/Downloads/; medleyos-protection isolate on")
    stamp("putty"); user("systemd-run --user --collect -p KillMode=process medleyos-open ~/Downloads/putty.msi", quiet=True)
    for _ in range(80):
        time.sleep(8); windows("x")
        if "app=windows" in user("medleyos-open list --machine", quiet=True): break
    time.sleep(60); shot("putty",1); user("tail -20 ~/.local/state/medleyos/open.log; cat ~/.local/share/medleyos/apps/*.json; medleyos-protection status --machine | head -8"); close_window("PuTTY")
    user("grep -n -A14 -i 'CurrentVersion.*Uninstall' "+BB+"/bottles/MedleyOS/system.reg | cut -c1-200 | head -60")
    stamp("own bottle"); C="flatpak run --command=bottles-cli com.usebottles.bottles "
    user("time "+C+"new --bottle-name 'Mis cosas' --environment application 2>&1 | tail -5; ls -a "+BB+"/bottles")
    user("timeout 200 flatpak run --filesystem=$HOME/Downloads --command=bottles-cli com.usebottles.bottles run -b 'Mis cosas' -e $HOME/Downloads/npp.exe -- /S 2>&1 | tail -5; sleep 20; pkill -f wineserver")
    user(C+"--json programs -b 'Mis cosas' 2>/dev/null; "+C+"--json programs -b MedleyOS 2>/dev/null; find "+BB+"/bottles/*/drive_c -name '*.lnk'")
    user(C+"add -b 'Mis cosas' -n 'Mi bloc de notas con un nombre bastante largo' -p '"+BB+"/bottles/Mis-cosas/drive_c/Program Files/Notepad++/notepad++.exe' 2>&1 | tail -3; cat "+BB+"/bottles/Mis-cosas/bottle.yml; ls -la ~/.local/share/applications")
for f in (probe,): guard(f)
stamp("end")
