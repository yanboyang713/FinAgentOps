"""CERT-01 paired CPU benchmark. Run with PYTHONPATH=src."""
import itertools
import json
import random
import resource
import sys
import time
import tracemalloc
from dataclasses import replace
from fractions import Fraction as F
from pathlib import Path

from finagentops.simulation.cbria import solve
from finagentops.simulation.joint_resource_voi import (
    enumerate_actions, objective_profile_representatives, binary_factor_sensors)
from finagentops.simulation.pandora_frontier import InspectionSensor
from finagentops.simulation.pandora_price_search import solve_risk_constrained_pandora
from run_joint_resource_opportunity_screen import _problem
from run_joint_resource_chance_screen import evaluate_root_mixture, frontier_outcome

ROOT = Path(__file__).resolve().parents[1]
BASE = json.loads((ROOT/'configs/joint_resource_voi/opportunity_screen_20261212.json').read_text())
EPS = .1


def inputs(params, count):
    pattern, deadline, p, corr, pn, accuracy, fee = params
    problem = _problem(BASE, *params[:5])
    problem = replace(problem, choose_provisioning=True, sites=tuple(
        replace(s, slots=2, provisioning_cost_per_slot=.2) for s in problem.sites))
    m = enumerate_actions(problem)
    reps = objective_profile_representatives(m.costs, m.violations)
    p, corr, pn = map(lambda x: F(str(x)), (p, corr, pn))
    both = p*p + corr*p*(1-p)
    pair = [1-2*p+both, p-both, both]
    prior = [pair[a+b]*(pn if n else 1-pn)
             for a,b,n in (w.degraded_bits for w in problem.worlds)]
    assert max(abs(float(x)-w.probability) for x,w in zip(prior,problem.worlds)) < 1e-12
    sensors = [InspectionSensor(s.name,s.fee,s.likelihood)
               for s in binary_factor_sensors(problem.worlds,accuracy,fee)]
    sensors.extend(replace(sensors[2],name=f"link{i}") for i in range(3,count))
    return (prior, *[[t[i] for i in reps] for t in (m.costs,m.violations)], sensors,
            [m.provisioned_slots[i] for i in reps])


def measure(data, method, memory=False):
    p,c,r,s,slots = data
    pf = list(map(float,p))
    names = tuple(range(len(c)))
    if memory:
        tracemalloc.start()
    start = time.process_time_ns()
    if method == 'rbrp':
        ref = solve_risk_constrained_pandora(
            pf, [pf]*len(p), names, list(zip(*c)), list(zip(*r)), s, 1, EPS,
            relative_duality_gap=1e-9)
        result = ref.policy_mixture,ref.belief_states_evaluated,names,{}
    elif method == 'oracle':
        ref = frontier_outcome(pf,names,c,r,s,EPS)
        result = ref.randomized_policy_mixture,ref.expanded_information_states,names,{}
    elif method == 'fixed':
        candidates = [solve(p,c,r,s,EPS,mode='dominance',fixed=sub)
                      for k in range(len(s)+1) for sub in itertools.combinations(range(len(s)),k)]
        def value(item):
            v = evaluate_root_mixture(item[0],pf,c,r,s)
            return sum(v[:2]) if v else float('inf')
        best = min(candidates,key=value)
        result = best[0],sum(x[1] for x in candidates),best[2],{}
    else:
        mode = {'exchange':'dominance','single':'dominance','none':'dominance','block_only':'screen','block':'screen'}.get(method,method)
        result = solve(p,c,r,s,EPS,mode=mode,limit={'single':1,'none':0}.get(method),
                       symmetry=len(s)>3 and method in ('exchange','block'),
                       block=tuple(range(2,len(s))) if method in ('block','block_only') else ())
    elapsed = (time.process_time_ns()-start)/1e6
    peak = tracemalloc.get_traced_memory()[1] if memory else None
    if memory:
        tracemalloc.stop()
    mix,n,actions,deleted = result
    v = evaluate_root_mixture(mix,pf,c,r,s)
    out = dict(method=method,ms=elapsed,peak_bytes=peak,histories=n,actions=len(actions),
               removed=sorted(deleted),total=None)
    if v:
        assert v[2] <= EPS+1e-9 and abs(sum(v[4].values())-1)<1e-9
        out.update(total=sum(v[:2]),operating=v[0],fee=v[1],risk=v[2],probes=v[3],
                   rent=.2*sum(w*sum(slots[a]) for a,w in v[4].items()))
    return out


def run(split):
    resource.setrlimit(resource.RLIMIT_CPU,(300,301))
    d = BASE['design']
    grid = list(itertools.product(*[d[k] for k in ('patterns','deadlines',
        'site_degradation_probability','site_degradation_correlation',
        'network_degradation_probability','binary_sensor_accuracy','inspection_fee')]))
    rng = random.Random(730921)
    if split == 'scale':
        grid = [x for x in grid if x[2:] == (.1,0,.1,.85,.05)]
    elif split == 'fresh':
        grid = [(rng.choice(d['patterns']),rng.choice(d['deadlines']),
                 *[rng.randint(a,b)/100 for a,b in [(10,30),(0,50),(10,30),(60,100),(0,100)]])
                for _ in range(48)]
    elif split != 'dev':
        raise ValueError(split)
    with Path(sys.argv[2]).open('x') as f:
        for i,x in enumerate(grid):
            for k in (range(3,7) if split=='scale' else [3]):
                data = inputs(x,k)
                methods = ['raw','dominance','screen','block']
                if split=='scale':
                    methods.append('exchange')
                else:
                    methods += ['oracle','none','fixed','single','rbrp']
                rng.shuffle(methods)
                rows = {m:measure(data,m) for m in methods}
                if split=='scale':
                    for m in methods:
                        rows[m]['peak_bytes'] = measure(data,m,True)['peak_bytes']
                for m in ['dominance','screen','block','exchange','oracle']:
                    if m in rows:
                        a,b = rows[m]['total'],rows['raw']['total']
                        assert a==b or (None not in (a,b) and abs(a-b)<1e-8), (x,m,a,b)
                print(json.dumps(dict(id=i,params=x,k=k,results=rows)),file=f,flush=True)


if __name__ == '__main__':
    run(sys.argv[1])
