"""One deployment, paid conditionally independent probes, randomized root policy."""
from fractions import Fraction
from functools import lru_cache
from math import fsum, lcm

from .pandora_frontier import _validate


def undominated(costs, risks):
    """Keep original action indices. Inputs are action by world."""
    profiles = [tuple(c) + tuple(r) for c, r in zip(costs, risks)]
    keep = []
    for i in sorted(range(len(costs)), key=profiles.__getitem__):
        if not any(all(x <= y for x, y in zip(profiles[j], profiles[i])) for j in keep):
            keep.append(i)
    return keep


def certificate(prior, costs, risks, sensors, i, remaining, actions):
    """Return a uniform operating loss bound or None. Exact rational comparisons.

    prior may contain exact rational factor products. Other inputs are interpreted
    as the exact numbers supplied, including binary floats.
    """
    groups = {}
    for z, p in enumerate(prior):
        if p:
            key = tuple(row[z] for j in remaining if j != i for row in sensors[j].likelihood)
            groups.setdefault(key, []).append(z)
    q = None
    bound = 0
    for group in groups.values():
        mass = sum(Fraction(prior[z]) for z in group)
        weights = [Fraction(prior[z]) / mass for z in group]
        kernel = [[Fraction(row[z]) for z in group] for row in sensors[i].likelihood]
        probs = [sum(w * x for w, x in zip(weights, row)) for row in kernel]
        if q is not None and probs != q:
            return None
        q = probs
        # Constant profiles in a fibre have zero residual.
        for is_risk, table in ((True, risks), (False, costs)):
            varying = [a for a in actions if any(table[a][z] != table[a][group[0]]
                                                 for z in group)]
            if not varying:
                continue
            loss = 0
            for prob, row in zip(probs, kernel):
                residual = [w * (prob - x) for w, x in zip(weights, row)]
                losses = [sum(r * Fraction(table[a][z]) for r, z in zip(residual, group))
                          for a in varying]
                if len(varying) < len(actions):
                    losses.append(0)
                loss += max(losses)
            if is_risk and loss > 0:
                return None
            if not is_risk:
                bound = max(bound, loss)
    return bound


def hull(points):
    """Lower convex chain in increasing risk. Each vertex carries a witness."""
    chain = []
    for r, c, tree in sorted(points, key=lambda x: x[:2]):
        if chain and c >= chain[-1][1]:
            continue
        while len(chain) >= 2:
            (u, v, _), (x, y, _) = chain[-2:]
            if (y-v)*(r-x) < (c-y)*(x-u):
                break
            chain.pop()
        chain.append((r, c, tree))
    return chain


def select(chain, epsilon):
    if not chain or chain[0][0] > epsilon + 1e-12:
        return ()
    for left, right in zip(chain, chain[1:]):
        if right[0] > epsilon + 1e-12:
            w = max(0., (epsilon-left[0]) / (right[0]-left[0]))
            return ((1-w, left[2]), (w, right[2])) if w else ((1., left[2]),)
    return ((1., chain[-1][2]),)


def independent_block(prior, costs, risks, sensors, block, actions):
    """Sufficient independence of joint kernel parameters from relevant state."""
    joint, left, right = {}, {}, {}
    for z, p in enumerate(prior):
        if not p:
            continue
        kernel = [tuple(row[z] for row in s.likelihood) for s in sensors]
        x = tuple(kernel[i] for i in block)
        y = (tuple(k for i, k in enumerate(kernel) if i not in block),
             tuple((costs[a][z], risks[a][z]) for a in actions))
        for table, key in ((joint, (x,y)), (left,x), (right,y)):
            table[key] = table.get(key, 0) + Fraction(p)
    mass = sum(left.values())
    return len(joint) == len(left)*len(right) and all(
        v*mass == left[x]*right[y] for (x,y),v in joint.items())


def _regret_filter(prior, costs, risks, sensors, actions):
    """Compare a common minimum-risk stop with a paid clairvoyant branch.

    Scale rational rows separately. The factors cancel from the homogeneous
    inequality, so neither posterior division nor a numerical tolerance is used.
    """
    def integers(values):
        values = tuple(map(Fraction, values))
        unit = lcm(*(v.denominator for v in values))
        return [v.numerator * (unit // v.denominator) for v in values]

    best_risk = [min(risks[a][z] for a in actions) for z in range(len(prior))]
    safe = [a for a in actions if all(
        not p or risks[a][z] == best_risk[z] for z, p in enumerate(prior))]
    if not safe:
        return None
    floors = [min(Fraction(costs[a][z]) for a in actions) for z in range(len(prior))]
    margins = {fee: [integers(Fraction(c)-v-Fraction(fee)
                              for c, v in zip(costs[a], floors)) for a in safe]
               for fee in {s.cost for s in sensors}}
    base = integers(prior)
    kernels = [[integers(row) for row in s.likelihood] for s in sensors]

    def filter_choices(history, choices):
        weights = base
        for i, y in history:
            weights = [x*w for x, w in zip(kernels[i][y], weights)]
        for fee in sorted({sensors[i].cost for i in choices}):
            if any(sum(x*w for x, w in zip(row, weights)) <= 0 for row in margins[fee]):
                return [i for i in choices if sensors[i].cost < fee]
        return choices
    return filter_choices


def solve(prior, costs, risks, sensors, epsilon, *, mode="screen", limit=None, fixed=None,
          block=(), symmetry=False, adaptive=False, diagnostics=None):
    """Return root mixture, expanded histories, kept actions and deleted probes.

    A fixed tuple forces its sensors in order. Otherwise probes are optional.
    """
    if mode not in ("raw", "dominance", "screen"):
        raise ValueError(mode)
    _validate(prior, tuple(range(len(costs))), tuple(zip(*costs)), tuple(zip(*risks)),
              sensors, epsilon)
    if len(costs) != len(risks) or any(len(x) != len(prior) for t in (costs, risks) for x in t):
        raise ValueError("inconsistent action tables")
    actions = list(range(len(costs))) if mode == "raw" else undominated(costs, risks)
    allowed = list(range(len(sensors)))
    removed = {}
    if fixed is not None and (len(set(fixed)) != len(fixed) or not set(fixed) <= set(allowed)):
        raise ValueError("invalid fixed subset")
    if mode == "screen" and fixed is None:
        if block and independent_block(prior, costs, risks, sensors, block, actions):
            removed.update(dict.fromkeys(block, 0.))
            allowed = [i for i in allowed if i not in removed]
        for i in reversed(allowed.copy()):
            bound = certificate(prior, costs, risks, sensors, i, allowed, actions)
            if bound is not None and bound <= sensors[i].cost:
                allowed.remove(i)
                removed[i] = float(bound)

    # Equal-cost iid readouts are interchangeable. Keep the first unused
    # index, then cache by counts of outcomes within each used prefix.
    classes = {}
    if symmetry and fixed is None:
        for i in allowed:
            key = sensors[i].cost, tuple(map(tuple, sensors[i].likelihood))
            classes.setdefault(key, []).append(i)
    groups = [g for g in classes.values() if len(g) > 1]

    def canonical(history):
        if not groups:
            return tuple(sorted(history))
        seen = dict(history)
        for group in groups:
            used = [i for i in group if i in seen]
            seen.update(zip(used, sorted(seen[i] for i in used)))
        return tuple(sorted(seen.items()))

    check = (_regret_filter(prior, costs, risks, sensors, actions)
             if adaptive and fixed is None else None)
    if diagnostics is not None:
        diagnostics.update(root=0, interior=0)

    @lru_cache(None)
    def visit(history):
        weights = list(map(float, prior))
        for i, y in history:
            weights = [w * x for w, x in zip(weights, sensors[i].likelihood[y])]
        mass = fsum(weights)
        if not mass:
            return []
        # Unnormalized branch costs and risks, including probability-weighted fees.
        forced = fixed is not None and len(history) < len(fixed)
        points = [] if forced else [
            (fsum(w*r for w, r in zip(weights, risks[a])),
             fsum(w*c for w, c in zip(weights, costs[a])), (0, a)) for a in actions]
        if fixed is not None:
            choices = fixed[len(history):len(history)+1]
        elif limit is not None and len(history) >= limit:
            choices = ()
        else:
            choices = [i for i in allowed if i not in dict(history)]
            for group in groups:
                later = [i for i in group if i in choices][1:]
                choices = [i for i in choices if i not in later]
            if choices and check and (adaptive != "root" or not history):
                before = len(choices)
                choices = check(history, choices)
                if diagnostics is not None:
                    diagnostics["interior" if history else "root"] += before - len(choices)
        for i in choices:
            partial = [(0., mass*sensors[i].cost, ())]
            for y in range(len(sensors[i].likelihood)):
                child = visit(canonical((*history, (i, y))))
                if child:
                    partial = hull((r+x, c+v, branches+((y, tree),))
                                   for r, c, branches in partial for x, v, tree in child)
            points.extend((r, c, (1, i, branches)) for r, c, branches in partial)
        return hull(points)

    chain = visit(())
    return select(chain, epsilon*fsum(prior)), visit.cache_info().misses, actions, removed
