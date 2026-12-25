#!/bin/bash
set -e
# Start the Recovery VM in a rootless container. Extra args go to QEMU. Work dir is /p.
P=$(cd "$(dirname "$0")/.." && pwd)
: "${VM:=malum-vm}"; SHARE=${SHARE--device virtio-9p-pci,fsdev=p,mount_tag=p -fsdev local,id=p,path=/p,security_model=none}
OSK=$(sed -n 's/.*isa-applesmc,osk="\([^"]*\)".*/\1/p' "$P/vm/OSX-KVM/OpenCore-Boot.sh" | head -1); [ -n "$OSK" ]  # not kept in this repository
cp "$P/vm/OSX-KVM/OVMF_VARS-1920x1080.fd" "$P/vm/$VM.fd"  # fresh NVRAM each time
exec podman run -d --rm --name ${VM:=malum-vm} --device /dev/kvm --security-opt label=disable --network none -v "$P":/p -w /p/vm malum-build \
 qemu-system-x86_64 -enable-kvm -m "${MEM:-8192}" -machine q35 \
 -cpu Skylake-Client,-hle,-rtm,kvm=on,vendor=GenuineIntel,+invtsc,vmware-cpuid-freq=on,+ssse3,+sse4.2,+popcnt,+avx,+aes,+xsave,+xsaveopt,check \
 -smp 4,cores=4,sockets=1 -device qemu-xhci,id=xhci -device usb-kbd,bus=xhci.0 -device usb-tablet,bus=xhci.0 \
 -device isa-applesmc,osk="$OSK" \
 -drive if=pflash,format=raw,readonly=on,file=OSX-KVM/OVMF_CODE_4M.fd -drive if=pflash,format=raw,file=$VM.fd \
 -smbios type=2 -device ich9-ahci,id=sata \
 -drive id=oc,if=none,snapshot=on,format=qcow2,file=OSX-KVM/OpenCore/OpenCore.qcow2 -device ide-hd,bus=sata.2,drive=oc \
 -drive id=rec,if=none,snapshot=on,format=raw,file=BaseSystem.img -device ide-hd,bus=sata.3,drive=rec \
 -display none -device vmware-svga -serial unix:$VM-serial.sock,server,nowait $SHARE -monitor unix:$VM-mon.sock,server,nowait "$@"
