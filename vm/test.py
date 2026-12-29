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

hello()
sh("getenforce; flatpak remotes; cat /etc/xdg/kde-mimeapps.list")
sh("""touch /etc/plasma-setup-done; useradd -m -u 1000 -G wheel t; echo t:t | chpasswd; loginctl enable-linger t
for d in sddm.conf.d plasmalogin.conf.d; do mkdir -p /etc/$d; printf '[Autologin]\\nUser=t\\nSession=plasma\\nRelogin=false\\n' > /etc/$d/zz.conf; done; cp /etc/plasmalogin.conf.d/zz.conf /etc/plasmalogin.conf""")
sh("systemd-run --unit=bot flatpak install --system -y --noninteractive flathub com.usebottles.bottles; true")
login(); wait_plasma()
user("pkill -f medleyos-welcome; mkdir -p ~/Downloads; cp /usr/share/t/* ~/Downloads/; for f in ~/Downloads/*; do echo $f $(kmimetypefinder6 $f 2>/dev/null || xdg-mime query filetype $f); done; kwriteconfig6 --file kscreenlockerrc --group Daemon --key Autolock false; kwriteconfig6 --file powerdevilrc --group AC --group Display --key TurnOffDisplayWhenIdle false; busctl --user call org.kde.screensaver /ScreenSaver org.kde.screensaver configure; systemctl --user mask --runtime --now plasma-powerdevil.service; systemd-run --user --collect systemd-inhibit --what=idle:sleep sleep infinity")
def guard(f):
    try: f()
    except Exception as e: print("FAIL exception", repr(e))

def files():
    stamp("AppImage"); double("image.AppImage"); wait_window("APPIMAGE", 30); shot("appimage", 1); close_window("APPIMAGE")
    stamp("damaged"); double("broken.deb"); shot("damaged", 4)
def settings():
    for p in ("apps","windows","android","games","wallpaper"):
        user(f"systemd-run --user --collect systemsettings kcm_medleyos_{p}; sleep 6", quiet=True); shot("settings-"+p, 1); user("pkill systemsettings; sleep 1", quiet=True)
def deb():
    stamp("deb"); double("debian.deb"); shot("deb-progress", 10); wait_window("Ejemplo DEB", 420); shot("deb", 2); log(12); close_window("Ejemplo DEB"); time.sleep(6)
    user("podman ps -a --format '{{.Names}} {{.Status}}'"); lst(); user("cat ~/.local/share/applications/medleyos-deb*")
    stamp("deb again: opens at once"); double("debian.deb"); wait_window("Ejemplo DEB", 40); close_window("Ejemplo DEB")
def rpm():
    stamp("rpm"); double("fedora.rpm"); wait_window("Ejemplo RPM", 420); shot("rpm", 2); log(12); close_window("Ejemplo RPM"); time.sleep(6)
    user("podman ps -a --format '{{.Names}} {{.Status}}'"); lst()
def win():
    stamp("Bottles"); 
    for _ in range(60):
        if "active" not in sh("systemctl is-active bot", quiet=True).replace("inactive",""): break
        time.sleep(10)
    sh("journalctl -u bot --no-pager | tail -5; flatpak list --app")
    stamp("portable"); double("portable.exe"); shot("bottle-progress", 20); wait_window("PORTABLE", 600); shot("portable", 2); log(15); close_window("PORTABLE"); time.sleep(8); lst()
    stamp("portable again"); double("portable.exe"); wait_window("PORTABLE", 90); close_window("PORTABLE"); time.sleep(8)
    stamp("installer"); double("installer.exe"); wait_window("Ejemplo NSIS", 90); shot("nsis", 2); key("ret"); time.sleep(3); shot("nsis2", 2); time.sleep(12); shot("nsis3", 1); lst(); user("cat ~/.local/share/applications/medleyos-windows*; cat ~/.local/share/medleyos/apps/windows*"); log(15)
    user("systemd-run --user --collect gio launch ~/.local/share/applications/medleyos-windows-ejemplo-nsis*.desktop; sleep 1", quiet=True); wait_window("INSTALLED", 90); shot("installed", 1); close_window("INSTALLED"); time.sleep(8)
    stamp("msi"); double("package.msi"); wait_window("FROMMSI", 150); shot("msi", 1); user("ps -eo args | grep -iE 'msi|\\.exe' | head; busctl --user call org.kde.KWin /WindowsRunner org.kde.krunner1 Match s 'e' | cut -c1-300"); close_window("FROMMSI"); time.sleep(8); lst(); log(15)
    stamp("uninstall windows"); user("for i in $(medleyos-open list --machine | grep -o '^app=windows-[^|]*' | cut -d= -f2); do timeout 100 medleyos-open remove $i; done; ls ~/.var/app/com.usebottles.bottles/data/bottles/bottles/MedleyOS/drive_c/Program*; pgrep -a wine; medleyos-open clean windows; medleyos-open list --machine")
    stamp("false document"); double("invoice.pdf.exe"); shot("false-document", 5); key("esc")
def android_facts(name):
    for _ in range(40):
        time.sleep(5); windows("x")
        if "1" in sh("waydroid shell -- getprop sys.boot_completed", quiet=True).split("[rc")[0]: break
    time.sleep(40)
    sh("""medleyos-android status --machine; waydroid status
waydroid shell -- sh -c 'getprop ro.build.fingerprint; getprop ro.build.date; pm list packages -3; echo -- GOOGLE; pm list packages | grep -iE "google|vending"; echo -- UPDATED; pm list packages -f | grep -E "/data/app" ; echo -- DATA; cat /data/data/org.medleyos.ejemplo/files/note; ls -d /data/data/com.google* /data/data/com.android.vending; echo -- ACCOUNTS; dumpsys account | head -8; echo -- PROC; ps -A | grep -iE "gms|vending" | head; echo -- CRASH; logcat -d -b crash | grep -E "FATAL|Process:|Exception" | sort | uniq -c | sort -rn | head -12'""")
    user("timeout 60 waydroid app launch org.medleyos.ejemplo", quiet=True); wait_window("Ejemplo", 40); shot("google-"+name, 12)
def google():
    stamp("google: before"); sh("waydroid shell -- sh -c 'mkdir -p /data/data/org.medleyos.ejemplo/files; echo KEPT > /data/data/org.medleyos.ejemplo/files/note'"); android_facts("before")
    for what, option in (("on", "--google "), ("off", "")):
        stamp("google "+what); sh("rm -f /tmp/and.log; echo 't ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/t", quiet=True); user("systemd-run --user --collect sh -c 'sudo medleyos-android setup %s--machine > /tmp/and.log 2>&1; echo rc $? >> /tmp/and.log'" % option, quiet=True)
        for _ in range(110):
            time.sleep(8); windows("x")
            if "rc " in sh("tail -1 /tmp/and.log", quiet=True).split("[rc")[0]: break
        sh("grep waydroid /proc/self/mountinfo; grep -v progress /tmp/and.log | tail; tail -1 /tmp/and.log")
        user("cp ~/Downloads/android.apk ~/f/; systemd-run --user --collect waydroid app launch org.medleyos.ejemplo; sleep 30", quiet=True); shot("after-"+what, 1)
        sh("tail -25 /var/lib/waydroid/waydroid.log; journalctl -u waydroid-container --no-pager | tail -8; waydroid status")
        android_facts(what)
        if what != "off":
            user("timeout 60 waydroid app launch com.android.vending", quiet=True); shot("play-"+what, 45); close_window("Play Store")
def cause(what):
    sh("waydroid shell -- sh -c 'getprop sys.boot_completed; logcat -d -b crash,system,main | grep -A14 -E \"FATAL EXCEPTION IN SYSTEM|WATCHDOG|Failure starting system|System zygote died\" | head -60; ls /data/app/*; cat /data/data/org.medleyos.ejemplo/files/note'")
D="/home/t/.local/share/waydroid/data"
def remedy(what, cmd):
    stamp(what); sh("systemctl stop waydroid-container; pkill -USR1 -f 'waydroid (app launch|session start)'; sleep 3; for i in 1 2 3; do umount -l /var/lib/waydroid/rootfs; done; cd %s; %s; ls app/*" % (D, cmd))
    user("systemd-run --user --collect waydroid app launch org.medleyos.ejemplo; sleep 30", quiet=True); android_facts(what); cause(what)
def droid():
    stamp("apk"); double("android.apk"); shot("apk-progress", 25); 
    for _ in range(80):
        time.sleep(8)
        windows("x")
        if "android-" in user("medleyos-open list --machine", quiet=True): break
    wait_window("Ejemplo", 60); shot("apk", 15); log(20); lst(); user("cat ~/.local/share/applications/waydroid.org.medleyos*")
    google(); cause("off")
    remedy("without the updated apps", "rm -rf app/*/com.google.* app/*/com.android.vending*")
    remedy("without their data", "rm -rf data/com.google.* data/com.android.vending user_de/0/com.google.* user_de/0/com.android.vending")
    user("timeout 90 medleyos-open remove $(medleyos-open list --machine | grep -o 'android-[^|]*'); medleyos-open list --machine; ls ~/.local/share/applications")
def linux_remove():
    stamp("uninstall linux"); user("for i in $(medleyos-open list --machine | grep -oE '^app=(deb|rpm)-[^|]*' | cut -d= -f2); do timeout 50 medleyos-open remove $i; done; medleyos-open clean ubuntu; medleyos-open clean fedora; medleyos-open list --machine; podman ps -a; ls ~/.local/share/applications")
def menu():
    stamp("menus"); dolphin("fedora.rpm"); f=[w for w in words() if "fedora.rpm" in w[0]]
    if f: click(f[0][1], f[0][2]-45, button="right"); shot("menu-rpm", 2); key("esc"); key("esc")
    dolphin("portable.exe"); f=[w for w in words() if "portable.exe" in w[0]]
    if f: click(f[0][1], f[0][2]-45, button="right"); time.sleep(1); click_word("With", 0); shot("menu-exe", 1); key("esc"); key("esc")
def nsis():
    for f, w in (("portable.exe", "PORTABLE"), ("installer.exe", "Ejemplo NSIS")):
        stamp(f); double(f)
        for n in range(4):
            if wait_window(w, 200): break
            user("ps -eo pid,etimes,stat,wchan:20,args | grep -iE 'wine|bottles|medleyos-open|flatpak|exe' | cut -c1-200; tail -n 60 ~/.local/state/medleyos/open.log | grep -v lsteam; du -sh ~/.var/app/com.usebottles.bottles")
        shot("w-"+f[:4], 1)
        if f == "portable.exe": close_window(w); time.sleep(10)
    key("ret"); time.sleep(20); lst()
    user("systemd-run --user --collect -p KillMode=process gio launch ~/.local/share/applications/medleyos-windows-ejemplo-nsis*.desktop; sleep 1", quiet=True); wait_window("INSTALLED", 90); shot("installed", 1); close_window("INSTALLED"); time.sleep(8); log(8)
def active(unit, u=""): return (user if u else sh)("systemctl %s is-active %s" % (u, unit), quiet=True).strip().startswith("activ")
def layer():
    stamp("rpm on the system"); user("systemd-run --user --collect --unit=lay medleyos-open system /home/t/Downloads/layer.rpm; sleep 5", quiet=True)
    click(762, 484); time.sleep(6); click(640, 402); key("t"); time.sleep(1); shot("typed", 1); key("ret")
    for _ in range(150):
        time.sleep(5); windows("x"); sh("rpm-ostree status --json | grep capa", quiet=True)
        if not active("lay", "--user"): break
    stamp("rpm ended"); log(12); shot("layered", 1)
    sh("journalctl -u rpm-ostreed --no-pager -o short-monotonic | grep -v 'syncfs\\|status' | tail -60; journalctl --list-boots | tail -3")
    sh("T=$(journalctl -u rpm-ostreed --no-pager -o short-unix | grep -m1 -E 'Stopping|exited|Deactiv' | cut -d. -f1); journalctl --no-pager --since @$((T-12)) --until @$((T+3)) | grep -v 'syncfs' | tail -60")
    sh("rpm-ostree status; free -m; cat /etc/rpm-ostreed.conf; systemctl cat rpm-ostreed")
    user("medleyos-open list --machine; medleyos-update status --machine; timeout 100 medleyos-update check --machine")
for f in ((droid,) if os.environ.get("GROUP") == "android" else (nsis, layer)): guard(f)
stamp("end"); sh("journalctl -b --no-pager | grep -iE 'dumped core|denied' | tail; journalctl --user -M t@ -b --no-pager | grep -i medleyos-open | tail -20; df -h /var")
