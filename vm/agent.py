import json, subprocess
p = open("/dev/virtio-ports/agent", "r+b", buffering=0)
buf = b""
p.write(b'{"hello":1}\n')
while True:
    d = p.read(4096)
    if not d:
        import time; time.sleep(0.2); continue
    buf += d
    while b"\n" in buf:
        line, buf = buf.split(b"\n", 1)
        try:
            r = subprocess.run(["bash", "-c", json.loads(line)], capture_output=True, text=True, timeout=120, errors="replace")
            out = {"rc": r.returncode, "out": r.stdout + r.stderr}
        except Exception as e:
            out = {"rc": -1, "out": repr(e)}
        data = json.dumps(out).encode() + b"\n"
        while data:
            data = data[p.write(data):]
