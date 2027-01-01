"""Check the two Mac downloads against the tested 0.17.0 build, before extraction."""
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZipFile

folder = Path(sys.argv[1]) if len(sys.argv)>1 else Path.cwd()
launcher = folder / 'Cove-VM-0.17.zip'
image = folder / 'Cove-Live-arm64.iso'

def check(stream, name, expected):
    digest = sha256()
    while chunk := stream.read(1024*1024):
        digest.update(chunk)
    if digest.hexdigest() != expected:
        raise SystemExit(f'{name} differs from the tested release. Download it again.')
    print('OK', name)

with image.open('rb') as stream:
    check(stream, image.name, '5b5212ec5d92b1624c3a0e835fcd462675de51884dc756fb54357725a60f06ef')
with launcher.open('rb') as stream:
    check(stream, launcher.name, 'f0df465b8802f4448ff5015b96bd16ebc901e16f8f9d0d9ce535feba88f7996a')

with ZipFile(launcher) as bundle:
    for name,expected in (
        ('MacOS/CoveVM', 'bb725034d2672997be966ad78bf53a03e3a0a90c8386d2a48781b3c6dbda875e'),
        ('Resources/CoveData.tar.gz', 'f89ec12740884735d33548ba698b61c6bc49ceb1e95b256ce2034d5ca3a8bcb2')
    ):
        with bundle.open('Cove VM.app/Contents/'+name) as stream:
            check(stream, name, expected)
