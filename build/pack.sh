#!/bin/sh
# Input is the guest's docker export. All privileged host files stay outside.
set -eu
mkdir -p /out /tree /iso/live /iso/EFI/BOOT /iso/boot/grub
tar --numeric-owner -xf - -C /tree
cp /tree/boot/vmlinuz-* /iso/live/vmlinuz
cp /tree/boot/initrd.img-* /iso/live/initrd.img
cp /tree/opt/cove/packages.tsv /out/packages.tsv
rm -f /tree/.dockerenv /tree/etc/resolv.conf /tree/etc/cove-hostname
ln -s /run/systemd/resolve/stub-resolv.conf /tree/etc/resolv.conf
echo cove > /tree/etc/hostname
printf '127.0.0.1 localhost\n127.0.1.1 cove\n::1 localhost ip6-localhost\n' > /tree/etc/hosts
: > /tree/etc/fstab
mkdir -p /tree/proc /tree/sys /tree/run /tree/dev /tree/tmp /tree/var/log
chmod 1777 /tree/tmp
touch /iso/live/COVE.MARK
mksquashfs /tree /iso/live/filesystem.squashfs -noappend -comp zstd -Xcompression-level 8 -b 256K -no-progress -processors 4 -e boot
cp /input/grub.cfg /iso/boot/grub/grub.cfg
grub-mkstandalone -O arm64-efi --locales="" --fonts="" \
 --modules="normal linux search search_fs_file iso9660 fat part_gpt part_msdos efi_gop" \
 -o /iso/EFI/BOOT/BOOTAA64.EFI "boot/grub/grub.cfg=/input/grub.cfg"
truncate -s 24M /efi.img
mkfs.fat -n COVE_EFI /efi.img
mmd -i /efi.img ::/EFI ::/EFI/BOOT
mcopy -i /efi.img /iso/EFI/BOOT/BOOTAA64.EFI ::/EFI/BOOT/BOOTAA64.EFI
xorriso -as mkisofs -iso-level 3 -R -J -joliet-long -V COVE_LIVE \
 -append_partition 2 0xef /efi.img -appended_part_as_gpt \
 -e '--interval:appended_partition_2:all::' -no-emul-boot \
 -o /out/Cove-Live-arm64.iso /iso
xorriso -indev /out/Cove-Live-arm64.iso -report_el_torito plain -report_system_area plain
