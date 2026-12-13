"""CPU-only benchmark. Run from repository root with PYTHONPATH=src."""
import gc
import json
import random
import resource
import sys
import time
import tracemalloc
from dataclasses import replace
from pathlib import Path

from finagentops.simulation.fg_cbria import optimize
from run_cert03 import design, solve, evaluate_root_mixture
from run_cert01 import inputs, measure
from audit_cert03 import floors


def instance(x):
    pat,dl,p,rho,pn,eps,fee,k = x
    start = time.perf_counter_ns()
    prior,c,r,base,slots = inputs((pat,dl,p,rho,pn,.6,fee),3)
    s = []
    for i in range(k):
        q = [.6,.75,.9,.8][i//3]
        b = base[i%3]
        rows = tuple(tuple(q if t>.5 else round(1-q,2) for t in row) for row in b.likelihood)
        s.append(replace(b,name=str(i),likelihood=rows))
    return (prior,c,r,s,slots),(time.perf_counter_ns()-start)/1e6


def evaluate(data,eps,m,budget):
    p,c,r,s,slots = data
    block = tuple(range(2,len(s),3))
    start = time.perf_counter_ns()
    if m.startswith('cap') or m in ('static','adaptive','initial','full','raw'):
        mix,h,_,_ = solve(p,c,r,s,eps,mode={'full':'dominance','raw':'raw'}.get(m,'screen'),
            limit=int(m[3:]) if m.startswith('cap') else None,
            symmetry=True,block=block,adaptive={'initial':'root','adaptive':True}.get(m,False))
        out = dict(ms=(time.perf_counter_ns()-start)/1e6,nodes=h,
                   status='solved' if mix else 'empty')
    else:
        out = optimize(p,c,r,s,eps,mode=m,block=block,budget_ms=budget)
        mix = out.pop('mix')
        out['lower'] = float(out['lower'])
        if out['upper'] is not None:
            out['upper'] = float(out['upper'])
    v = evaluate_root_mixture(mix,list(map(float,p)),c,r,s)
    out['total'] = None
    if v:
        assert v[2]<=eps+1e-9 and abs(sum(v[4].values())-1)<1e-9
        out.update(total=v[0]+v[1],operating=v[0],fees=v[1],risk=v[2],count=v[3],
                   rent=.2*sum(w*sum(slots[a]) for a,w in v[4].items()))
        assert abs(out.get('upper',out['total'])-out['total'])<1e-8
    return out


def draws(split):
    if split=='dev':
        for line in Path('results/cert03_locked.jsonl').read_text().splitlines():
            yield json.loads(line)['params']
        return
    rng = random.Random({'validation':7201,'confirm':7202}[split])
    for _ in range(12 if split=='validation' else 64):
        yield (rng.choice(['two_chains','independent_tasks']),rng.choice([1.25,2.5]),
               rng.randint(10,30)/100,rng.randint(0,50)/100,rng.randint(10,30)/100,
               rng.choice([0,.025,.05,.075,.1,.15,.2,.3]),rng.choice([0,.05,.2,1]),6)


def batch(split,path):
    resource.setrlimit(resource.RLIMIT_CPU,(300,301))
    rng = random.Random(7203)
    with Path(path).open('x') as f:
        for i,x in enumerate(draws(split)):
            data,build = instance(x)
            methods = ['initial','full','static','adaptive','cap0','cap1','cap2','cap3','cap4',
                       'fg','cg','direct','root','every','fixed','unguided','noscreen','plain','single_step']
            rng.shuffle(methods)
            results = {}
            for m in methods:
                gc.collect()
                results[m] = evaluate(data,x[5],m,2000)
            ref = results['full']['total']
            for m,out in results.items():
                if not m.startswith('cap') and out['status'] not in ('bounded','unresolved'):
                    assert ref==out['total'] or abs(ref-out['total'])<1e-8,(x,m,out)
                if ref is not None:
                    for pt in out.get('trace',[]):
                        assert pt['lower']<=ref+1e-8 and (pt['upper'] is None or pt['upper']>=ref-1e-8)
            t = time.perf_counter_ns()
            risk = floors(data)
            audit = (time.perf_counter_ns()-t)/1e6
            assert (ref is not None)==(risk[-1]<=x[5]+1e-12)
            print(json.dumps(dict(id=i,x=x,build=build,audit=audit,risk=risk,results=results)),
                  file=f,flush=True)


if __name__=='__main__':
    batch(*sys.argv[1:])
