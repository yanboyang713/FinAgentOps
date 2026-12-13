"""Post-selection challenger. Only the 64 already exposed cases."""
import gc
import json
import random
import resource
import sys
from pathlib import Path
from statistics import median
from time import perf_counter_ns
from challenge_fg01 import enhanced
from run_fg01 import evaluate,instance


def shallow(data,eps):
    p,_,r,s,_ = data
    if not any(t.cost for t in s):
        return enhanced(data,eps),'free'
    if sum(w*min(col) for w,col in zip(p,zip(*r)))>eps+1e-12:
        return {'total':None},'floor'
    v = evaluate(data,eps,'cap3',None)
    if v['total'] is None:
        return enhanced(data,eps),'fallback'
    return v,'cap'


def run(f):
    rng = random.Random(9138)
    for line in Path('results/fg01_confirm.jsonl').read_text().splitlines():
        row = json.loads(line)
        x = row['x']
        d,_ = instance(x)
        ref = row['results']['full']['total']
        t = {m:[] for m in ('shallow','enhanced','overlap')}
        for _ in range(5):
            order = list(t)
            rng.shuffle(order)
            for m in order:
                gc.collect()
                start = perf_counter_ns()
                if m=='shallow':
                    out,branch = shallow(d,x[5])
                elif m=='enhanced':
                    out = enhanced(d,x[5])
                else:
                    out = evaluate(d,x[5],m,2000)
                t[m].append((perf_counter_ns()-start)/1e6)
                assert out.get('status') not in ('bounded','unresolved')
                assert out['total']==ref or abs(out['total']-ref)<1e-8
        print(json.dumps(dict(id=row['id'],branch=branch,times=t)),file=f,flush=True)


if __name__=='__main__':
    path = Path(sys.argv[1])
    if len(sys.argv)==2:
        resource.setrlimit(resource.RLIMIT_CPU,(180,181))
        with path.open('x') as f:
            run(f)
    rows = list(map(json.loads,path.read_text().splitlines()))
    assert len(rows)==64
    for b in (None,'free','floor','fallback','cap'):
        a = [r['times'] for r in rows if b is None or r['branch']==b]
        if a:
            for m in a[0]:
                x = [median(t[m]) for t in a]
                print(b,len(x),m,sum(x),median(x),max(x),
                      sum(v<median(t['enhanced']) for t,v in zip(a,x)))
