"""Run malum-install's own Mac build on Linux; only build_nvme_image.py (the APFS part) goes to macOS Recovery in the VM."""
import os, subprocess, sys
from pathlib import Path
R = Path('/p/ProjectMalum/malum-xlate'); sys.path.insert(0, str(R))
import malum_install as mi, install_media as media, metal_plugin
def host(): return 'darwin'
real_host = mi.install_drive.host
mi.install_drive.host = host                      # argument check: "can this machine build?"
mi.check_host = lambda: '26 (Recovery, Intel VM)'
mi.host_label = lambda: 'Linux + macOS 26 Recovery (x86_64 VM)'
mi.require_sudo = lambda args: None
mi.sudo_prefix = lambda args: []
mi.SPACE_BUILD = 20e9
media.check_ipsw = lambda p: p                    # the sparse stand-in; its members are checked one by one
def cdhashes(bundle):                             # no codesign here: only the release plug-in, whose archive is pinned by SHA-256
    return list(metal_plugin.CDHASHES)
mi.bundle_cdhashes = cdhashes
orig = mi.build_command
def build_command(*a):
    c = orig(*a); assert c[0] == sys.executable
    return [sys.executable, '/p/scripts/in_vm.py', *c[1:]]
mi.build_command = build_command
img = Path('/p/cache/images')                     # put the fetched images where malum-install keeps its own
for n, pin in media.IMAGES.values():
    ok = Path('/p/rootfs') / (n + '.ok'); assert ok.exists(), f'{n} has not been fetched'
    media.mark_verified(img / n, pin or 'sha384:' + ok.read_text())
sys.exit(mi.main([*sys.argv[1:], '--cache', '/p/cache', '--ipsw', '/p/cache/ipsw.sparse', '--plain']))
