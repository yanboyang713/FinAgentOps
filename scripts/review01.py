"""Exposed-case adversarial replay. No historical output is overwritten."""
from fractions import Fraction as Q
from functools import cache
from math import lcm
from pathlib import Path
from random import Random
from statistics import median
import gc
import json
import resource
import sys

from challenge_fg01 import enhanced
from run_fg01 import instance, evaluate, draws
from finagentops.simulation.fg_cbria import optimize


def chain(points):
    # Scan from cheap to safe, retaining exact supporting vertices.
    keep = []
    for cost,risk in sorted(set(points)):
        if keep and risk>=keep[-1][1]:
            continue
        while len(keep)>=2:
            (a,r),(b,s) = keep[-2:]
            if (cost-b)*(r-s) > (b-a)*(s-risk):
                break
            keep.pop()
        keep.append((cost,risk))
    return keep


def reference(data,eps):
    p,c,r,s,_ = data
    assert sum(p)==1
    assert all(x in (0,1) for row in r for x in row)
    r = [list(map(int,row)) for row in r]
    c = [[Q(str(x)) for x in row] for row in c]
    k = [Q(str(i.cost)) for i in s]
    unit = lcm(*(v.denominator for row in c+[k] for v in row))
    fees = [int(v*unit) for v in k]
    costs = [[int(v*unit) for v in row] for row in c]
    kernels = [tuple(tuple(Q(str(v)) for v in row) for row in i.likelihood) for i in s]
    mult = lcm(*(x.denominator for x in p))
    for rows in kernels:
        mult *= lcm(*(x.denominator for row in rows for x in row))
    cap = Q(str(eps))*mult

    @cache
    def solve(h):
        # All histories and all retained input actions, no FG cuts. A list
        # of exact Cartesian frontier sums for each remaining depth.
        w = [int(x*mult) for x in p]
        for i,y in enumerate(h):
            if y!=-1:
                w = [int(a*b) for a,b in zip(w,kernels[i][y])]
        n = h.count(-1)
        leaves = chain((sum(a*b for a,b in zip(w,u)),sum(a*b for a,b in zip(w,v)))
                       for u,v in zip(costs,r))
        candidates = [leaves.copy() for _ in range(n+1)]
        for i,y in enumerate(h):
            if y!=-1:
                continue
            left,right = (solve(h[:i]+(j,)+h[i+1:]) for j in (0,1))
            fee = fees[i]*sum(w)
            for d,(a,b) in enumerate(zip(left,right),1):
                candidates[d].extend((x+y+fee,v+t) for x,v in a for y,t in b)
        return [chain(t) for t in candidates]

    def value(t):
        for j,(c,risk) in enumerate(t):
            if risk<=cap:
                if j:
                    a,b = t[j-1]
                    c += (a-c)*(cap-risk)/(b-risk)
                return Q(c,mult*unit)
        return None

    roots = solve((-1,)*len(s))
    assert solve.cache_info().currsize==3**len(s)
    solve.cache_clear()
    return [value(t) for t in roots],[Q(t[-1][1],mult) for t in roots]


def replay(data,mix):
    p,c,r,s,_ = data
    def walk(tree,w,left):
        if tree[0]==0:
            i = tree[1]
            return sum(v*Q(str(a)) for v,a in zip(w,c[i])),sum(v*int(a) for v,a in zip(w,r[i]))
        _,i,children = tree
        assert i in left
        cost,risk = sum(w)*Q(str(s[i].cost)),0
        for y,row in enumerate(s[i].likelihood):
            q = [a*Q(str(b)) for a,b in zip(w,row)]
            if sum(q):
                v,t = walk(dict(children)[y],q,left-{i})
                cost += v
                risk += t
        return cost,risk
    assert sum(x for x,_ in mix)==1 and min(x for x,_ in mix)>=0
    return tuple(sum(x*v for x,v in zip((w for w,_ in mix),col))
                 for col in zip(*(walk(t,p,set(range(len(s)))) for _,t in mix)))


def audit(row,data):
    eps = Q(str(row['x'][5]))
    values,risks = reference(data,eps)
    assert all(abs(float(a)-b)<1e-12 for a,b in zip(risks,row['risk']))
    for m,res in row['results'].items():
        ref = values[int(m[3:]) if m.startswith('cap') else -1]
        assert res['total']==ref or abs(res['total']-float(ref))<1e-8
        if ref is not None:
            assert res['risk']<=float(eps)+1e-9
            assert abs(res['operating']+res['fees']-float(ref))<1e-8
            for t in res.get('trace',[]):
                assert t['lower']<=float(ref)+1e-8
                assert t['upper'] is None or t['upper']>=float(ref)-1e-8
    verified = {}
    for m in ('fg','overlap'):
        out = optimize(*data[:4],eps,mode=m,block=(2,5))
        assert out['upper']==values[-1]
        if values[-1] is None:
            assert out['status']=='infeasible'
        else:
            cost,risk = replay(data,out['mix'])
            assert risk<=eps and cost==out['lower']==values[-1]
            verified[m]=str(risk)
    return dict(values=list(map(str,values)),risks=list(map(str,risks)),verified=verified)


def benchmark(row,data,rng):
    algs = ['fg','overlap','enhanced','direct','cap3']
    times = {m:[] for m in algs}
    for _ in range(5):
        rng.shuffle(algs)
        for m in algs:
            gc.collect()
            eps = row['x'][5]
            out = enhanced(data,eps) if m=='enhanced' else evaluate(data,eps,m,2000)
            ref = row['results']['cap3' if m=='cap3' else 'full']['total']
            assert out.get('status') not in ('bounded','unresolved')
            assert out['total']==ref or abs(out['total']-ref)<1e-8
            times[m].append(out['ms'])
    return times


def main(mode,path):
    resource.setrlimit(resource.RLIMIT_CPU,(180,181))
    rows = list(map(json.loads,Path('results/fg01_confirm.jsonl').read_text().splitlines()))
    assert [x['x'] for x in rows]==list(map(list,draws('confirm')))
    rng = Random(9137)
    with Path(path).open('x') as f:
        for row in rows:
            data,_ = instance(row['x'])
            result = audit(row,data) if mode=='audit' else benchmark(row,data,rng)
            print(json.dumps(dict(id=row['id'],**result)),file=f,flush=True)


if __name__=='__main__':
    if sys.argv[1]=='summary':
        rows = list(map(json.loads,Path(sys.argv[2]).read_text().splitlines()))
        assert len(rows)==64
        for m in ('fg','overlap','enhanced','direct','cap3'):
            t = [median(x[m]) for x in rows]
            print(m,sum(t),median(t),max(t),sum(v<median(x['enhanced']) for x,v in zip(rows,t)))
    else:
        assert sys.argv[1] in ('audit','timing')
        main(*sys.argv[1:])
