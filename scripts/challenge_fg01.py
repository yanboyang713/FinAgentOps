"""Post-hoc comparison with fee-aware, risk-floor enhanced root frontier."""
import gc
import json
import random
import resource
import sys
from pathlib import Path
from time import perf_counter_ns

from run_fg01 import instance, evaluate, solve, evaluate_root_mixture
from finagentops.simulation.cbria import independent_block, undominated


def enhanced(data,eps):
    p,c,r,s,_ = data
    start = perf_counter_ns()
    minimum = sum(w*min(col) for w,col in zip(p,zip(*r)))
    if minimum>eps+1e-12:
        return dict(ms=(perf_counter_ns()-start)/1e6,total=None)
    block = tuple(range(2,len(s),3))
    if any(t.cost for t in s):
        mix = solve(p,c,r,s,eps,block=block,symmetry=True,adaptive='root')[0]
    else:
        drop = independent_block(p,c,r,s,block,undominated(c,r))
        order = tuple(i for i in range(len(s)) if not drop or i not in block)
        mix = solve(p,c,r,s,eps,mode='dominance',fixed=order)[0]
    ms = (perf_counter_ns()-start)/1e6
    v = evaluate_root_mixture(mix,list(map(float,p)),c,r,s)
    assert not v or v[2]<=eps+1e-9
    return dict(ms=ms,total=sum(v[:2]) if v else None)


def run(f):
    rng = random.Random(7311)
    for line in Path('results/fg01_confirm.jsonl').read_text().splitlines():
        row = json.loads(line)
        data,_ = instance(row['x'])
        ref = row['results']['full']['total']
        times = {m:[] for m in ('fg','enhanced','initial','direct','unguided')}
        for _ in range(5):
            order = list(times)
            rng.shuffle(order)
            for m in order:
                gc.collect()
                eps = row['x'][5]
                out = enhanced(data,eps) if m=='enhanced' else evaluate(data,eps,m,2000)
                assert ref==out['total'] or abs(ref-out['total'])<1e-8
                times[m].append(out['ms'])
        print(json.dumps(dict(id=row['id'],times=times)),file=f,flush=True)


if __name__=='__main__':
    resource.setrlimit(resource.RLIMIT_CPU,(180,181))
    with Path(sys.argv[1]).open('x') as f:
        run(f)
