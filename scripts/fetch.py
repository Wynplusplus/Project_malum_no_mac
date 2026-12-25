"""Fetch and decrypt the macOS 27.2.1 images from Apple's IPSW: parallel ranges, resumable, checked against Malum's pins."""
import concurrent.futures as cf, hashlib, json, os, plistlib, zlib, struct, sys, time, urllib.request
from pathlib import Path
sys.path.insert(0, '/p/ProjectMalum/malum-xlate')
import fetch_macos27_rootfs as f, install_media as m
OUT = Path('/p/rootfs'); CH = 8 << 20
def rng(a, b):
    for t in range(12):
        try:
            r = urllib.request.Request(f.IPSW_URL, headers={'Range': f'bytes={a}-{b}', 'User-Agent': f.USER_AGENT})
            with urllib.request.urlopen(r, timeout=20) as s:
                if s.status != 206: raise OSError(f'HTTP {s.status}')
                d = s.read()
            if len(d) == b - a + 1: return d
        except OSError as e: err = e
        time.sleep(min(t, 5))
    raise SystemExit(f'range {a}-{b} failed: {err}')
entries = f.load_zip64_directory(f.IPSW_URL)
def member(name):
    method, size, full, lh = entries[name]; dst = OUT/Path(name).name
    if method != 0 or (dst.exists() and dst.stat().st_size == full): return f.download_member(f.IPSW_URL, entries, name, OUT)
    a, b = struct.unpack_from('<HH', rng(lh, lh + 255), 26); off = lh + 30 + a + b
    part, state = dst.with_suffix('.parallel'), dst.with_suffix('.chunks')
    have = set(json.loads(state.read_text())) if state.exists() and part.exists() else set()
    fd = os.open(part, os.O_RDWR | os.O_CREAT, 0o644); os.ftruncate(fd, size)
    def get(i):
        a = i * CH; d = rng(off + a, off + min(size, a + CH) - 1); os.pwrite(fd, d, a); return i
    todo = [i for i in range((size + CH - 1) // CH) if i not in have]; t0 = time.monotonic(); n = 0
    with cf.ThreadPoolExecutor(6) as ex:
        for x in cf.as_completed([ex.submit(get, i) for i in todo]):
            have.add(x.result()); n += 1
            if n % 20 == 0:
                state.write_text(json.dumps(sorted(have)))
                print(f'{dst.name} {100*len(have)*CH/size:.0f}% {n*CH/1e6/(time.monotonic()-t0):.1f} MB/s', flush=True)
    os.close(fd); part.replace(dst); state.unlink(missing_ok=True); return dst
def manifest_digest(image):
    """AppOS has no pin of its own: the build manifest, which is pinned, holds its SHA-384."""
    method, size, full, lh = entries['BuildManifest.plist']; a, b = struct.unpack_from('<HH', rng(lh, lh + 255), 26)
    d = rng(lh + 30 + a + b, lh + 30 + a + b + size - 1); d = zlib.decompress(d, -15) if method == 8 else d
    if hashlib.sha256(d).hexdigest() != m.MANIFEST_SHA256: raise SystemExit('BuildManifest.plist differs from its pin')
    for i in plistlib.loads(d)['BuildIdentities']:
        if i['Info'].get('DeviceClass') == m.IDENTITY[0] and i['Info'].get('Variant') == m.IDENTITY[1]:
            for e in i['Manifest'].values():
                if Path(e.get('Info', {}).get('Path', '')).name == image: return e['Digest'].hex()
    raise SystemExit(f'{image} is not in the build manifest')
for g in sys.argv[1:]:
    for name in f.TARGETS[g]:
        final = OUT/Path(name).name.removesuffix('.aea')
        if name.endswith('.aea') and final.exists() and (OUT/(final.name + '.ok')).exists(): continue
        p = member(name)
        if name.endswith('.aea'): f.decrypt_aea_file(p, final); 
        print('ready', final.name, flush=True)
        if final.suffix == '.dmg':
            pin = next((d for n, d in m.IMAGES.values() if n == final.name), None)
            pin = pin or 'sha384:' + manifest_digest(final.name)
            algo, want = pin.split(':'); h = hashlib.file_digest(final.open('rb'), algo).hexdigest()
            if h != want: raise SystemExit(f'{final.name}: {algo} {h}, expected {want}')
            (OUT/(final.name + '.ok')).write_text(h); print('checksum matches', final.name, flush=True)
            if p != final: p.unlink()
