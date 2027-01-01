"""Check the two Mac downloads against the tested 0.14.0 build, before extraction."""
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZipFile

folder = Path(sys.argv[1]) if len(sys.argv)>1 else Path.cwd()
launcher = folder / 'Cove-VM-0.14.zip'
image = folder / 'Cove-Live-arm64.iso'

def check(stream, name, expected):
    digest = sha256()
    while chunk := stream.read(1024*1024):
        digest.update(chunk)
    if digest.hexdigest() != expected:
        raise SystemExit(f'{name} differs from the tested release. Download it again.')
    print('OK', name)

with image.open('rb') as stream:
    check(stream, image.name, 'c8f3b2a8e3bf600f131cf8dc25be70fd40d294ed071b13b85c670edd6a641fa1')
with launcher.open('rb') as stream:
    check(stream, launcher.name, '7412f777f4c6b0861490aacd2e9eea802f2f71ea237de46163f7f8240d16e579')

with ZipFile(launcher) as bundle:
    for name,expected in (
        ('MacOS/CoveVM', 'fa54daf11dbf555efe8698f9cab7ed10a2d11d3e2e652a72b004bfc5bab91c50'),
        ('Resources/CoveData.tar.gz', '84e114d33844d48ef53c1a215cbcb7d59ecf07add927ebca6016885a6a6fa5fa')
    ):
        with bundle.open('Cove VM.app/Contents/'+name) as stream:
            check(stream, name, expected)
