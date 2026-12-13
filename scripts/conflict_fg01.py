"""Exploratory structural check. Compare all prefixes to archived scalar audits."""
import json
import resource
import sys
from dataclasses import replace
from pathlib import Path
from time import perf_counter_ns

from finagentops.simulation.conflict_depth import conflict_curve,fee_floor
from run_fg01 import instance


def run(f):
    for line in Path('results/fg01_confirm.jsonl').read_text().splitlines():
        x = json.loads(line)
        p,c,r,s,_ = instance(x['x'])[0]
        t = perf_counter_ns()
        curve = conflict_curve(p,r,s)
        ms = (perf_counter_ns()-t)/1e6
        assert curve and max(abs(float(a)-b) for a,b in zip(curve,x['risk']))<1e-12
        fee = fee_floor(curve,[a.cost for a in s],x['x'][5])
        fg = x['results']['fg']
        if fg['total'] is not None:
            assert fee<=fg['fees']+1e-9
        print(json.dumps(dict(id=x['id'],risk=list(map(float,curve)),ms=ms,
                              floor=float(fee))),file=f,flush=True)
        if x['risk'][2]>x['x'][5]>=x['risk'][3]:
            for n in (4,8,12,16,20):
                active = [replace(s[[0,1,3,4][i%4]],name=str(i)) for i in range(n)]
                t = perf_counter_ns()
                j = conflict_curve(p,r,active)
                ms = (perf_counter_ns()-t)/1e6
                print(json.dumps(dict(n=n,risk=list(map(float,j)),ms=ms)),file=f,flush=True)


if __name__=='__main__':
    resource.setrlimit(resource.RLIMIT_CPU,(90,91))
    with Path(sys.argv[1]).open('x') as f:
        run(f)
