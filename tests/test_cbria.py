import itertools
import random

import pytest

from finagentops.simulation.cbria import solve
from finagentops.simulation.pandora_frontier import InspectionSensor, solve_pandora_frontier


def sensor(name, row, fee=0):
    return InspectionSensor(name, fee, (row, tuple(1-x for x in row)))


def replay(mix, p, c, r, sensors):
    def walk(tree, z):
        tag, i, *tail = tree
        if tag == 0:
            return c[i][z], r[i][z]
        cost, risk = sensors[i].cost, 0
        for y, child in tail[0]:
            a, b = walk(child, z)
            cost += sensors[i].likelihood[y][z]*a
            risk += sensors[i].likelihood[y][z]*b
        return cost, risk
    return tuple(sum(w*b*walk(t,z)[k] for w,t in mix for z,b in enumerate(p))
                 for k in (0,1))


def test_random_stress():
    rng = random.Random(20261213)
    for _ in range(100):
        p = [rng.randint(1, 5) for z in range(4)]
        p = [x/sum(p) for x in p]
        c = [[rng.randrange(10) for z in p] for a in range(3)]
        r = [[rng.choice([0,.25,1]) for z in p] for a in c]
        s = [sensor(str(i), tuple(rng.choice([0,.5,1]) for z in p), rng.choice([0,.25]))
             for i in range(2)]
        ref = solve_pandora_frontier(p, range(3), list(zip(*c)), list(zip(*r)), s, .3)
        mix = solve(p,c,r,s,.3)[0]
        assert bool(mix) == (ref.randomized_cost is not None)
        if mix:
            cost, risk = replay(mix,p,c,r,s)
            assert cost == pytest.approx(ref.randomized_cost, abs=1e-9)
            assert risk <= .300000001


def test_xor_and_randomization():
    p = [.25]*4
    s = [sensor("a",(1,1,0,0),.1),sensor("b",(1,0,1,0),.1)]
    c = [[0,1,1,0],[1,0,0,1]]
    r = [[0]*4]*2
    mix, _, _, dropped = solve(p,c,r,s,0)
    assert not dropped
    assert replay(mix,p,c,r,s)[0] == pytest.approx(.2)
    assert replay(solve(p,c,r,s,0,limit=1)[0],p,c,r,s)[0] == .5
    c, r = [[0]*4,[2]*4], [[1]*4,[0]*4]
    mix, _, _, dropped = solve(p,c,r,s,.5)
    assert len(dropped) == 2
    assert replay(mix,p,c,r,s) == (1,.5)


def test_fee_threshold_and_correlated_proxy():
    c, r = [[0,1],[1,0]], [[0,0]]*2
    for fee in (.49,.5):
        s = [sensor("x",(1,0),fee)]
        assert bool(solve([.5,.5],c,r,s,1)[3]) == (fee == .5)
    s = [sensor("x",(1,1,0,0)),sensor("y",(1,0,1,0),2)]
    c = [[0,1,0,1],[1,0,1,0]]
    assert 0 not in solve([.4,.1,.1,.4],c,[[0]*4]*2,s,1)[3]


def test_block_and_independent_tree_enumeration():
    p = [.25]*4
    c = [[0,0,2,2],[1]*4]
    r = [[0,0,1,1],[0]*4]
    s = [sensor("x",(.75,.75,.25,.25),.1),sensor("y",(1,0,1,0)),sensor("z",(1,0,1,0))]
    assert set(solve(p,c,r,s,.1,block=(1,2))[3]) == {1,2}
    # Enumerate all two-probe trees including both orders and all early stops.
    def trees(left):
        yield (0,0)
        yield (0,1)
        for i in left:
            for a,b in itertools.product(trees(left-{i}), repeat=2):
                yield (1,i,((0,a),(1,b)))
    points = [replay([(1,t)],p,c,r,s) for t in trees({0,1})]
    values = [v for v,x in points if x<=.1]
    values += [v+(w-v)*(.1-x)/(y-x) for v,x in points for w,y in points if x<.1<y]
    assert replay(solve(p,c,r,s[:2],.1)[0],p,c,r,s)[0] == pytest.approx(min(values))


def test_exchangeable_witness_and_risk_boundary():
    from finagentops.simulation.cbria import select
    assert select([(.1, 2.74, 'x'), (.1+1e-16, 2.64, 'y')], .1) == ((1., 'y'),)
    s = [sensor(str(i), (.8,.2),.01) for i in range(4)]
    data = [.5,.5], [[0,1],[1,0]], [[0,1],[0,0]], s
    full, n, *_ = solve(*data,.1)
    sym, k, *_ = solve(*data,.1,symmetry=True)
    assert k == 15 < n
    assert replay(sym,*data) == pytest.approx(replay(full,*data))


def test_conditional_stopping_and_conflicting_service():
    p = [.5,.5]
    c = [[0,1],[1,0]]
    r = [[0,0]]*2
    s = [sensor('noisy',(.9,.1),.01),sensor('exact',(1,0),.2)]
    d = {}
    mix = solve(p,c,r,s,.1,adaptive=True,diagnostics=d)[0]
    assert d['root']==0 and d['interior']>0
    assert replay(mix,p,c,r,s)[0] == pytest.approx(.11)
    # Tiny cost gap cannot justify stopping when only the probe makes risk feasible.
    assert solve(p,[[0,0]]*2,c,s[1:],0,adaptive=True)[0]
    assert not solve(p,[[0,0]]*2,c,[],0,adaptive=True)[0]


def test_adaptive_random_replay():
    rng = random.Random(9471)
    for _ in range(80):
        p = [.25]*4
        c = [[rng.randrange(6) for _ in p] for _ in range(4)]
        r = [[0]*4]+[[rng.randrange(2) for _ in p] for _ in range(3)]
        s = [sensor(str(i),tuple(rng.choice([0,.3,.8,1]) for _ in p),
                    rng.choice([0,.2,1,3])) for i in range(3)]
        ref = solve(p,c,r,s,.2,mode='raw')[0]
        mix = solve(p,c,r,s,.2,adaptive=True)[0]
        cost,risk = replay(mix,p,c,r,s)
        assert risk <= .2+1e-9
        assert cost == pytest.approx(replay(ref,p,c,r,s)[0],abs=1e-9)
