"""Run in the guest. Time only the bounded file provider on a disposable tree."""
import statistics, sys, tempfile, threading, time
from pathlib import Path

sys.path[:0] = ['/opt/cove/native', '/opt/cove']
import discovery

with tempfile.TemporaryDirectory(dir=Path.home()) as folder:
    root = Path(folder)
    for i in range(4000):
        (root/f'sample-{i:04d}.txt').write_text('solar' if i%200 == 0 else 'wind')
    for query in ('sample-2104', 'text:solar'):
        samples = []
        for _ in range(5):
            start = time.monotonic()
            hits, limited = discovery.file_results(query, threading.Event(), root)
            samples.append(round((time.monotonic() - start)*1000))
            assert not limited and len(hits) == (20 if query.startswith('text') else 1)
        print(query, 'provider ms', samples, 'median', statistics.median(samples))
