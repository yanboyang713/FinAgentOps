"""Paired Adaptive CBRIA audit on synthetic multi-quality telemetry."""
import itertools
import json
import random
import resource
import sys
import time
from dataclasses import replace
from pathlib import Path

from run_cert01 import inputs, solve, evaluate_root_mixture, BASE


def cases(split, rng):
    d = BASE['design']
    if split == 'locked':
        for _ in range(48):
            yield (rng.choice(d['patterns']), rng.choice(d['deadlines']),
                   rng.randint(10,30)/100, rng.randint(0,50)/100, rng.randint(10,30)/100,
                   rng.choice([.05,.1,.2]), rng.randint(0,100)/100, 6)
    else:
        yield from itertools.product(d['patterns'],d['deadlines'],[.1],[0],[.1],[.1],
                                     d['inspection_fee'] if split=='dev' else [None],[3,6,9] if split=='dev' else [6])


def design(x):
    pat,dl,p,rho,n,eps,fee,k = x
    prior,c,r,s,slots = inputs((pat,dl,p,rho,n,.6,fee or 0),3)
    # One reading per factor at each quality. Equal fees stress redundancy.
    probes = []
    for j,acc in enumerate([.6,.75,.9][:k//3]):
        for probe in s:
            kernel = tuple(tuple(acc if v>.5 else 1-acc for v in row)
                           for row in probe.likelihood)
            probes.append(replace(probe,name=f'{probe.name}_{j}',likelihood=kernel))
    return prior,c,r,probes,slots


def measure(data,eps,method):
    p,c,r,s,slots = data
    diagnostics = {}
    start = time.process_time_ns()
    mix,h,_,deleted = solve(p,c,r,s,eps,mode='dominance' if method=='full' else 'screen',
        block=tuple(range(2,len(s),3)),symmetry=True,diagnostics=diagnostics,
        adaptive={'adaptive':True,'initial':'root'}.get(method,False),
        limit=2 if method=='two' else None)
    elapsed = (time.process_time_ns()-start)/1e6
    v = evaluate_root_mixture(mix,list(map(float,p)),c,r,s)
    out = dict(ms=elapsed,h=h,deleted=list(deleted),total=None,**diagnostics)
    if v:
        assert v[2] <= eps+1e-9 and abs(sum(v[4].values())-1)<1e-9
        out.update(total=v[0]+v[1],operating=v[0],fees=v[1],risk=v[2],count=v[3],
                   rent=.2*sum(w*sum(slots[a]) for a,w in v[4].items()))
    return out


def main(split,path):
    assert split in ('dev','validation','locked')
    resource.setrlimit(resource.RLIMIT_CPU,(300,301))
    rng = random.Random(9472)
    methods = ['full','static','initial','adaptive','two']
    with Path(path).open('x') as f:
        for x in cases(split,random.Random(9473)):
            data = design(x)
            if split=='validation':
                # Heterogeneous fees at the three original positive price levels.
                data[3][:] = [replace(s,cost=[.05,.2,1][i%3]) for i,s in enumerate(data[3])]
            rng.shuffle(methods)
            rows = {m:measure(data,x[5],m) for m in methods}
            for m in ('static','initial','adaptive'):
                a,b = rows[m]['total'],rows['full']['total']
                assert a==b or (None not in (a,b) and abs(a-b)<1e-8), (x,m,a,b)
            print(json.dumps(dict(params=x,split=split,rows=rows)),file=f,flush=True)


if __name__=='__main__':
    main(*sys.argv[1:])
