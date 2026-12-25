"""Make /p/cache/ipsw.sparse: same size and directory as Apple's IPSW, but only the small members the kernel build reads.
Everything else is a hole. malum's own code still checks the build manifest against its pinned SHA-256."""
import os, struct, sys, zipfile, plistlib, urllib.request
from pathlib import Path
sys.path.insert(0, '/p/ProjectMalum/malum-xlate')
import extract_ipsw as x, fetch_macos27_rootfs as f, install_media as m
P = Path('/p/cache/ipsw.sparse')
def rng(a, b):
    for _ in range(8):
        try:
            with urllib.request.urlopen(urllib.request.Request(m.IPSW_URL, headers={'Range': f'bytes={a}-{b}', 'User-Agent': f.USER_AGENT}), timeout=30) as r:
                d = r.read()
            if r.status == 206 and len(d) == b - a + 1: return d
        except OSError as e: print('retry', e, flush=True)
    raise SystemExit('download failed')
def main():
    if P.exists(): return
    P.parent.mkdir(parents=True, exist_ok=True); tmp = P.with_suffix('.tmp'); n = m.IPSW_BYTES; TAIL = 1 << 20
    with tmp.open('w+b') as o:
        o.truncate(n)
        def put(a, b): o.seek(a); o.write(rng(a, b)); o.flush()
        put(n - TAIL, n - 1)
        o.seek(n - TAIL); t = o.read(); i = t.rfind(b'PK\x06\x07'); z = struct.unpack_from('<Q', t, i + 8)[0]
        put(z, z + 55); o.seek(z + 40); size, off = struct.unpack('<QQ', o.read(16)); put(off, off + size - 1)
        with zipfile.ZipFile(tmp) as a:
            def need(name): i = a.getinfo(name); put(i.header_offset, min(n - 1, i.header_offset + 30 + len(name) + 4096 + i.compress_size))
            need('BuildManifest.plist'); 
        with zipfile.ZipFile(tmp) as a:
            man = x.vma2_manifest(plistlib.loads(a.read('BuildManifest.plist'))); m.manifest_identity(a)
            paths = {x.manifest_path(man, 'KernelCache'), x.manifest_path(man, 'DeviceTree')} | {e['Info']['Path'] for e in man.values() if isinstance(e, dict) and e.get('Info', {}).get('Path', '').endswith('.trustcache')}
            for q in sorted(paths): need(q)
    with zipfile.ZipFile(tmp) as a:  # a fresh handle: the first one may have buffered holes
        for q in sorted(paths): a.read(q); print('CRC ok', q, flush=True)
    tmp.replace(P)
main()
