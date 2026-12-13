"""Exploratory validation of erasure bounds on all archived FG cases."""
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import gc
import json
import random
import resource
import sys
import time

from finagentops.simulation.overlap import partition_bound, contraction
from run_fg01 import instance, evaluate


def fixed_risk(p,r,s):
    weights = [p]
    result = []
    for t in [None]+sorted(s,key=lambda t:-contraction(t,range(len(p)))):
        if t:
            weights = [[w*Q(str(a)) for w,a in zip(v,row)]
                       for row in t.likelihood for v in weights]
        result.append(sum(min(sum(w for w,q in zip(ws,row) if q) for row in r)
                          for ws in weights))
    return result


def compute(x,data):
    p,c,r,s,_ = data
    eps = Q(str(x['x'][5]))
    groups = [None]+[[[z for z in range(8) if (z>>j)&1==b] for b in (0,1)]
                     for j in range(3)]
    # Sorted world order spans the three independent binary indices.
    start = time.perf_counter_ns()
    lb = [[partition_bound(p,r,s,g,d,True) for d in range(7)] for g in groups]
    ub = fixed_risk(p,r,s)
    risk_ms = (time.perf_counter_ns()-start)/1e6
    for j,v in enumerate(x['risk']):
        assert max(float(t[j]) for t in lb)<=v+1e-12<=float(ub[j])+2e-12
    first = lambda a: next((i for i,v in enumerate(a) if v<=eps),7)
    depths = [first(lb[0]),first(list(map(max,zip(*lb)))),first(ub)]
    # A single supporting price from the no-sensing master, when feasible.
    coords = [(sum(w*int(q) for w,q in zip(p,row)),
                sum(w*Q(str(q)) for w,q in zip(p,a))) for a,row in zip(c,r)]
    result = dict(depths=depths,lower=list(map(float,lb[0])),
                  grouped=list(map(float,map(max,zip(*lb)))),upper=list(map(float,ub)),risk_ms=risk_ms)
    if min(v for v,_ in coords)>eps:
        return result
    from finagentops.simulation.cbria import hull
    chain = hull((v,k,i) for i,(v,k) in enumerate(coords))
    price = next(((a-b)/(t-u) for (u,a,_),(t,b,_) in zip(chain,chain[1:]) if t>eps), Q(0))
    tab = [[Q(str(v))+price*int(q) for v,q in zip(a,row)] for a,row in zip(c,r)]
    u = min(k+price*(v-eps) for v,k in coords)
    floor = sum(w*min(col) for w,col in zip(p,zip(*tab)))-price*eps
    old = min(u,floor+min(Q(str(t.cost)) for t in s))
    vals = [partition_bound(p,tab,s,g)-price*eps for g in groups]
    v = x['results']['full']['total']
    assert float(max(vals))<=v+1e-8 and vals[0]>=old
    result.update(stop=float(u),old=float(old),new=float(vals[0]),best=float(max(vals)),
                  certified=[old==u,vals[0]==u,max(vals)==u],price=float(price))
    return result


def run(f):
    rng = random.Random(9102)
    for line in Path('results/fg01_confirm.jsonl').read_text().splitlines():
        x = json.loads(line)
        data,_ = instance(x['x'])
        ref = x['results']['full']['total']
        result = compute(x,data)
        methods = ['fg','gate','overlap']
        timings = {m:[] for m in methods}
        runs = {}
        for _ in range(5):
            rng.shuffle(methods)
            for m in methods:
                gc.collect()
                start = time.process_time_ns()
                v = evaluate(data,x['x'][5],m,2000)
                timings[m].append((time.process_time_ns()-start)/1e6)
                assert v['status'] in ('optimal','infeasible')
                assert v['total']==ref or abs(v['total']-ref)<=1e-8
                if ref is not None:
                    assert all(pt['lower']<=ref+1e-8 and
                               (pt['upper'] is None or pt['upper']>=ref-1e-8) for pt in v['trace'])
                runs[m]=v
        print(json.dumps(dict(id=x['id'],bounds=result,runs=runs,cpu=timings)),file=f,flush=True)


if __name__=='__main__':
    resource.setrlimit(resource.RLIMIT_CPU,(180,181))
    with Path(sys.argv[1]).open('x') as f:
        run(f)
