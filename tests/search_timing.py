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
    for i in range(4000):
        text = 'solar' if i%200 == 0 else 'wind'
        size = [0, 512, 4096, 32768, 131072][i%5] if mixed else 0
        (root/f'sample-{i:04d}.txt').write_text('x'*size + text)
    for query in ('sample-2104', 'text:solar'):
        samples = []
        for _ in range(5):
            start = time.monotonic()
            hits, limited = discovery.file_results(query, threading.Event(), root)
            samples.append(round((time.monotonic() - start)*1000, 2))
            assert not limited and len(hits) == (20 if query.startswith('text') else 1)
        assert path_index.DB.is_file()
        print('mixed' if mixed else 'tiny', query, 'first ms', samples[0], 'repeat ms', samples[1:], 'median', round(statistics.median(samples[1:]), 2))
