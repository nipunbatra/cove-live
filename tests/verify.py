"""Run with Python 3 on the build Mac. Does not start the guest."""
from pathlib import Path
import os, plistlib, subprocess, sys, tarfile

root = Path(sys.argv[1] if len(sys.argv)>1 else Path(__file__).resolve().parents[1])
os.chdir(root)
subprocess.run(["shasum", "-a", "256", "-c", "SHA256SUMS"], check=True)
subprocess.run(["codesign", "--verify", "--strict", "--deep", "Cove VM.app"], check=True)
contents = Path("Cove VM.app/Contents")
info = plistlib.loads((contents/"Info.plist").read_bytes())
assert info["CFBundleIdentifier"]=="local.cove.live.v17"
assert os.access(contents/"MacOS"/info["CFBundleExecutable"], os.X_OK)
assert (contents/"Resources/CoveData.tar.gz").read_bytes()==Path("CoveData.tar.gz").read_bytes()
with tarfile.open("CoveData.tar.gz") as seed:
    assert seed.getnames()==["CoveData.raw"]
    disk = seed.getmember("CoveData.raw")
    assert disk.isfile() and disk.issparse() and disk.size==12*1024**3
    f = seed.extractfile(disk)
    f.seek(1024)
    sb = f.read(1024)
    assert sb[56:58]==b'\x53\xef' and sb[120:136].rstrip(b'\0')==b'cove_data'
with open("Cove-Live-arm64.iso", "rb") as iso:
    iso.seek(512)
    assert iso.read(8)==b'EFI PART'
    iso.seek(16*2048)
    header = iso.read(2048)
    assert header[1:6]==b'CD001' and header[40:72].strip()==b'COVE_LIVE'
    assert b'EL TORITO SPECIFICATION' in iso.read(2048)
with open("CoveData.qcow2", "rb") as f:
    assert f.read(4)==b'QFI\xfb'
with open("CoveData.vdi", "rb") as f:
    f.seek(64)
    assert f.read(4)==b'\x7f\x10\xda\xbe'
packages = dict(line.split('\t') for line in Path("packages.tsv").read_text().splitlines())
for name in 'apt espeak-ng orca python3-pyatspi speech-dispatcher-espeak-ng live-boot linux-image-arm64 python3 python3-matplotlib git pcmanfm firefox-esr openbox sudo jq ripgrep wmctrl mousepad libreoffice-calc libreoffice-writer libreoffice-impress thunderbird geany mpv evince xarchiver ristretto python3-gi pavucontrol galculator picom mesa-vulkan-drivers:arm64 libvulkan1:arm64 libxcb-randr0:arm64 python3-pyte python3-xlib python3-dbus python3-pil:arm64 poppler-utils libnotify-bin xwallpaper'.split():
    assert name in packages, name
repo=Path(__file__).resolve().parents[1]
native=repo/'guest/native'
if native.exists():
    for name in ('cove','cove-gallery','cove-access','libwgpu_native.so','libcovekit.so'):
        with (native/name).open('rb') as fp:
            header=fp.read(20)
        assert header[:6]==b'\x7fELF\x02\x01' and int.from_bytes(header[18:20],'little')==183, name
    subprocess.run(['shasum','-a','256','-c','tests/native.SHA256SUMS'], cwd=repo, check=True)
print(f"Verified the app, disk templates, ISO headers and inventory of {len(packages)} packages.")
