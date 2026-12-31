#!/bin/sh
# Convert only the untouched disk template. Never include the Mac VM's working data.
set -eu
cd /tmp
tar -xSf /seed.tar.gz
qemu-img convert -f raw -O qcow2 -c CoveData.raw CoveData.qcow2
qemu-img convert -f raw -O vdi CoveData.raw CoveData.vdi
for disk in CoveData.qcow2 CoveData.vdi; do
  qemu-img info "$disk"
  qemu-img compare -f raw -F "${disk##*.}" CoveData.raw "$disk"
done
