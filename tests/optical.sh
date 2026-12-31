#!/bin/sh
set -eu
exec qemu-system-aarch64 -machine virt,gic-version=3 -cpu max -smp 3 -m 2600 -nodefaults -display none \
 -bios /usr/share/qemu-efi-aarch64/QEMU_EFI.fd \
 -device virtio-gpu-pci -device qemu-xhci -device usb-tablet -device usb-kbd \
 -device virtio-scsi-pci,id=scsi -drive file=/Cove.iso,if=none,format=raw,media=cdrom,readonly=on,id=disc \
 -device scsi-cd,drive=disc,bus=scsi.0,bootindex=1 \
 -device virtio-serial-pci -chardev file,path=/tmp/hvc.log,id=guest -device virtconsole,chardev=guest \
 -serial file:/tmp/serial.log -monitor unix:/tmp/qemu.sock,server=on,wait=off
