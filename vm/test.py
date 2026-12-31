import os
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
U, UID = "t", 1000
ENV = "XDG_RUNTIME_DIR=/run/user/%d DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/%d/bus WAYLAND_DISPLAY=wayland-0 XDG_CURRENT_DESKTOP=KDE"
def user(c, **k):
    b = base64.b64encode(c.encode()).decode()
    print("user:", c[:200])
    return sh(f"cd /; echo {b} | base64 -d > /tmp/c.sh; runuser -u {U} -- env HOME=/home/{U} {ENV % (UID, UID)} bash /tmp/c.sh", **k)
def ev(js):
    return user(f"busctl --user call org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell evaluateScript s '{js}'")
def screen():
    qmp("screendump", filename="/tmp/x.ppm"); time.sleep(1)
    return Image.open("/tmp/x.ppm").convert("RGB")
def shot(name, wait=6, box=None, scale=1):
    time.sleep(wait); i = screen()
    if box: i = i.crop([int(v) for v in box])
    print(f"SHOT {name} size={i.size}")
    b = io.BytesIO(); i.resize((int(i.width*scale), int(i.height*scale)), 3).save(b, "JPEG", quality=80)
    d = base64.b64encode(b.getvalue()).decode()
    for n in range(0, len(d), 3000): print(f"IMG {name} {d[n:n+3000]}")
def move(x, y):
    w, h = screen().size
    qmp("input-send-event", events=[{"type": "abs", "data": {"axis": a, "value": int(v * 32767 / m)}} for a, v, m in (("x", x, w), ("y", y, h))])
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



T0 = time.time()
def stamp(t): print(f"######## [{int(time.time()-T0)}s] {t}", flush=True)
def wait_plasma():
    for _ in range(60):
        if "org.kde.plasmashell" in user("busctl --user list | grep plasmashell", quiet=True): break
        time.sleep(3)
    time.sleep(25); user("pkill -f medleyos-welcome", quiet=True)
def reboot():
    sh("sync"); As.sendall(json.dumps("systemctl reboot").encode() + b"\n"); hello(); wait_plasma()
def menu_click(): click(747, 1049); time.sleep(4)
def windows(name): return user(f"busctl --user call org.kde.KWin /WindowsRunner org.kde.krunner1 Match s '{name}'", quiet=True)
def close(rx):
    user("""cat > /tmp/w2.js <<'X'
for (const w of workspace.windowList()) if (w.normalWindow && /%s/i.test(w.caption + w.resourceClass)) w.closeWindow();
X
n=$(busctl --user call org.kde.KWin /Scripting org.kde.kwin.Scripting loadScript s /tmp/w2.js | cut -d' ' -f2); busctl --user call org.kde.KWin /Scripting/Script$n org.kde.kwin.Script run >/dev/null; sleep .5; busctl --user call org.kde.KWin /Scripting org.kde.kwin.Scripting unloadScript s /tmp/w2.js >/dev/null; rm -f /tmp/w2.js""" % rx, quiet=True); time.sleep(3)
def start(c, wait=8): user(f"systemd-run --user --collect {c}"); time.sleep(wait)
def status(): user("medleyos-appearance status --machine; for k in library theme ButtonsOnLeft ButtonsOnRight; do kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key $k; done; kreadconfig6 --file kdeglobals --group Icons --key Theme")
def errors():
    sh(f"journalctl -b --no-pager _UID={UID} | grep -iE 'org.medleyos|taskmanager|kdecoration|breeze.*(fail|error)|medleyos.*(error|fail)|TypeError|ReferenceError|is not (installed|a type)|Cannot (load|assign)' | cut -c1-300 | sort | uniq -c | sort -rn | head -40; coredumpctl --no-pager list 2>/dev/null | tail -8; systemctl --failed --no-legend")
def use(name, uid):
    global U, UID
    U, UID = name, uid
    sh(f"""for d in sddm.conf.d plasmalogin.conf.d; do mkdir -p /etc/$d; printf '[Autologin]\\nUser={name}\\nSession=plasma\\nRelogin=false\\n' > /etc/$d/zz.conf; done; cp /etc/plasmalogin.conf.d/zz.conf /etc/plasmalogin.conf""", quiet=True)
def app(id, name, cat, icon, cls=""):
    user(f"""mkdir -p ~/.local/share/applications; printf '[Desktop Entry]\\nType=Application\\nName={name}\\nExec=konsole\\nIcon={icon}\\nCategories={cat};\\nStartupWMClass={cls}\\n' > ~/.local/share/applications/{id}.desktop""", quiet=True)
def apps():
    app("medleyos-windows-notepad-1a2b-0", "Notepad Prueba", "X-MedleyOS-Windows", "accessories-text-editor", "notepad++.exe")
    app("medleyos-windows-sietezip-1a2b-0", "Siete Zip", "X-MedleyOS-Windows", "package-x-generic")
    app("waydroid.org.fdroid.fdroid", "F-Droid Prueba", "X-WayDroid-App", "system-software-install", "waydroid.org.fdroid.fdroid")
def menu_tests(p):
    menu_click(); shot(p + "menu-clic", 2); key("esc"); time.sleep(2)
    key("meta_l"); shot(p + "menu-meta", 4)
    for k in "konsole": key(k); time.sleep(.15)
    shot(p + "menu-busqueda", 4); key("ret"); time.sleep(8)
    w = windows("Konsole"); print("OK search opened konsole" if "onsole" in w else "FAIL search did not open konsole", w[:300])


sh(r"""cat > /tmp/go.sh <<'X'
# go.sh PIPE PROGRAM ARGUMENTS: what windows.py does in the sandbox of Bottles
export WINEPREFIX=/home/t/p WINEDEBUG=fixme-all WINEDLLOVERRIDES=mscoree,mshtml= PATH=/usr/share/t/wine/bin:$PATH
rm -f $1; mkfifo $1; python3 -I /usr/lib/medleyos/bridge/x11.py $1 >>$1.log 2>&1 &
p=$1; a=$2; shift 2; [[ $a != /* ]] || a="Z:${a//\//\\}"; wine "$(find /usr/lib/medleyos /usr/share/medleyos -name medleyos-bridge.exe | head -1)" $p "$a" "$@" >>$p.log 2>&1; echo "ended $?" >>$p.log
X
cat > /tmp/see.sh <<'X'
xprop -root _NET_WORKAREA
for w in $(xwininfo -root -tree | grep -oE '^ +0x[0-9a-f]+'); do i=$(xwininfo -id $w); grep -q IsViewable <<<"$i" || continue; echo "$(grep -oE 'geometry.*' <<<"$i") $(xprop -id $w WM_CLASS _NET_WM_NAME _NET_WM_WINDOW_TYPE _NET_WM_STATE | grep -v 'not found' | sed 's/.*= //' | tr '\n' ' ')"; done
X
""", quiet=True)
P = "$(find /usr/lib/medleyos /usr/share/medleyos -name test-%s.exe | head -1)"
def go(pipe, program, *a): user(f"systemd-run --user --collect bash /tmp/go.sh /tmp/{pipe} \"{program}\" {' '.join(a)}")
def see(): user("export $(systemctl --user show-environment | grep -E '^(DISPLAY|XAUTHORITY)='); bash /tmp/see.sh")
def col(what):
    i = screen(); print("COLOR", what, ["%02x%02x%02x" % i.getpixel(p) for p in ((300, 300), (960, 560), (1500, 800))], flush=True)
def wallpaper(name, *a):
    col("before"); go("w" + name, P % "wallpaper", *a, "40")
    for n in range(6): time.sleep(2); col(f"{name} {n}")
    for n, p in enumerate(((500, 400), (960, 600), (1400, 700))): click(*p); time.sleep(1.5); col(f"{name} after click {n}")
    click(700, 500, button="right"); time.sleep(2); shot(name + "-menu", 0, None, .5); key("esc"); time.sleep(1); col(f"{name} after menu"); see()
    start("konsole", 5); shot(name + "-window", 0, None, .5); close("konsole"); time.sleep(12); col("after " + name); sh(f"cat /tmp/w{name}.log | tail")

hello()
sh("mkdir -p /home; touch /etc/plasma-setup-done; useradd -m -u 1000 t; echo t:t | chpasswd; rpm -q plasma-workspace kwin; grep ^VERSION= /etc/os-release; find / -xdev -name 'test-bar.exe' -not -path '/sysroot/*'")
use("t", 1000); reboot()
stamp("start"); shot("00", 1, None, .5)
user("export WINEPREFIX=/home/t/p WINEDLLOVERRIDES=mscoree,mshtml= PATH=/usr/share/t/wine/bin:$PATH; wine --version; timeout 100 wine wineboot -i 2>&1 | tail -3")
stamp("wallpaper"); wallpaper("script")
stamp("wallpaper without the KWin script")
user("kwriteconfig6 --file kwinrc --group Plugins --key medleyos-bridgeEnabled false; busctl --user call org.kde.KWin /KWin org.kde.KWin reconfigure; sleep 3; busctl --user call org.kde.KWin /Scripting org.kde.kwin.Scripting isScriptLoaded s medleyos-bridge")
wallpaper("noscript")
user("kwriteconfig6 --file kwinrc --group Plugins --key medleyos-bridgeEnabled --delete; busctl --user call org.kde.KWin /KWin org.kde.KWin reconfigure; sleep 3; busctl --user call org.kde.KWin /Scripting org.kde.kwin.Scripting isScriptLoaded s medleyos-bridge")
stamp("bar alone"); go("b1", P % "bar", "top", "15"); time.sleep(8); see(); shot("bar", 0, None, .5); time.sleep(12); sh("tail /tmp/b1.log")
stamp("Rainmeter"); user("export WINEPREFIX=/home/t/p WINEDEBUG=fixme-all WINEDLLOVERRIDES=mscoree,mshtml= PATH=/usr/share/t/wine/bin:$PATH; export $(systemctl --user show-environment | grep -E '^(DISPLAY|XAUTHORITY)='); timeout 90 wine /usr/share/t/rm.exe /S 2>&1 | tail -5; ls '/home/t/p/drive_c/Program Files/Rainmeter' | head")
go("r1", r"C:\\Program Files\\Rainmeter\\Rainmeter.exe"); time.sleep(20); see(); shot("rainmeter", 0, None, .5)
for n in (2, 3):
    stamp(f"bar with Rainmeter {n}"); go(f"b{n}", P % "bar", "top", "20"); time.sleep(6); see(); shot(f"bar-rainmeter-{n}", 0, None, .5); time.sleep(4); click(960, 700); time.sleep(3); see(); shot(f"bar-rainmeter-{n}-click", 0, None, .5); time.sleep(12); sh(f"tail /tmp/b{n}.log")
sh("tail -20 /tmp/r1.log"); errors()
