"""Boot Recovery without a person: pick it in OpenCore, open Terminal, mount the share, put a root shell on the serial port."""
import re, socket, subprocess, sys, time, uuid
from pathlib import Path
from PIL import Image
VM = 'malum-vm'
def mon(c):
    s = socket.socket(socket.AF_UNIX); s.connect(f'/p/vm/{VM}-mon.sock'); s.settimeout(0.5); s.sendall(c.encode() + b'\n')
    try:
        while s.recv(65536): pass
    except TimeoutError: pass
    s.close()
def light():
    """Share of the screen that isn't black."""
    p = Path('/p/vm/screen.ppm'); p.unlink(missing_ok=True); mon(f'screendump {p}'); time.sleep(0.5)
    try: i = Image.open(p).convert('L').resize((320, 200))
    except (OSError, SyntaxError): return 0
    return sum(v > 20 for v in i.tobytes()) / 64000
def wait(what, ok, limit):
    end = time.time() + limit
    while time.time() < end:
        if ok(): print('VM:', what, flush=True); return
        time.sleep(2)
    sys.exit(f'VM: no {what} after {limit} s; see vm/screen.ppm')
def shell():
    f = Path(f'/p/vm/hello-{uuid.uuid4().hex[:6]}')
    s = socket.socket(socket.AF_UNIX); s.connect(f'/p/vm/{VM}-serial.sock'); s.sendall(f'touch /Volumes{f}\n'.encode()); time.sleep(2); s.close()
    ok = f.exists(); f.unlink(missing_ok=True); return ok
wait('boot menu', lambda: 0.01 < light() < 0.2, 60); time.sleep(4)
def grab():
    light(); return Image.open('/p/vm/screen.ppm').convert('L').resize((160, 100)).tobytes()
def same(a, b): return sum(abs(x - y) > 24 for x, y in zip(a, b)) < 40
def press(key, before, tries=8):  # a busy host can lose a key, so press until the screen changes
    for _ in range(tries):
        mon(f'sendkey {key} 200'); time.sleep(2); now = grab()
        if not same(before, now): return now
    sys.exit(f'VM: the {key} key has no effect')
menu = grab(); press('ret', press('right', menu)); time.sleep(8)
wait('Recovery', lambda: light() > 0.12, 150); time.sleep(6)
mon('sendkey shift-meta_l-t'); time.sleep(6)
line = 'mount_9p p; (while :; do sh -i </dev/cu.serial1 >/dev/cu.serial1 2>&1; done) &'
for _ in range(3):
    subprocess.run([sys.executable, '/p/scripts/type.py', line], env={'VM': VM}, check=True); time.sleep(3)
    if shell(): print('VM: root shell ready', flush=True); sys.exit()
sys.exit('VM: no shell; see vm/screen.ppm')
