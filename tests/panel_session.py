"""Sample resident cost of the three persistent panel clients, without opening apps."""
import argparse, json, os, time
from pathlib import Path


def snapshot():
    clients={}
    for task in Path('/proc').glob('[0-9]*'):
        try:
            name=(task/'comm').read_text().strip()
            if name not in {'cove-bar','cove-dock','cove-widget'}: continue
            ticks=sum(map(int,(task/'stat').read_text().split()[13:15]))
            pages={k:int(v.split()[0]) for line in (task/'smaps_rollup').read_text().splitlines()
                   for k,_,v in [line.partition(':')] if k in ('Private_Clean','Private_Dirty','Pss')}
            if name in clients: raise ValueError('Run on a single test desktop')
            clients[name]=(int(task.name),ticks,pages['Pss'],pages['Private_Clean']+pages['Private_Dirty'])
        except (FileNotFoundError, ProcessLookupError,PermissionError): continue
    if not {'cove-bar','cove-dock'}<=clients.keys(): raise RuntimeError('Missing panels')
    return clients


def monitor(seconds,step):
    original=snapshot()
    start=time.monotonic()
    for end in range(0,seconds+step,step):
        time.sleep(max(0,start+min(end,seconds)-time.monotonic()))
        state=snapshot()
        if {k:v[0] for k,v in original.items()}!={k:v[0] for k,v in state.items()}:
            raise RuntimeError('Panel restarted during sample')
        elapsed=time.monotonic()-start
        ticks=sum(v[1]-original[k][1] for k,v in state.items())
        print(json.dumps(dict(seconds=round(elapsed,2),pss_mib=round(sum(v[2] for v in state.values())/1024,2),
                              private_mib=round(sum(v[3] for v in state.values())/1024,2),
                              mean_cpu_pct=round(ticks*100/os.sysconf('SC_CLK_TCK')/elapsed,3) if end else 0,
                              clients=state)),flush=True)
        if end>=seconds: break


if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--seconds',type=int,default=3600)
    args.add_argument('--step',type=int,default=60)
    options=args.parse_args()
    if min(options.seconds,options.step)<1: args.error('Use positive intervals')
    monitor(options.seconds,options.step)
