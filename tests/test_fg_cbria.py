import random
from fractions import Fraction as Q

import pytest

from finagentops.simulation.cbria import solve
from finagentops.simulation.fg_cbria import optimize
from finagentops.simulation.pandora_frontier import InspectionSensor


def probe(i,row,k):
    return InspectionSensor(str(i),k,(row,tuple(1-x for x in row)))


def test_exact_lottery_and_limits():
    p,c,r,s = [1],[[0],[2]],[[1],[0]],[]
    out = optimize(p,c,r,s,.25)
    assert out['upper']==out['lower']==Q(3,2)
    assert len(out['mix'])==2
    assert optimize(p,c,r,s,.25,max_rounds=0)['status']=='bounded'
    assert optimize(p,c[:1],r[:1],s,.25,budget_ms=0)['status']=='unresolved'
    assert optimize(p,c[:1],r[:1],s,.25)['status']=='infeasible'


def test_parity_and_feasibility_witness():
    s = [probe(0,(1,1,0,0),.1),probe(1,(1,0,1,0),.1)]
    c = [[0,1,1,0],[1,0,0,1]]
    p = [.25]*4
    result = optimize(p,c,[[0]*4]*2,s,0)
    assert result['upper']==Q(1,5)==result['lower']
    first = optimize(p,c,c,s,0,max_rounds=0)
    assert first['upper']==Q(1,5) and first['status']=='bounded'
    assert optimize(p,c,c,s[:1],0)['status']=='infeasible'


def test_bounds_and_policy_against_exhaustive_frontier():
    rng = random.Random(7101)
    for _ in range(100):
        p = [.25]*4
        c = [[rng.randrange(5) for z in p] for _ in range(4)]
        r = [[rng.randrange(2) for z in p] for _ in c]
        s = [probe(i,tuple(rng.choice([0,.25,.5,.75,1]) for z in p),
                   rng.choice([0,.1,1])) for i in range(3)]
        eps = rng.choice([0,.1,.25,.5,1])
        ref = solve(p,c,r,s,eps,mode='raw')[0]

        def replay(t,z,k):
            if t[0]==0:
                return (c,r)[k][t[1]][z]
            sensor = s[t[1]]
            return (0 if k else sensor.cost)+sum(sensor.likelihood[y][z]*replay(b,z,k)
                                                for y,b in t[2])

        def value(mix,k):
            return sum(float(w)*b*replay(t,z,k) for w,t in mix for z,b in enumerate(p))

        for mode in ['fg','cg','every','unguided','root','fixed','direct']:
            out = optimize(p,c,r,s,eps,mode=mode)
            if not ref:
                assert out['status']=='infeasible'
                continue
            v = value(ref,0)
            assert out['status']=='optimal'
            assert float(out['lower'])==pytest.approx(v)
            assert value(out['mix'],0)==pytest.approx(v)
            assert value(out['mix'],1)<=eps+1e-10
            for point in out['trace']:
                assert point['lower']<=v+1e-10
                assert point['upper'] is None or point['upper']>=v-1e-10


def test_free_signals_with_mixed_risk_and_irrelevant_block():
    p = [1,1,1,1]
    c = [[0,0,4,4],[1]*4]
    r = [[0,0,1,1],[0]*4]
    s = [probe(0,(.75,.75,.25,.25),0),probe(1,(1,0,1,0),0)]
    for m in ('fg','plain','single_step','noscreen','uncached','nosym'):
        assert optimize(p,c,r,s,.1,mode=m,block=(1,))['upper']==1


def test_conflict_and_joint_nuisance():
    from finagentops.simulation.conflict_depth import conflict_curve,fee_floor
    r = [[0,0,1,1],[1,1,0,0]]
    p = [1]*4
    s = [probe(i,(a,a,1-a,1-a),.1) for i,a in enumerate([.75,.75,.625,.625])]
    j = conflict_curve(p,r,s)
    assert j==[Q(1,2),Q(1,4),Q(1,4),Q(13,64),Q(13,64)]
    assert fee_floor(j,[.1]*4,.25)==Q(1,20)
    # Individually independent, jointly identifying by parity.
    assert conflict_curve(p,r,[probe(1,(0,1,0,1),0),probe(2,(0,1,1,0),0)]) is None
    assert conflict_curve(p,r,[])==[Q(1,2)]


def test_unequal_conflict_and_fee_bound():
    from finagentops.simulation.conflict_depth import conflict_curve,fee_floor
    r = [[1,1,0,0],[1,0,1,0]]
    p = [1,2,3,4]
    s = [probe(0,(0,.75,.25,0),.2),probe(1,(1,.5,.5,0),.1)]
    curve = conflict_curve(p,r,s)
    assert curve==[Q(3,10),Q(9,40),Q(9,40)]
    out = optimize(p,[[0]*4]*2,r,s,.25)
    assert 0<fee_floor(curve,[.2,.1],.25)<=out['upper']
