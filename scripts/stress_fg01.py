"""Exploratory cases only. See TASK_QUEUE FG-02."""
import gc
import itertools
import json
import resource
import sys
import time
import tracemalloc
from dataclasses import replace
from pathlib import Path

from run_fg01 import instance, evaluate, draws, floors, solve, evaluate_root_mixture
from run_cert01 import BASE, _problem, enumerate_actions, objective_profile_representatives
from finagentops.simulation.joint_resource_voi import Task


def altered(x, workers=2, slots=2, speed=1, bandwidth=1, accuracy=0):
    prior,_,_,s,_ = instance(x)[0]
    s = [replace(t,likelihood=tuple(tuple(round(v+(accuracy if v>.5 else -accuracy),4)
                                         for v in row) for row in t.likelihood)) for t in s]
    start = time.perf_counter_ns()
    model = _problem(BASE,*x[:5])
    tasks = tuple(Task(f'w{i}_t{j}', f'w{i}',1.) for i in range(workers) for j in (0,1))
    model = replace(model, tasks=tasks, choose_provisioning=True,
                    sites=tuple(replace(t,slots=slots,throughput=t.throughput*speed,
                                        provisioning_cost_per_slot=.2) for t in model.sites),
                    edges=tuple((f'w{i}_t0',f'w{i}_t1',.2) for i in range(workers))
                          if x[0]=='two_chains' else (),
                    deadlines=tuple((f'w{i}',x[1]) for i in range(workers)),
                    late_penalties=tuple((f'w{i}',2.) for i in range(workers)),
                    base_network_bandwidth=model.base_network_bandwidth*bandwidth)
    m = enumerate_actions(model, max_tasks=6)
    reps = objective_profile_representatives(m.costs,m.violations)
    return (prior,*[[t[i] for i in reps] for t in (m.costs,m.violations)],s,
            [m.provisioned_slots[i] for i in reps]),len(m.costs),len(reps),(time.perf_counter_ns()-start)/1e6


def fixed(data,eps):
    p,c,r,s,_ = data
    best = None
    t = time.perf_counter_ns()
    for n in range(len(s)+1):
        for subset in itertools.combinations(range(len(s)),n):
            mix = solve(p,c,r,s,eps,mode='dominance',fixed=subset)[0]
            v = evaluate_root_mixture(mix,list(map(float,p)),c,r,s)
            if v:
                assert v[2]<=eps+1e-9
                cost = v[0]+v[1]
                if best is None or cost<best:
                    best = cost
    return dict(total=best,ms=(time.perf_counter_ns()-t)/1e6)


def batch(f):
    def save(**x):
        print(json.dumps(x),file=f,flush=True)

    seeds = [('independent_tasks',1.25,.15,.22,.3,.1,.09,6),
             ('independent_tasks',1.25,.29,.18,.11,.2,.75,6),
             ('two_chains',2.5,.1,0,.1,.1,.05,6)]
    for i,x in enumerate(seeds[:2]):
        for factor in ('base','p','corr','deadline','speed','bandwidth','accuracy','budget'):
            for sign in ([0] if factor=='base' else [-1,1]):
                z = list(x)
                kw = {}
                if factor in ('speed','bandwidth'):
                    kw[factor] = 1+.05*sign
                if factor=='accuracy':
                    kw[factor] = .02*sign
                if factor in ('p','corr','deadline','budget'):
                    j,step = dict(p=(2,.01),corr=(3,.05),deadline=(1,.0625),budget=(5,.005))[factor]
                    z[j] = round(z[j]+step*sign,5)
                data,_,_,_ = altered(z,**kw)
                save(test='perturb',i=i,x=z,change=factor,sign=sign,risk=floors(data))
    for w,b in itertools.product((1,2,3),(1,2)):
        x = seeds[2]
        data,n,r,ms = altered(x,workers=w,slots=b)
        save(test='resource',w=w,b=b,raw=n,reps=r,build=ms,
             fg=evaluate(data,x[5],'fg',1000),initial=evaluate(data,x[5],'initial',1000))
    for x in draws('validation'):
        data,_ = instance(x)
        results = {}
        for m in ('initial','fg','cg','direct','cap3'):
            gc.collect()
            tracemalloc.start()
            out = evaluate(data,x[5],m,5000)
            out['peak'] = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            results[m] = out
        results['fixed_set'] = fixed(data,x[5])
        save(test='memory',x=x,results=results)
    for i,x in enumerate(seeds):
        for k in [3,4,6,8,10,12]:
            z = (*x[:-1],k)
            data,_ = instance(z)
            methods = ['fg','direct','cap3']
            if k<=8:
                methods.append('initial')
            if k<=6:
                methods += ['uncached','raw']
            row = {m:evaluate(data,z[5],m,1000) for m in methods}
            save(test='scale',i=i,x=z,results=row)
        p,c,r,s,u = instance(x)[0]
        repeated = s[:3]+[replace(t,name='copy'+t.name) for t in s[:3]]
        save(test='symmetry',i=i,results={m:evaluate((p,c,r,repeated,u),x[5],m,1000)
                                          for m in ('fg','nosym','initial')})


if __name__=='__main__':
    resource.setrlimit(resource.RLIMIT_CPU,(300,301))
    with Path(sys.argv[1]).open('x') as f:
        batch(f)
