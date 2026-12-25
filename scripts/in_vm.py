"""Run a Python command line inside the VM, streaming its output. Paths under /p become /Volumes/p."""
import os, shlex, sys, time, uuid
from pathlib import Path
import vmshell
t = uuid.uuid4().hex[:8]; log, rc, sh = (Path(f'/p/vm/run-{t}.{e}') for e in ('log', 'rc', 'sh'))
cmd = ' '.join(shlex.quote('/Volumes' + a if a.startswith('/p/') else a) for a in sys.argv[1:])
V = lambda p: '/Volumes' + str(p)
sh.write_text(f'''[ -x /tmp/py/python/bin/python3 ] || {{ mkdir -p /tmp/py; tar xzf /Volumes/p/tools/python.tar.gz -C /tmp/py; }}
export MALUM_PREBUILT=/Volumes/p/tools PYTHONDONTWRITEBYTECODE=1
/tmp/py/python/bin/python3 -u {cmd} > {V(log)} 2>&1; echo $? > {V(rc)}
''')
log.touch(); vmshell.send(f'sh {V(sh)} >/dev/null 2>&1 &')
end = time.time() + 2700
with log.open(errors='replace') as f:
    while True:
        done = rc.exists() and rc.read_text().strip()
        for line in f: print(line, end='', flush=True)
        if done or time.time() > end: break
        time.sleep(1)
for p in (log, rc, sh): p.unlink(missing_ok=True)
sys.exit(int(done) if done else 'timed out in the VM')
