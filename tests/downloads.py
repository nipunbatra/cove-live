"""Check the two Mac downloads against the tested 0.4.0 build, before extraction."""
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZipFile

folder = Path(sys.argv[1]) if len(sys.argv)>1 else Path.cwd()
launcher = folder / 'Cove-VM-0.4.zip'
image = folder / 'Cove-Live-arm64.iso'

def check(stream, name, expected):
    digest = sha256()
    while chunk := stream.read(1024*1024):
        digest.update(chunk)
    if digest.hexdigest() != expected:
        raise SystemExit(f'{name} differs from the tested release. Download it again.')
    print('OK', name)

with image.open('rb') as stream:
    check(stream, image.name, '4dd35ed733adf030c5a95b42263f9bf72b3c7e52af282dd27ae40ec010fd66cb')
with launcher.open('rb') as stream:
    check(stream, launcher.name, '8183000f1e95ddc295037100dc09e399fa95df2cf5ec51dbe30d75fd9e3376b5')

with ZipFile(launcher) as bundle:
    for name,expected in (
        ('MacOS/CoveVM', '3d48a80c52959ba9a68716d65f7f4e43708eb31d7a5ccee25edca0505ac0bc9f'),
        ('Resources/CoveData.tar.gz', 'b32aecd2782cd993a444e97df3f5e15a38984f757ae379085221256eb946a0f7')
    ):
        with bundle.open('Cove VM.app/Contents/'+name) as stream:
            check(stream, name, expected)
