"""Evaluate the all-price erasure relaxation against archived finite optima."""
from fractions import Fraction as Q
import json
from pathlib import Path
import resource
import sys
from time import perf_counter_ns
from statistics import median

from finagentops.simulation.overlap import relaxed_frontier, budget_value
from run_fg01 import instance


def study():
    for line in Path('results/fg01_confirm.jsonl').read_text().splitlines():
        x = json.loads(line)
        p,c,r,s,_ = instance(x['x'])[0]
        start = perf_counter_ns()
        chain,pi,fees = relaxed_frontier(p,c,r,s)
        bound,base,fee = [budget_value(t,x['x'][5]) for t in (chain,pi,fees)]
        ms = (perf_counter_ns()-start)/1e6
        ref = x['results']['full']
        if ref['total'] is not None:
            assert bound is not None and base+fee<=bound
            assert float(bound)<=ref['total']+1e-8 and float(fee)<=ref['fees']+1e-8
        yield dict(id=x['id'],vertices=len(chain),ms=ms,lower=str(bound),perfect=str(base),
                   mandatory=str(fee),opt=ref['total'],paid=ref.get('fees'))


if __name__=='__main__':
    path = Path(sys.argv[1])
    if len(sys.argv)==2:
        resource.setrlimit(resource.RLIMIT_CPU,(90,91))
        with path.open('x') as f:
            for row in study():
                print(json.dumps(row),file=f,flush=True)
    rows = [json.loads(l) for l in path.read_text().splitlines()]
    a = [x for x in rows if x['opt'] is not None]
    print(len(rows),len(a),'infeasible certificates',sum(x['lower']=='None' for x in rows))
    print('vertices',min(x['vertices'] for x in rows),max(x['vertices'] for x in rows),
          'median ms',median(x['ms'] for x in rows))
    for key in ('perfect','lower'):
        gaps = [x['opt']-float(Q(x[key])) for x in a]
        print(key,'matches',sum(abs(v)<1e-8 for v in gaps),'mean gap',sum(gaps)/len(gaps),
              'max',max(gaps))
    print([x for x in a if Q(x['mandatory'])>0])
