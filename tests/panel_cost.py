"""Compare resident panel memory and idle CPU before and after Show Today, in the VM."""
from pathlib import Path
import os
import time


def panels():
    for proc in Path('/proc').glob('[0-9]*'):
        try:
            name = (proc/'comm').read_text().strip()
            if name in {'cove-bar', 'cove-dock', 'cove-widget'}:
                fields = (proc/'stat').read_text().split()
                yield proc, (name, sum(map(int, fields[13:15])))
        except (FileNotFoundError, ProcessLookupError):
            pass


def memory(proc):
    data = {}
    for line in (proc/'smaps_rollup').read_text().splitlines():
        key = line.split(':')[0]
        if key in ('Private_Clean', 'Private_Dirty', 'Pss'):
            data[key] = int(line.split()[1])
    return data['Pss']/1024, (data['Private_Clean']+data['Private_Dirty'])/1024


initial = dict(panels())
assert {'cove-bar', 'cove-dock'} <= {name for name, _ in initial.values()}
start = time.monotonic()
time.sleep(10)
after = dict(panels())
elapsed = time.monotonic()-start
assert initial.keys() == after.keys(), 'Panel restarted during sample'
for proc, (name, ticks) in sorted(after.items()):
    cpu = (ticks-initial[proc][1])*100/os.sysconf('SC_CLK_TCK')/elapsed
    pss, private = memory(proc)
    print(f'{name}  PSS {pss:.1f} MiB  private {private:.1f} MiB  CPU {cpu:.2f}% of one core')
