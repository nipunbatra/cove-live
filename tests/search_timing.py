"""Run in the guest. Time only the bounded file provider on a disposable tree."""
import os, statistics, sys, tempfile, threading, time
from pathlib import Path

sys.path[:0] = ['/opt/cove/native', '/opt/cove']
# Set HOME before importing the provider so the production index is exercised in isolation.
with tempfile.TemporaryDirectory(dir=Path.home()) as folder:
    os.environ['HOME'] = folder
    import discovery, path_index
    root = Path(folder)
    mixed = '--mixed' in sys.argv
    nested = '--nested' in sys.argv
    if nested:
        for i in range(200):
            (root/f'folder-{i:03d}').mkdir()
    for i in range(4000):
        text = 'solar' if i%200 == 0 else 'wind'
        size = [0, 512, 4096, 32768, 131072][i%5] if mixed else 0
        parent = root/f'folder-{i//20:03d}' if nested else root
        (parent/f'sample-{i:04d}.txt').write_text('x'*size + text)
    for query in ('sample-2104', 'text:solar'):
        samples, first = [], []
        for _ in range(5):
            start = time.monotonic()
            progress = []
            hits, limited = discovery.file_results(query, threading.Event(), root, lambda hit: progress.append(time.monotonic()))
            if query.startswith('text'):
                assert len(progress) == 20
                first.append(round((progress[0]-start)*1000, 2))
            samples.append(round((time.monotonic() - start)*1000, 2))
            assert not limited and len(hits) == (20 if query.startswith('text') else 1)
        if first: print("first text hit ms", first)
        assert path_index.DB.is_file()
        print('nested' if nested else 'flat','mixed' if mixed else 'tiny', query, 'first ms', samples[0], 'repeat ms', samples[1:], 'median', round(statistics.median(samples[1:]), 2))
