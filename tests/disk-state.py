"""Read-only check of a detached raw ext4 disk after shutdown."""
import sys
import struct

with open(sys.argv[1], "rb") as f:
    f.seek(1024)
    sb = f.read(1024)
assert sb[56:58] == b"\x53\xef", "Not ext4"
assert sb[120:136].rstrip(b"\0") == b"cove_data", "Wrong disk"
assert struct.unpack_from("<H", sb, 58)[0] == 1, "Filesystem not clean"
assert not struct.unpack_from("<I", sb, 96)[0] & 4, "Ext4 journal needs recovery"
print("Cove disk clean. No journal recovery required.")
