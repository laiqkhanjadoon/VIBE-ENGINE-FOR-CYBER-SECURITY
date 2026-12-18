"""Defence Lab: hill climbing picks which machines to harden.

State     = a set of `budget` machines that get an extra shield (firewall, EDR).
Objective = make the attacker's cheapest path as expensive as possible.
As a minimisation cost function this is  cost(state) = -attack_cost(state).
Neighbour = swap one shielded machine for an unshielded one.
Steepest ascent with random restarts, because a single run can stop on a local optimum.
"""
import random
from .graph import NetworkError
from .search import INF, shortest

MAX_EVALS = 3000  # stop searching after this many path evaluations (keeps big networks fast)


def _attack(net, shield, start, goal):
    return shortest(net.build_adj(frozenset(shield)), start, goal)


def candidates(net, start, goal):
    return sorted(i for i, n in net.nodes.items()
                  if i not in (start, goal) and n["type"] != "internet" and not n["shield"])


def chokepoints(net, start, goal, shield=frozenset(), top=8):
    """Machines on the cheapest path whose removal hurts the attacker most (or cuts the network)."""
    adj = net.build_adj(frozenset(shield))
    base, path = shortest(adj, start, goal)
    if path is None:
        return []
    out = []
    for nid in path[1:-1]:
        cost, _ = shortest(adj, start, goal, banned=frozenset([nid]))
        out.append({"node": nid, "label": net.nodes[nid]["label"], "cut": cost == INF,
                    "extra_cost": None if cost == INF else round(cost - base, 2)})
    out.sort(key=lambda c: (not c["cut"], -(c["extra_cost"] or 0)))
    return out[:top]


def hill_climb(net, start, goal, budget=3, restarts=5, seed=42):
    cands = candidates(net, start, goal)
    base_cost, base_path = _attack(net, frozenset(), start, goal)
    if base_path is None:
        raise NetworkError("The target cannot be reached from the entry point, so there is nothing to defend.")
    if not cands:
        raise NetworkError("No machines are available to shield.")
    budget = max(1, min(int(budget), 8, len(cands)))
    restarts = max(1, min(int(restarts), 20))
    rng, cache, runs = random.Random(seed), {}, []

    def cost_of(state):
        key = frozenset(state)
        if key not in cache:
            cache[key] = _attack(net, key, start, goal)[0]
        return cache[key]

    for _ in range(restarts):
        state = rng.sample(cands, budget)  # random initial state
        history = [cost_of(state)]
        while len(cache) < MAX_EVALS:
            best_state, best_cost = None, history[-1]
            for i in range(budget):  # try every single swap
                for c in cands:
                    if c not in state:
                        nb = state[:i] + [c] + state[i + 1:]
                        if cost_of(nb) > best_cost + 1e-9:
                            best_state, best_cost = nb, cost_of(nb)
            if best_state is None:  # no neighbour is better: local optimum
                break
            state = best_state
            history.append(best_cost)
        runs.append({"final": sorted(state), "cost": round(history[-1], 2),
                     "history": [round(x, 2) for x in history], "steps": len(history) - 1})
    best = max(runs, key=lambda r: r["cost"])
    cost, path = _attack(net, best["final"], start, goal)
    return {"baseline_cost": round(base_cost, 2), "baseline_path": base_path,
            "best_cost": round(cost, 2), "best_path": path, "shielded": best["final"],
            "improvement": round(cost - base_cost, 2), "runs": runs, "evaluations": len(cache),
            "stuck_runs": sum(1 for r in runs if r["cost"] < best["cost"] - 1e-9),
            "chokepoints": chokepoints(net, start, goal, best["final"])}
