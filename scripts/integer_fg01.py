"""All-depth integer Bellman control for the binary hundredth-grid experiments."""
from functools import lru_cache
from math import lcm
import gc
import json
import random
import resource
import sys
from pathlib import Path
from time import perf_counter_ns

from run_fg01 import instance
from finagentops.simulation.conflict_depth import conflict_curve


def integer_dp(p,r,s):
    scale = lcm(*(x.denominator for x in p))*100**len(s)
    base = tuple(int(x*scale) for x in p)
    sets = {frozenset(i for i,v in enumerate(row) if v) for row in r}
    bad = [a for a in sets if not any(b<a for b in sets)]
    if len(bad)==1:
        return [sum(base[i] for i in bad[0])/scale]*(1+len(s))
    kernel = [tuple(round(x*100) for x in t.likelihood[0]) for t in s]
    assert all(k/100==x for t,row in zip(s,kernel) for k,x in zip(row,t.likelihood[0]))

    @lru_cache(None)
    def visit(w,left):
        val = [min(sum(w[i] for i in a) for a in bad)]*(1+len(left))
        for i in left:
            a = tuple(k*(v//100) for k,v in zip(kernel[i],w))
            b = tuple(v-u for u,v in zip(a,w))
            rest = tuple(j for j in left if j!=i)
            for d,(u,v) in enumerate(zip(visit(a,rest),visit(b,rest)),1):
                val[d] = min(val[d],u+v)
        return val
    curve = visit(base,tuple(range(len(s))))
    visit.cache_clear()
    return [x/scale for x in curve]


if __name__=='__main__':
    resource.setrlimit(resource.RLIMIT_CPU,(120,121))
    rng = random.Random(7320)
    with Path(sys.argv[1]).open('x') as f:
        for line in Path('results/fg01_confirm.jsonl').read_text().splitlines():
            x = json.loads(line)
            p,_,r,s,_ = instance(x['x'])[0]
            times = {'integer_dp':[],'conflict_curve':[]}
            for _ in range(5):
                methods = [integer_dp,conflict_curve]
                rng.shuffle(methods)
                for fn in methods:
                    gc.collect()
                    start = perf_counter_ns()
                    j = fn(p,r,s)
                    times[fn.__name__].append((perf_counter_ns()-start)/1e6)
                    assert len(j)==7 and max(abs(a-float(b)) for a,b in zip(x['risk'],j))<1e-12
            print(json.dumps(dict(id=x['id'],times=times)),file=f,flush=True)
