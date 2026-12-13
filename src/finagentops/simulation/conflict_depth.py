"""Exact depth/risk curve on a binary deployment conflict, else abstain."""
from collections import defaultdict
from fractions import Fraction as Q


def conflict_curve(prior, risks, sensors):
    """Return J_0,...,J_m. A None signals that a general solver is needed."""
    p = [Q(str(x)) for x in prior]
    if not p or min(p)<0 or not sum(p) or not risks:
        raise ValueError("invalid input")
    if any(len(r)!=len(p) or set(r)-{0,1} for r in risks):
        raise ValueError("expected binary loss profiles")
    sets = {frozenset(i for i,x in enumerate(r) if x and p[i]) for r in risks}
    keep = [r for r in sets if not any(t<r for t in sets)]
    mass = lambda subset: sum((p[i] for i in subset),Q(0))/sum(p)
    m = len(sensors)
    if len(keep)==1:
        return [mass(keep[0])]*(m+1)
    if len(keep)!=2:
        return None
    a,b = keep
    base = mass(a & b)
    sides = (a-b,b-a)
    quality, nuisance = [],[]
    for sensor in sensors:
        if len(sensor.likelihood)!=2:
            return None
        x,y = (tuple(Q(str(v)) for v in row) for row in sensor.likelihood)
        if len(x)!=len(p) or len(y)!=len(p) or any(
                min(u,v)<0 or u+v!=1 for u,v in zip(x,y)):
            raise ValueError("invalid kernel")
        left,right = ({x[i] for i in side} for side in sides)
        if len(left)==len(right)==1 and min(left)+min(right)==1:
            quality.append(max(min(left),min(right)))
        else:
            nuisance.append(x)
    # Compare the joint law of nuisance kernel columns on the conflict sides.
    def distribution(side):
        table = defaultdict(Q)
        for z in side:
            table[tuple(row[z] for row in nuisance)] += p[z]/sum(p)/mass(side)
        return table
    if distribution(sides[0])!=distribution(sides[1]):
        return None
    weights = {(mass(sides[0]),mass(sides[1])):1}
    curve = [base+min(next(iter(weights)))]
    for q in sorted(quality,reverse=True):
        nxt = defaultdict(int)
        for (l,r),count in weights.items():
            nxt[l*q,r*(1-q)] += count
            nxt[l*(1-q),r*q] += count
        weights = nxt
        curve.append(base+sum(min(pair)*cnt for pair,cnt in weights.items()))
    return curve+[curve[-1]]*(m+1-len(curve))


def fee_floor(curve, fees, epsilon):
    """Expected acquisition floor for certified one- or two-profile curves."""
    if len(curve)!=len(fees)+1 or any(k<0 for k in fees):
        raise ValueError("invalid fees")
    return sum(2*Q(str(k))*max(0,r-Q(str(epsilon))) for k,r in zip(sorted(fees),curve))
