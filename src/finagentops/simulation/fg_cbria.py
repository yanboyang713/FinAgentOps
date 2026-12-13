"""Finite binary probes, indicator risks, integer-mass policy pricing."""
from fractions import Fraction as Q
from math import lcm
from time import perf_counter_ns

from .cbria import undominated, independent_block, hull
from .pandora_frontier import _validate, InspectionSensor


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def optimize(prior, costs, risks, sensors, epsilon, *, block=(), mode="fg",
             budget_ms=None, max_rounds=None, trace=None):
    """Return a root lottery, status, lower/upper costs and progress records.

    Inputs denote decimal rationals (or Fraction). Binary columns must sum to
    one exactly. A budget is cooperative, with checks inside recursive searches.
    """
    start = perf_counter_ns()
    elapsed = lambda: (perf_counter_ns()-start)/1e6
    if mode not in ("fg","cg","root","every","fixed","unguided","direct",
                    "noscreen","uncached","nosym","plain","single_step","overlap","gate"):
        raise ValueError(mode)
    n = len(prior)
    _validate(prior, range(len(costs)), list(zip(*costs)), list(zip(*risks)), sensors, epsilon)
    if len(costs)!=len(risks) or any(len(row)!=n for t in (costs,risks) for row in t):
        raise ValueError("action dimensions")
    if any(r not in (0,1) for row in risks for r in row):
        raise ValueError("indicator risk required")
    p = [Q(str(x)) for x in prior]
    eps = Q(str(epsilon))
    # Canonicalize before dominance, independence and exchangeability. Python
    # compares Fraction(float) equal to float, unlike our decimal semantics.
    if min(p)<0:
        raise ValueError("negative rational mass")
    if not all(type(x) is float for row in costs for x in row):
        costs = [tuple(Q(str(x)) for x in row) for row in costs]
    sensors = [InspectionSensor(t.name,Q(str(t.cost)),tuple(
        tuple(Q(str(x)) for x in row) for row in t.likelihood)) for t in sensors]
    for t in sensors:
        if len(t.likelihood)!=2 or any(min(a,b)<0 or a+b!=1 for a,b in zip(*t.likelihood)):
            raise ValueError("exactly normalized binary kernels required")
    actions = undominated(costs,risks)
    ids = list(range(len(sensors)))
    if not set(block)<=set(ids):
        raise ValueError("invalid block")
    if mode!="noscreen" and block and independent_block(p,costs,risks,sensors,block,actions):
        ids = [i for i in ids if i not in block]
    kernel, denom, leader = {}, {}, {}
    for i in ids:
        rows = sensors[i].likelihood
        denom[i] = lcm(*(x.denominator for x in rows[0]))
        kernel[i] = tuple(int(x*denom[i]) for x in rows[0])
        leader[i] = [j for j in ids if j<i and sensors[j].cost==sensors[i].cost
                     and kernel[j]==kernel[i] and denom[j]==denom[i]]
    fees = {i:sensors[i].cost for i in ids}
    c = {a:[Q(str(x)) for x in costs[a]] for a in actions}
    unit = lcm(*(x.denominator for a in actions for x in c[a]),
               *(x.denominator for x in fees.values()))
    c = {a:tuple(int(x*unit) for x in row) for a,row in c.items()}
    fee = {i:int(x*unit) for i,x in fees.items()}
    bad = {a:[j for j,v in enumerate(risks[a]) if v] for a in actions}
    scale = lcm(*(x.denominator for x in p))
    for i in ids:
        scale *= denom[i]
    base = tuple(int(x*scale) for x in p)
    mass = sum(base)
    cap = eps*mass
    stats = dict(nodes=0,hits=0,cuts=0,risk_nodes=0,risk_ms=0,rounds=0,
                 active=len(ids),setup_ms=elapsed())
    lower = Q(sum(w*min(col) for w,col in zip(base,zip(*c.values()))),mass*unit)
    upper = None
    policy = ()
    records = [] if trace is None else trace

    def report(status):
        return dict(mix=policy, status=status, lower=lower, upper=upper, trace=records,
                    ms=elapsed(), **stats)

    def log(depth):
        records.append(dict(ms=elapsed(),depth=depth,lower=float(lower),
                            upper=None if upper is None else float(upper),nodes=stats['nodes']))

    def check():
        if budget_ms is not None and elapsed()>=budget_ms:
            raise TimeoutError

    def split(w,i):
        left = tuple(x//denom[i]*y for x,y in zip(w,kernel[i]))
        return (left,tuple(x-y for x,y in zip(w,left)))

    def terminal(w):
        return [(sum(w[j] for j in bad[a]), dot(w,c[a]), (0,a)) for a in actions]

    def all_answers(w,remaining):
        # Minimum risk with all remaining signals. Stop on a common minimizer.
        stats['risk_nodes'] += 1
        check()
        best = min(terminal(w))
        if not remaining or not best[0]:
            return best
        i,*rest = remaining
        children = [(y,all_answers(v,rest)) for y,v in enumerate(split(w,i)) if any(v)]
        return (sum(q[0] for _,q in children),fee[i]*sum(w)+sum(q[1] for _,q in children),
                (1,i,tuple((y,q[2]) for y,q in children)))

    pool = terminal(base)

    def master():
        nonlocal upper,policy
        chain = hull(pool)
        if chain[0][0]>cap:
            return None
        for (r,v,t),(s,u,b) in zip(chain,chain[1:]):
            if s>cap:
                f = (cap-r)/(s-r)
                upper = (v+f*(u-v))/(mass*unit)
                policy = ((1-f,t),(f,b)) if f else ((Q(1),t),)
                return Q(v-u,s-r)
        upper = Q(chain[-1][1],mass*unit)
        policy = ((Q(1),chain[-1][2]),)
        return Q(0)

    free = bool(ids) and not any(fee.values()) and mode not in ('plain','cg')

    # Optional stronger pricing tests on the original support. For a binary
    # response the common mass is one minus the column range.
    use_overlap = mode in ('overlap','gate') and not free
    ratios = {}
    if use_overlap:
        for i in ids:
            spread = max(kernel[i])-min(kernel[i])
            if spread:
                ratios[i] = Q(fee[i]*denom[i],spread)
    ranked = sorted(ratios,key=ratios.get,reverse=True)

    def pricing(price,depth):
        # Scalar score is (cost in ticks)*den + risk*num. Bounds are
        # unnormalized, so disjoint child values add without rounding.
        num,den = price.numerator,price.denominator
        floor = [min(c[a][j]*den+int(risks[a][j])*num for a in actions) for j in range(n)]
        memo = {}

        def visit(w,left,d):
            key = (left,w)
            if key in memo:
                stats['hits'] += 1
                return memo[key]
            check()
            stats['nodes'] += 1
            best,plan = min((v*den+r*num,(r,v,t)) for r,v,t in terminal(w))
            lo = best
            order = [i for i in left if mode=='nosym' or not any(j in left for j in leader[i])]
            # Same-price, same-kernel probes are exchangeable.
            ordered = sorted(order,key=fee.get)
            screen = (mode=='every' or (mode=='root' and d==depth) or
                      (mode=='fixed' and len(left)>=4) or
                      (mode not in ('cg','root','fixed') and (d==depth or len(order)>=3)))
            if free:
                # With zero fees and no depth restriction any policy can be
                # simulated from one fixed ordering of all potential answers.
                ordered = ordered[:1]
            if ordered:
                total = sum(w)
                optimistic = dot(w,floor) if screen or not d else None
                if use_overlap and (screen or not d):
                    gap = best-optimistic
                    cheapest = next((j for j in reversed(ranked) if j in left),None)
                    if cheapest is None or gap*ratios[cheapest].denominator <= (
                            total*den*ratios[cheapest].numerator):
                        stats['cuts'] += len(ordered)
                        ordered = []
                    elif not d and mode=='overlap':
                        # In unnormalized units the unused kernel denominators
                        # still divide every term of this suffix recursion.
                        val = gap
                        for j in ranked:
                            if j in left:
                                spread = max(kernel[j])-min(kernel[j])
                                assert val % denom[j] == 0
                                val = min(val,total*fee[j]*den+val//denom[j]*(denom[j]-spread))
                        lo = optimistic+val
                        ordered = []
                for pos,i in enumerate(ordered):
                    charge = total*fee[i]
                    if not d:
                        lo = min(lo,charge*den+optimistic)
                        break
                    if screen and charge*den+optimistic>=best:
                        stats['cuts'] += len(ordered)-pos
                        break
                    rest = tuple(j for j in left if j!=i)
                    children = [(y,visit(v,rest,d-1)) for y,v in enumerate(split(w,i)) if any(v)]
                    lo = min(lo,charge*den+sum(q[0] for _,q in children))
                    value = charge*den+sum(q[1] for _,q in children)
                    if value<best:
                        best = value
                        plan = (sum(q[2][0] for _,q in children),
                                charge+sum(q[2][1] for _,q in children),
                                (1,i,tuple((y,q[2][2]) for y,q in children)))
            result = (lo,best,plan)
            if mode!='uncached':
                memo[key] = result
            return result
        try:
            return visit(base,tuple(ids),depth)
        finally:
            memo.clear()

    price = master()
    log(0)
    try:
        if price is None:
            check()
            before = elapsed()
            try:
                if mode not in ('unguided','plain','cg') and sum(
                        base[j] for j in range(n) if all(risks[a][j] for a in actions))>cap:
                    stats['risk_ms'] = elapsed()-before
                    return report('infeasible')
                if mode!='unguided':
                    witness = all_answers(base,ids)
                else:
                    # One risk mass tick dominates any change in cost.
                    span = max(max(v) for v in c.values())-min(min(v) for v in c.values())
                    witness = pricing(Q(1+mass*(span+sum(fee.values()))),len(ids))[2]
            finally:
                stats['risk_ms'] = elapsed()-before
            if witness[0]>cap:
                return report('infeasible')
            pool.append(witness)
            price = master()
            log(len(ids))
        depth = len(ids) if free or mode in ('cg','direct') else 0
        while upper>lower:
            check()
            if max_rounds is not None and stats['rounds']>=max_rounds:
                return report('bounded')
            stats['rounds'] += 1
            lo,score,tree = pricing(price,depth)
            lower = max(lower,(Q(lo,price.denominator)-price*cap)/(mass*unit))
            improves = Q(score,price.denominator) < upper*mass*unit+price*cap
            if improves:
                pool.append(tree)
                price = master()
            log(depth)
            assert lower<=upper
            if not improves and depth<len(ids):
                depth = depth+1 if mode=='single_step' else min(len(ids),max(1,depth*2))
            elif not improves:
                assert upper==lower
        return report('optimal')
    except TimeoutError:
        return report('bounded' if policy else 'unresolved')
