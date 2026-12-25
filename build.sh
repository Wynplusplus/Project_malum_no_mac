#!/bin/bash
# Build a Project Malum image for the Raspberry Pi 5 on x86-64 Linux, without an Apple silicon Mac.
#   ./build.sh --account NAME [--hostname malum] [--timezone Europe/London] [--ssh-key /p/id.pub] ...
# This folder is /p inside the container, so files you name have to be in it.
# Other options go to malum-install. The result is malum-base.img (28 GiB, about 17 GB on disk). See README.md.
set -euo pipefail
P=$(cd "$(dirname "$0")" && pwd); cd "$P"
MALUM=2d489881c134fb5564d060ca8bfd5d2617e373d5 OSXKVM=4c378a4b5e0b219783683012bec680325eb40719
PY=https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.13.18%2B20261215-x86_64-apple-darwin-install_only_stripped.tar.gz
PYSUM=f42a1c210e73a27dcbecb5bafc0ef6733b5d9f2606c73fc714ecef3e3428cfc0
run() { podman run --rm --security-opt label=disable -v "$P":/p -e PYTHONDONTWRITEBYTECODE=1 -e MALUM_LZFSE_SO=/lib64/liblzfse.so.1 "$@"; }
for c in podman git python3 curl; do command -v $c >/dev/null || { echo "Please install $c"; exit 1; }; done
[ -w /dev/kvm ] || { echo "/dev/kvm isn't usable: turn on virtualization in the BIOS, or add yourself to the kvm group"; exit 1; }
[ ! -e malum-base.img ] || { echo "malum-base.img exists; move or delete it first"; exit 1; }
[ $# -gt 0 ] || { sed -n "2,5s/^# *//p" "$0"; exit 2; }

checkout() { # DIR URL COMMIT
  [ -d "$1/.git" ] || git clone -q "$2" "$1"
  git -C "$1" cat-file -e "$3^{commit}" 2>/dev/null || git -C "$1" fetch -q origin
  [ "$(git -C "$1" rev-parse HEAD)" = "$3" ] || git -C "$1" checkout -q "$3"
}
checkout ProjectMalum https://github.com/Cam396/ProjectMalum "$MALUM"
grep -q MALUM_PREBUILT ProjectMalum/malum-xlate/build_nvme_image.py || git -C ProjectMalum apply "$P/patches/build-in-recovery.patch"
checkout vm/OSX-KVM https://github.com/kholia/OSX-KVM "$OSXKVM"
[ -f tools/python.tar.gz ] || curl -fL --retry 5 -o tools/python.tar.gz.part "$PY"
[ -f tools/python.tar.gz ] || { echo "$PYSUM  tools/python.tar.gz.part" | sha256sum -c - && mv tools/python.tar.gz.part tools/python.tar.gz; }

podman image exists malum-build || podman build -t malum-build vm
[ -f vm/BaseSystem.img ] || { (cd vm/OSX-KVM && python3 -I fetch-macOS-v2.py -s tahoe) && python3 -I scripts/verify_recovery.py && run malum-build dmg2img -s /p/vm/OSX-KVM/BaseSystem.dmg /p/vm/BaseSystem.img; }
[ -f tools/malum-display-keep ] || run malum-build python3 /p/tools/build_tools.py
mkdir -p rootfs cache/images
run malum-build python3 -u /p/scripts/fetch.py trustcaches appos systemos os
for f in rootfs/*.dmg; do [ -e "cache/images/${f##*/}" ] || ln "$f" cache/images/; done  # hard links
run malum-build python3 -u /p/scripts/sparse_ipsw.py

trap 'podman stop -t 1 malum-vm >/dev/null 2>&1 || true' EXIT
scripts/vm.sh >/dev/null; run malum-build python3 -u /p/scripts/vm_up.py
t=(-i); [ -t 0 ] && t=(-it)
run "${t[@]}" malum-build python3 -u /p/scripts/driver.py --out /p/malum-base.img --size 28g -y "$@"
sha256sum -c <(python3 -I -c 'import json;print(json.load(open("malum-base.img.json"))["image"]["sha256"].split(":")[-1]+"  malum-base.img")')
