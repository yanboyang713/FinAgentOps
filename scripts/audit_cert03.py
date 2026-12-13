"""Independent minimum-risk recursion with exact rational masses, ignoring fees."""
import json
import resource
import sys
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from run_cert03 import design


def floors(data):
    p,_,r,s,_ = data
    bad = {tuple(z for z,v in enumerate(row) if v) for row in r}
    assert all(v in (0,1) for row in r for v in row)
    kernels = [tuple(tuple(map(Fraction,row)) for row in probe.likelihood) for probe in s]

    @lru_cache(None)
    def visit(h):
        weights = list(p)
        for i,y in h:
            weights = [x*w for x,w in zip(kernels[i][y],weights)]
        stop = min(sum(weights[z] for z in indices) for indices in bad)
        best = [stop]*(1+len(s)-len(h))
        for i in set(range(len(s)))-dict(h).keys():
            left,right = [visit(tuple(sorted((*h,(i,y))))) for y in range(2)]
            for d,(a,b) in enumerate(zip(left,right),1):
                best[d] = min(best[d],a+b)
        return best
    result = list(map(float,visit(())))
    visit.cache_clear()
    return result


if __name__=='__main__':
    resource.setrlimit(resource.RLIMIT_CPU,(120,121))
    with Path(sys.argv[1]).open('x') as f:
        for line in Path('results/cert03_locked.jsonl').read_text().splitlines():
            x = json.loads(line)
            v = floors(design(x['params']))
            for m,d in [('two',2),('adaptive',6)]:
                assert (v[d]<=x['params'][5]+1e-12)==(x['rows'][m]['total'] is not None)
            print(json.dumps(dict(params=x['params'],risk=v)),file=f,flush=True)
