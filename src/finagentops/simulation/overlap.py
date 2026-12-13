"""Common-output relaxations for static conditionally independent measurements."""
from fractions import Fraction as Q
from math import prod


def contraction(sensor, support):
    """Return revelation probability of the dominating erasure experiment."""
    columns = [tuple(Q(str(row[z])) for row in sensor.likelihood) for z in support]
    if not columns or any(sum(col)!=1 or min(col)<0 for col in columns):
        raise ValueError("need support and exactly normalized probability columns")
    return 1-sum(map(min, zip(*columns)))


def envelope(gap, items, depth=None):
    """Optimal relaxed excess cost. Items are (revelation probability, fee)."""
    order = sorted(((q,k) for q,k in items if q), key=lambda a: a[1]/a[0])
    if depth is None:
        cost = gap
        for q,k in reversed(order):
            cost = min(cost,k+(1-q)*cost)
        return cost
    if depth < 0:
        raise ValueError("invalid depth")
    vals = [gap]*(depth+1)
    for q,k in reversed(order):
        for j in range(depth,0,-1):
            vals[j] = min(vals[j], k+(1-q)*vals[j-1])
    return vals[-1]


def partition_bound(prior, table, sensors, groups=None, depth=None, risk=False):
    """Lower bound on minimum loss plus fees. For risk use risk=True (no fees)."""
    w = [Q(str(x)) for x in prior]
    if not w or min(w)<0 or sum(w)<=0 or not table or any(len(r)!=len(w) for r in table):
        raise ValueError("invalid finite instance")
    if groups is None:
        groups = [range(len(w))]
    if sorted(i for g in groups for i in g)!=list(range(len(w))):
        raise ValueError("groups must partition the worlds")
    if any(t.cost<0 for t in sensors) or (depth is not None and depth<0):
        raise ValueError("invalid fees or depth")
    value = Q(0)
    for group in groups:
        z = [i for i in group if w[i]]
        if not z:
            continue
        mass = sum(w[i] for i in z)
        floor = sum(w[i]*min(Q(str(a[i])) for a in table) for i in z)
        stop = min(sum(w[i]*Q(str(a[i])) for i in z) for a in table)
        quality = [contraction(s,z) for s in sensors]
        if risk:
            d = len(sensors) if depth is None else depth
            value += floor+(stop-floor)*prod(sorted(1-q for q in quality)[:d])
        else:
            value += floor+envelope(stop-floor,zip(quality,[mass*Q(str(s.cost)) for s in sensors]),depth)
    return value/sum(w)


def relaxed_frontier(prior, costs, risks, sensors):
    """Exact randomized lower hull for independent erasures, binary risk.

    Return (risk, total, prefix length) vertices, clairvoyant vertices and
    (risk, mandatory fee, length) vertices. None are deployment witnesses.
    """
    from .cbria import hull

    p = [Q(str(x)) for x in prior]
    if (not p or min(p)<0 or not sum(p) or not costs or len(costs)!=len(risks)
            or any(len(a)!=len(p) for a in (*costs,*risks))
            or any(set(r)-{0,1} for r in risks) or any(s.cost<0 for s in sensors)):
        raise ValueError("invalid finite binary-risk model")
    total = sum(p)
    p = [x/total for x in p]
    c = [[Q(str(v)) for v in a] for a in costs]
    support = [z for z,w in enumerate(p) if w]
    stops = hull((sum(w*int(q) for w,q in zip(p,r)),sum(w*v for w,v in zip(p,a)),0)
                 for a,r in zip(c,risks))
    # Move both chains from safest to cheapest as the price falls.
    edges = []
    for (u,a,_),(v,b,_) in zip(stops,stops[1:]):
        edges.append(((a-b)/(v-u),v-u,b-a,False))
    fr = fc = Q(0)
    for z in support:
        opts = hull((int(r[z]),a[z],0) for a,r in zip(c,risks))
        u,a,_ = opts[0]
        fr += p[z]*u
        fc += p[z]*a
        if len(opts)>1:
            b = opts[1][1]
            edges.append((a-b,p[z],p[z]*(b-a),True))
    sr,sc,_ = stops[0]
    levels = [(sr,sc,fr,fc)]
    for _,dr,dc,world in sorted(edges,reverse=True):
        if world:
            fr,fc = fr+dr,fc+dc
        else:
            sr,sc = sr+dr,sc+dc
        levels.append((sr,sc,fr,fc))
    info = [(v,b,0) for _,_,v,b in levels]
    items = [(contraction(s,support),Q(str(s.cost))) for s in sensors]
    items = sorted(((q,k) for q,k in items if q),key=lambda t:t[1]/t[0])
    candidates,fees = [],[]
    miss,paid = Q(1),Q(0)
    for j,(q,k) in enumerate([(0,0)]+items):
        paid += miss*k
        miss *= 1-q
        for u,a,v,b in levels:
            candidates.append((miss*u+(1-miss)*v,paid+miss*a+(1-miss)*b,j))
        fees.append((candidates[-len(levels)][0],paid,j))
        if not miss:
            break
    return hull(candidates),hull(info),hull(fees)


def budget_value(chain, epsilon):
    """Exact cost of lower chain at a shared budget. None means infeasible."""
    e = Q(str(epsilon))
    if chain[0][0]>e:
        return None
    for (r,a,_),(s,b,_) in zip(chain,chain[1:]):
        if s>e:
            return a+(b-a)*(e-r)/(s-r)
    return chain[-1][1]
