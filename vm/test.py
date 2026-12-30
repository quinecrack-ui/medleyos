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
def wait_plasma():
    for _ in range(60):
        if "org.kde.plasmashell" in user("busctl --user list | grep plasmashell", quiet=True): break
        time.sleep(3)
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
login(); wait_plasma(); prepare_session()

def page(name, wait=7):
    user("pkill systemsettings; sleep 1; systemd-run --user --collect systemsettings kcm_medleyos_protection", quiet=True); shot(name, wait)
def off():
    stamp("everything off"); user(f"{AV} status --machine; medleyos-protection status --machine; systemctl --user list-unit-files 'medleyos-antivirus*'; systemctl --user list-timers --all | grep medley; pgrep -a clam"); page("page-off")
def antivirus():
    stamp("antivirus on"); user("pkill systemsettings; time " + AV + " enable; " + AV + " status --machine; ls -l ~/.local/share/kio/servicemenus; systemctl --user list-timers --all | grep medley")
    user(r"""mkdir -p ~/Downloads ~/clean; echo hello > ~/clean/a.txt; printf '%s%s' 'X5O!P%@AP[4\PZX54(P^)7CC)7}$EICAR' '-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*' > ~/Downloads/eicar.com""")
    stamp("right click"); dolphin("eicar.com")
    f=[w for w in words() if "eicar" in w[0].lower() and w[2] > 150]; print(f)
    if f: click(f[0][1], f[0][2]-45, button="right"); shot("menu", 2); print("clicked", click_word("(?i)viruses\\.?"))
    shot("scanning", 3); shot("scanned", 12); user(AV+" status --machine")
    user("I=$(%s status --machine | grep -m1 ^found= | sed 's/found=//;s/|.*//'); %s quarantine $I; ls -la ~/f ~/.local/share/medleyos/antivirus/quarantine; %s status --machine | grep found; time %s scan ~/clean" % (AV,AV,AV,AV)); shot("clean", 1)
def clamd(first=True):
    stamp("clamd"); 
    if first: page("page-on"); print(click_word(r"\(clamd\).*")); shot("page-clamd", 2)
    else: user(AV+" status --machine; uptime")
    for n in range(80):
        if "ready=yes" in user(AV+" status --machine", quiet=True): print("READY after", n*3); break
        time.sleep(3)
    user(AV+" status --machine; systemctl --user status medleyos-antivirus-clamd.service --no-pager | head -20; ls -lZ $XDG_RUNTIME_DIR/medleyos-clamd.socket; time "+AV+" scan ~/clean; rm -rf ~/v; mkdir ~/v; cp ~/Downloads/eicar.com ~/v/other.com; "+AV+" scan ~/v; "+AV+" status --machine | grep found; journalctl --user -u medleyos-antivirus-clamd --no-pager | grep -vi 'limit\\|support' | tail; ps -o pid,ni,cls,rss,args -C clamd")
    if first:
        user(AV+" update; sleep 25; "+AV+" status --machine | grep ready; journalctl --user -u medleyos-antivirus-clamd --no-pager | grep -vi 'limit\\|support' | tail -5"); shot("page-ready", 3)
def probe(what, where="Downloads"):
    stamp("probe: "+what); user("echo original > ~/Documents/letter.txt; echo x > ~/secret.txt; echo near > ~/%s/near.txt; rm -f ~/.bashrc_virus ~/Windows/saved.txt; cp /usr/share/t/probe.exe ~/%s/; systemd-run --user --collect -p KillMode=process medleyos-open ~/%s/probe.exe" % (where, where, where), quiet=True)
    wait_window("RESULT", 700); shot("probe", 1); close_window("RESULT"); time.sleep(8)
    user("cat ~/Documents/letter.txt; ls -la ~/Windows ~/.bashrc_virus; cat ~/%s/near.txt; tail -n 5 ~/.local/state/medleyos/open.log" % where)
def windows_programs():
    stamp("Bottles")
    for _ in range(80):
        if "inactive" in sh("systemctl is-active bot", quiet=True): break
        time.sleep(8)
    user("mkdir -p ~/Documents ~/Downloads"); probe("not isolated"); probe("not isolated, in the home folder", ".")
    user("medleyos-protection isolate on; medleyos-protection status"); probe("isolated"); probe("isolated, in the home folder", ".")
    stamp("installer, isolated"); user("cp /usr/share/t/installer.exe ~/Downloads/; systemd-run --user --collect -p KillMode=process medleyos-open ~/Downloads/installer.exe; sleep 40; medleyos-open list --machine; ls ~/.local/share/applications", quiet=False); shot("installed", 1)
    user("systemd-run --user --collect -p KillMode=process gio launch ~/.local/share/applications/medleyos-windows-ejemplo*.desktop", quiet=True); wait_window("RESULT", 120); close_window("RESULT"); time.sleep(6)
    user("medleyos-protection isolate off"); probe("isolation off again"); user("medleyos-protection isolate on")
def copies():
    stamp("copies"); sh("medleyos-protection copies on; medleyos-protection copies set 12 9 4; systemctl list-timers --all | grep medley; ls -la /var/home/.medleyos-copies")
    user("medleyos-protection status --machine; C=$(ls /var/home/.medleyos-copies | head -1); cat \"/var/home/.medleyos-copies/$C/t/Documents/letter.txt\"; rm -rf \"/var/home/.medleyos-copies/$C\" 2>&1 | head -2; echo x > \"/var/home/.medleyos-copies/$C/t/Documents/letter.txt\"")
    page("page-all"); user("pkill systemsettings; systemd-run --user --collect medleyos-welcome", quiet=True); shot("welcome", 6); user("pkill -f medleyos-welcome", quiet=True)
def reboot():
    stamp("reboot"); As.sendall(json.dumps("systemctl --no-block reboot").encode()+b"\n"); hello(); time.sleep(5); wait_plasma(); prepare_session()
    user("uptime; systemd-analyze --user | head -2; medleyos-protection status --machine; systemctl --user list-timers --all | grep medley; systemctl list-timers --all | grep medley; pgrep -a clam")
    clamd(False)
    stamp("scheduled scan"); user("touch ~/clean/new; cp ~/Downloads/eicar.com ~/clean/new.com; systemctl --user start --no-block medleyos-antivirus-scan.service")
    for _ in range(90):
        time.sleep(10); windows("x")
        if "inactive" in user("systemctl --user is-active medleyos-antivirus-scan.service", quiet=True): break
    user("uptime; "+AV+" status --machine; systemctl --user status medleyos-antivirus-scan.service --no-pager | tail -8"); shot("scheduled", 1)
    stamp("back to clamscan, and off"); user(AV+" engine clamscan; sleep 3; pgrep -a clam; systemctl --user is-enabled medleyos-antivirus-clamd.service; time "+AV+" scan ~/clean; "+AV+" disable; ls ~/.local/share/kio/servicemenus ~/.config/systemd/user ~/.local/share/medleyos/antivirus; systemctl --user list-timers --all | grep medley")
    sh("medleyos-protection copies off; ls -a /var/home; systemctl is-enabled medleyos-protection-copy.timer; medleyos-protection status")
for f in (off, antivirus, clamd, windows_programs, copies, reboot): guard(f)
stamp("end"); sh("journalctl -b --no-pager | grep -iE 'dumped core|denied.*(clam|medley)' | tail; free -m")
