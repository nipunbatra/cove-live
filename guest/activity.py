"""Read-only Linux sampling. Export names and counters, never command arguments."""
from pathlib import Path
import os


def sample(proc=Path('/proc')):
    times=[int(value) for value in (proc/'stat').read_text().splitlines()[0].split()[1:9]]
    total=sum(times)
    mem={}
    for line in (proc/'meminfo').read_text().splitlines():
        field, value=line.split(':',1)
        if field in ('MemAvailable','MemTotal','SwapTotal','SwapFree'):
            mem[field]=int(value.split()[0])*1024
    processes=[]
    page=os.sysconf('SC_PAGE_SIZE')
    for item in proc.iterdir():
        if not item.name.isdecimal():
            continue
        try:
            raw=(item/'stat').read_text(errors='replace')
            fields=raw[raw.rfind(')')+1:].split()
            rss=max(int(fields[21])*page,0)
            if not rss:
                continue
            name=raw[raw.index('(')+1:raw.rfind(')')]
            processes.append(dict(pid=int(item.name), birth=fields[19], label=name[:64],
                                  ticks=int(fields[11])+int(fields[12]), rss=rss,threads=int(fields[17])))
        except (ValueError, IndexError, OSError):
            continue
    return dict(ticks=total,busy=total-times[3]-times[4],mem=mem,cores=os.cpu_count(),
                rows=processes[:4096],uptime=float((proc/'uptime').read_text().split()[0]))
