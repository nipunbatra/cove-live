"""Check the two Mac downloads against the tested 0.11.0 build, before extraction."""
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZipFile

folder = Path(sys.argv[1]) if len(sys.argv)>1 else Path.cwd()
launcher = folder / 'Cove-VM-0.11.zip'
image = folder / 'Cove-Live-arm64.iso'

def check(stream, name, expected):
    digest = sha256()
    while chunk := stream.read(1024*1024):
        digest.update(chunk)
    if digest.hexdigest() != expected:
        raise SystemExit(f'{name} differs from the tested release. Download it again.')
    print('OK', name)

with image.open('rb') as stream:
    check(stream, image.name, 'af0c124791e22d8bfc4c9ae6ccd4c3a27d1f134e87f16dce53f1e2bd6d2cd692')
with launcher.open('rb') as stream:
    check(stream, launcher.name, '31acc773490811316424cd9928bd0003f090e3b8884c4027ea930604813cc04f')

with ZipFile(launcher) as bundle:
    for name,expected in (
        ('MacOS/CoveVM', '9eb26e06a8a81d3598af9a58979ed077d8b3191b55295002af4772b23b65a803'),
        ('Resources/CoveData.tar.gz', '9fba4885938f28d856b28e8e8f973a86b1e2a131b9e5b81aade33be16d073cd6')
    ):
        with bundle.open('Cove VM.app/Contents/'+name) as stream:
            check(stream, name, expected)
