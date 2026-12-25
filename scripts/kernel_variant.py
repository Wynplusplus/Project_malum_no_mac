"""Rebuild Malum's kernel with another memory size or a fixed screen, on a scratch copy of its source. See kernel-variant.sh."""
import argparse, hashlib, re, shutil, sys, tempfile
from pathlib import Path
a = argparse.ArgumentParser()
a.add_argument('--mem-gb', type=int, choices=[3, 7], default=7); a.add_argument('--res'); a.add_argument('--always-connected', action='store_true')
a = a.parse_args()
if a.always_connected and not a.res: sys.exit('--always-connected needs --res')
if a.res and not re.fullmatch(r'[1-9]\d{2,3}x[1-9]\d{2,3}', a.res): sys.exit('--res looks like 1920x1080')
logs = sorted(Path('/p/cache/logs').glob('*-kernel.log')); work = Path('/p/cache/work')
if not logs or not (work / 'boot/kernel_2712.img').exists(): sys.exit('Run build.sh first')
S = Path(tempfile.mkdtemp()) / 'src'; shutil.copytree('/p/ProjectMalum', S, ignore=shutil.ignore_patterns('.git'))
def sub(f, old, new):
    p = S / f; t = p.read_text()
    if t.count(old) != 1: sys.exit(f'{f} is not the version this script knows: {old}')
    p.write_text(t.replace(old, new))
PACK = 'malum-xlate/malum_pack.py'
sub(PACK, '"--mem-gb", type=int, default=7', f'"--mem-gb", type=int, default={a.mem_gb}')
args = ''
if a.res:
    w, h = map(int, a.res.split('x'))
    if w > 1920 or h > 1080: print('Note: only 1920x1080 was tested; larger sizes may not fit the reserved memory')
    for tag in ('0x00048003', '0x00048004'): sub(PACK, f'.word {tag}, 8, 8, 1024, 768', f'.word {tag}, 8, 8, {w}, {h}')
    sub(PACK, 'fb_width, fb_height, fb_stride, fb_reserve = 1024, 768, 4096, FB_RESERVE', f'fb_width, fb_height, fb_stride, fb_reserve = {w}, {h}, {w * 4}, 0x1000000')
    sub('malum-kext/display_bcm2712.cpp', '    if (d.fixed_timing) {\n        d.active_timing_id = d.timing_id_base;', '    if (d.fixed_timing || !hdmi_kms::is_supported()) {\n        d.active_timing_id = d.timing_id_base;')
    args = f'pi5_kms=0 pi5_res={w}x{h}' + (' malum_hotplug=0' if a.always_connected else '')
sys.path.insert(0, str(S / 'malum-xlate'))
import build_kernel, install_media as media, radio_firmware as radio
trusted = re.findall(r'Added raw TrustCache CDHash: (\w+)', logs[-1].read_text())  # the graphics driver and helpers in the image
if not trusted: sys.exit(f'{logs[-1]} lists no trusted helpers')
out = work / 'variant'; build_kernel.build(Path('/p/cache/ipsw.sparse'), out, 'rp1', build_kernel.merged_boot_args(args), trusted)
src = media.fetch_radio(Path('/p/cache/firmware/radio')); wifi = radio.load_wifi_firmware(src); bt = radio.load_bluetooth_hcd(src / radio.BT_HCD_NAME, True)
if radio.embed((work / 'kernel/kernel_2712.img').read_bytes(), wifi, bt) != (work / 'boot/kernel_2712.img').read_bytes(): sys.exit('The Wi-Fi firmware step differs from the one in the image')
k = radio.embed((out / 'kernel_2712.img').read_bytes(), wifi, bt); Path('/p/kernel_variant.img').write_bytes(k)
print('kernel_variant.img', f'{a.mem_gb} GB', a.res or 'normal display', 'sha256', hashlib.sha256(k).hexdigest())
