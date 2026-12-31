#!/bin/sh
# Create only a new, empty filesystem inside this isolated builder.
set -eu
mkdir -p /seed /out
echo '/ union' > /seed/persistence.conf
cd /tmp
truncate -s 12G CoveData.raw
mkfs.ext4 -q -i 32768 -d /seed -m 0 -L cove_data -E lazy_itable_init=1,lazy_journal_init=1 CoveData.raw
tar --sparse -czf /out/CoveData.tar.gz CoveData.raw
