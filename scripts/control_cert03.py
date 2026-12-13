"""Exploratory timing control and post-hoc exact three-purchase comparator."""
import gc
import json
import random
import resource
import sys
import time
import tracemalloc
from dataclasses import replace
from pathlib import Path

from run_cert03 import design, measure, solve, evaluate_root_mixture


def depth_three(data,eps):
    p,c,r,s,_ = data
    start = time.process_time_ns()
    mix,h,_,_ = solve(p,c,r,s,eps,mode='screen',block=tuple(range(2,len(s),3)),
                      symmetry=True,limit=3)
    ms = (time.process_time_ns()-start)/1e6
    v = evaluate_root_mixture(mix,list(map(float,p)),c,r,s)
    if v:
        assert v[2]<=eps+1e-9
    return dict(ms=ms,h=h,total=sum(v[:2]) if v else None)


def run(f):
    rng = random.Random(9475)
    for name in ['validation','locked']:
        for line in Path(f'results/cert03_{name}.jsonl').read_text().splitlines():
            x = json.loads(line)
            data = design(x['params'])
            if name=='validation':
                data[3][:] = [replace(s,cost=[.05,.2,1][i%3]) for i,s in enumerate(data[3])]
            eps = x['params'][5]
            ref = x['rows']['full']['total']
            cap = depth_three(data,eps)
            assert ref==cap['total'] or cap['total']>=ref-1e-8
            methods = ['initial','adaptive','static']
            times = {m:[] for m in methods}
            peak = {}
            for _ in range(5):
                rng.shuffle(methods)
                for m in methods:
                    gc.collect()
                    v = measure(data,eps,m)
                    assert ref==v['total'] or abs(ref-v['total'])<1e-8
                    times[m].append(v['ms'])
            if name=='validation':
                for m in methods:
                    gc.collect()
                    tracemalloc.start()
                    measure(data,eps,m)
                    peak[m] = tracemalloc.get_traced_memory()[1]
                    tracemalloc.stop()
            print(json.dumps(dict(split=name,params=x['params'],cap=cap,ref=ref,times=times,
                                  peak=peak)),file=f,flush=True)


if __name__=='__main__':
    resource.setrlimit(resource.RLIMIT_CPU,(180,181))
    with Path(sys.argv[1]).open('x') as f:
        run(f)
