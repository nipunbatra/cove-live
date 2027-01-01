"""Check the two Mac downloads against the tested 0.5.0 build, before extraction."""
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZipFile

folder = Path(sys.argv[1]) if len(sys.argv)>1 else Path.cwd()
launcher = folder / 'Cove-VM-0.5.zip'
image = folder / 'Cove-Live-arm64.iso'

def check(stream, name, expected):
    digest = sha256()
    while chunk := stream.read(1024*1024):
        digest.update(chunk)
    if digest.hexdigest() != expected:
        raise SystemExit(f'{name} differs from the tested release. Download it again.')
    print('OK', name)

with image.open('rb') as stream:
    check(stream, image.name, '947c9de37028413b06ece2a58353d89b194aa20c1e42188202cda5b907de83ad')
with launcher.open('rb') as stream:
    check(stream, launcher.name, 'b50631cd02f765b405fc02a3f2a5b195651b7585ce719929587190d3416e71ab')

with ZipFile(launcher) as bundle:
    for name,expected in (
        ('MacOS/CoveVM', 'ec859ee200382d6230e6e47d4b2587e9687ffd8fe6b7bfa19e798ab7e7881f7d'),
        ('Resources/CoveData.tar.gz', 'b96530e490b1be7b36e1620cc0afeabd51fb83a3f22f6f7b64b2edac0b452358')
    ):
        with bundle.open('Cove VM.app/Contents/'+name) as stream:
            check(stream, name, expected)
