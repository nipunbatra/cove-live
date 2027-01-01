"""Check the two Mac downloads against the tested 0.8.0 build, before extraction."""
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZipFile

folder = Path(sys.argv[1]) if len(sys.argv)>1 else Path.cwd()
launcher = folder / 'Cove-VM-0.8.zip'
image = folder / 'Cove-Live-arm64.iso'

def check(stream, name, expected):
    digest = sha256()
    while chunk := stream.read(1024*1024):
        digest.update(chunk)
    if digest.hexdigest() != expected:
        raise SystemExit(f'{name} differs from the tested release. Download it again.')
    print('OK', name)

with image.open('rb') as stream:
    check(stream, image.name, 'd859c66f21960afbe763e1c48d17a7a320bbe7c1f6f8371faaf565b22ba7cff4')
with launcher.open('rb') as stream:
    check(stream, launcher.name, '59c05a17f4de71f6dd18e28b795468dfc26cd64238ee35af6c4e8342bb33d655')

with ZipFile(launcher) as bundle:
    for name,expected in (
        ('MacOS/CoveVM', '7ce7b1a394048b6ad534cf93c19bcdf4c821b1f093401f96b8092b8398467566'),
        ('Resources/CoveData.tar.gz', 'acd10975a473e08ec7f730c54867e94aa7674deb039df5844a8df4d0d6a2a974')
    ):
        with bundle.open('Cove VM.app/Contents/'+name) as stream:
            check(stream, name, expected)
