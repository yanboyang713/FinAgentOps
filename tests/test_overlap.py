from fractions import Fraction as Q
from itertools import permutations
import random

import pytest

from finagentops.simulation.overlap import partition_bound, envelope
from finagentops.simulation.fg_cbria import optimize
from finagentops.simulation.pandora_frontier import InspectionSensor


def binary(i, row, k):
    return InspectionSensor(str(i),k,(row,tuple(1-v for v in row)))


def exact(p, table, probes, d, risk=False):
    stop = min(sum(a*w for a,w in zip(row,p)) for row in table)
    if d==0:
        return stop
    result = stop
    for i,probe in enumerate(probes):
        cost = 0 if risk else sum(p)*probe.cost
        for row in probe.likelihood:
            cost += exact([a*w for a,w in zip(row,p)],table,
                          probes[:i]+probes[i+1:],d-1,risk)
        result = min(result,cost)
    return result


def test_all_orders_and_depth_trap():
    # Smaller price per revelation need not win under a one-probe cap.
    items = [(Q(1,10),Q(1,100)),(Q(9,10),Q(1,5)),(Q(0),Q(0))]
    assert envelope(Q(1),items,1)==Q(3,10)
    for d in range(4):
        best = Q(1)
        for n in range(d+1):
            for order in permutations(items,n):
                val = Q(1)
                for q,k in order:
                    val = k+(1-q)*val
                best = min(best,val)
        assert best==envelope(Q(1),items,d)


def test_tight_erasure_and_partition_rejection():
    p = [Q(1,2)]*2
    t = [[0,1],[1,0]]
    probes = [InspectionSensor(str(i),Q(1,10),((q,0),(0,q),(1-q,1-q)))
              for i,q in enumerate([Q(1,2),Q(3,4)])]
    for d in range(3):
        for risk in [True,False]:
            assert partition_bound(p,t,probes,depth=d,risk=risk)==exact(p,t,probes,d,risk)
    with pytest.raises(ValueError):
        partition_bound(p,t,probes,[[0],[0,1]])


def test_exhaustive_conditional_bounds():
    rng = random.Random(9101)
    for _ in range(40):
        p = [Q(1,4)]*4
        c = [[rng.randrange(6) for z in p] for _ in range(4)]
        r = [[rng.randrange(2) for z in p] for _ in c]
        s = [binary(i,tuple(Q(rng.randrange(5),4) for z in p),Q(rng.randrange(4),10))
             for i in range(3)]
        t = [[v+Q(3,2)*b for v,b in zip(a,row)] for a,row in zip(c,r)]
        for d in range(4):
            for tab,risk in [(t,False),(r,True)]:
                v = exact(p,tab,s,d,risk)
                for g in [None,[[0,2],[1,3]]]:
                    assert partition_bound(p,tab,s,g,d,risk)<=v
        ref = optimize(p,c,r,s,.25,mode='cg')
        for mode in ('overlap','gate'):
            out = optimize(p,c,r,s,.25,mode=mode)
            assert out['upper']==ref['upper']
            if ref['upper'] is not None:
                assert all(x['lower']<=float(ref['upper'])+1e-10 for x in out['trace'])


def test_service_expansion_price_mixture_and_complementarity():
    c = [[1,1]]*2
    r = [[0,1],[1,0]]
    s = [binary(0,(Q(3,4),Q(1,4)),Q(1,10))]
    assert optimize([1,1],c,r,s,Q(3,8),mode='overlap')['upper']==Q(21,20)
    assert optimize([1,1],c,r,s,Q(1,2),mode='overlap')['upper']==1
    s = [binary(0,(0,0,1,1),Q(1,10)),binary(1,(0,1,0,1),Q(1,10))]
    assert optimize([1]*4,[[1,0,0,1],[0,1,1,0]],[[0]*4]*2,s,1,
                    mode='overlap')['upper']==Q(1,5)


def test_prefix_hull_against_literal_erasure_trees():
    from finagentops.simulation.overlap import relaxed_frontier, budget_value
    from finagentops.simulation.cbria import hull
    rng = random.Random(9103)
    p = [Q(2,5),Q(3,5)]

    def trees(w,s):
        out = [(sum(x*y for x,y in zip(w,row)),sum(x*y for x,y in zip(w,a)),0)
               for row,a in zip(r,c)]
        for i,t in enumerate(s):
            q = t.likelihood[0][0]
            for u,a,_ in trees(w,s[:i]+s[i+1:]):
                for j in range(3):
                    for l in range(3):
                        out.append(((1-q)*u+q*(w[0]*r[j][0]+w[1]*r[l][1]),
                                    (1-q)*a+q*(w[0]*c[j][0]+w[1]*c[l][1])+t.cost,0))
        return out

    for _ in range(25):
        r = [[rng.randrange(2) for z in p] for i in range(3)]
        c = [[rng.randrange(8) for z in p] for i in range(3)]
        probes = [InspectionSensor(str(i),Q(rng.randrange(4),10),((q,0),(0,q),(1-q,1-q)))
                  for i,q in enumerate([Q(rng.randrange(5),4) for j in range(2)])]
        chain,info,fees = relaxed_frontier(p,c,r,probes)
        ref = hull(trees(p,probes))
        assert [x[:2] for x in chain]==[x[:2] for x in ref]
        for i in range(11):
            e = Q(i,10)
            v = budget_value(chain,e)
            if v is not None:
                assert v>=budget_value(info,e)+budget_value(fees,e)


def test_nuisance_partition_and_conditional_dependence_trap():
    # A pure nuisance sensor becomes constant on each nuisance block.
    p = [1]*4
    tab = [[0,1,0,1],[1,0,1,0]]
    s = [binary(0,(0,0,1,1),Q(1,100))]
    assert partition_bound(p,tab,s)==Q(1,100)
    assert partition_bound(p,tab,s,[[0,1],[2,3]])==Q(1,2)
    assert partition_bound(p,tab,s,[[0,2],[1,3]])==0
    # Marginalizing the shared nuisance would make both probes look useless.
    s.append(binary(1,(0,1,1,0),Q(1,100)))
    assert exact([Q(1,4)]*4,tab,s,2)==Q(1,50)


def test_decimal_semantics_before_dominance_symmetry_and_screening():
    # A binary float converted to a fraction is slightly larger than 1/10.
    assert optimize([1],[[Q(.1)],[.1]],[[0],[0]],[],0)['upper']==Q(1,10)
    perfect = [binary(i,(1,0),k) for i,k in enumerate((Q(.1),.1))]
    out = optimize([1,1],[[1,0],[0,1]],[[0,0]]*2,perfect,1,mode='overlap')
    assert out['upper']==Q(1,10)
    malformed = InspectionSensor('x',0,((.5,),(.500000000001,)))
    with pytest.raises(ValueError,match='normalized'):
        optimize([1],[[1]],[[0]],[malformed],0,block=(0,))


def test_paid_depth_three_can_fail_even_with_feasible_stop():
    from finagentops.simulation.cbria import solve
    # Until all four bits are known parity remains fair on every path.
    p = [Q(1,16)]*16
    s = [binary(j,tuple((z>>j)&1 for z in range(16)),Q(1,20)) for j in range(4)]
    c = [[int(z.bit_count()%2 != a) for z in range(16)] for a in range(2)]
    r = [[0]*16]*2
    assert exact(p,c,s,3)==Q(1,2)
    assert solve(p,c,r,s,0,limit=3)[0]
    assert optimize(p,c,r,s,0,mode='overlap')['upper']==Q(1,5)
