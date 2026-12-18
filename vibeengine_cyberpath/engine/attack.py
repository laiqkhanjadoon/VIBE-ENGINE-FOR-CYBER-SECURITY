"""Attack simulation. Everything is a simple model on an invented network:
no real exploit code, no live systems. Probabilities are teaching numbers, not real statistics.

Per step (attacker enters machine m, ease = worst flaw severity on m, 0 to 10):
  success chance p = 0.35 + 0.06 * ease      (a bad flaw makes entry likely)
  detect chance  d = 0.03 + 0.015 * (10 - ease) (a clean machine is easier to notice)
Firewalls: p x 0.7, d + 0.10.   Shielded machines: p x 0.5, d + 0.15.
Attacker wins only if every step succeeds AND no step detects it.
"""
import random
from .defence import hill_climb
from .graph import NetworkError
from .search import shortest

TACTIC_VERB = {"Initial Access": "gains a foothold on", "Execution": "runs code on",
               "Credential Access": "steals credentials from", "Lateral Movement": "moves sideways onto",
               "Privilege Escalation": "escalates privileges on", "Collection": "collects data from"}


def step_chances(net, nid, shield=frozenset()):
    n = net.nodes[nid]
    p, d = 0.35 + 0.06 * n["ease"], 0.03 + 0.015 * (10 - n["ease"])
    if n["type"] == "firewall":
        p, d = p * 0.7, d + 0.10
    if n["shield"] or nid in shield:
        p, d = p * 0.5, d + 0.15
    return round(min(p, 0.95), 3), round(min(d, 0.90), 3)


def _story(net, src, nid, shield):
    """One readable attack step: which flaw is used, which ATT&CK tactic, what to fix."""
    n = net.nodes[nid]
    if n["findings"]:
        f = n["findings"][0]  # the worst flaw on this machine
        tactic, used, fix = f["tactic"], f["title"], f["fix"]
        text = f'The attacker {TACTIC_VERB.get(tactic, "reaches")} {n["label"]} using {used}.'
    else:
        tactic, used = "Lateral Movement", "No known flaw (needs stolen credentials or a new exploit)"
        fix = "Keep patching and monitor logins on this machine."
        text = f'{n["label"]} has no easy flaw, so the attacker must pivot with stolen credentials.'
    if n["shield"] or nid in shield:
        text += " A shield makes this step harder and easier to notice."
    return {"tactic": tactic, "technique": used, "fix": fix, "text": text}


def _run_once(steps, rng):
    """Roll the dice hop by hop. Returns (result, trace)."""
    trace = []
    for i, s in enumerate(steps):
        if rng.random() > s["success_chance"]:
            trace.append({"step": i, "event": "failed"})
            return "failed", trace
        if rng.random() < s["detect_chance"]:
            trace.append({"step": i, "event": "caught"})
            return "caught", trace
        trace.append({"step": i, "event": "ok"})
    return "success", trace


def simulate(net, start, goal, shield=(), runs=500, seed=7):
    shield = frozenset(shield)
    cost, path = shortest(net.build_adj(shield), start, goal)
    if path is None:
        raise NetworkError("The target cannot be reached from that starting point.")
    steps, success, undetected = [], 1.0, 1.0
    for a, b in zip(path, path[1:]):
        p, d = step_chances(net, b, shield)
        success, undetected = success * p, undetected * (1 - d)
        steps.append({"from": a, "node": b, "label": net.nodes[b]["label"],
                      "success_chance": p, "detect_chance": d, **_story(net, a, b, shield)})
    runs = max(50, min(int(runs), 5000))
    rng, count = random.Random(seed), {"success": 0, "failed": 0, "caught": 0}
    for _ in range(runs):
        count[_run_once(steps, rng)[0]] += 1
    result, trace = _run_once(steps, random.Random(seed + 1))  # one example run for the replay
    return {"path": path, "cost": round(cost, 2), "steps": steps, "success_chance": round(success, 4),
            "undetected_chance": round(undetected, 4), "win_chance": round(success * undetected, 4),
            "runs": runs, "outcomes": {k: round(v / runs, 3) for k, v in count.items()},
            "example": {"result": result, "trace": trace}, "shielded": sorted(shield)}


def scenarios(net):
    """Ready made attacker starting points and goals for this network."""
    ids = sorted(net.nodes)
    start, goal = net.suggest()
    internal = lambda i: net.nodes[i]["zone"] == "internal"
    insider = next((i for i in ids if net.nodes[i]["privilege"] == "admin" and internal(i)), None)
    work = next((i for i in ids if net.nodes[i]["type"] == "workstation" and internal(i) and i != insider), None)
    backup = next((i for i in ids if "backup" in net.nodes[i]["label"].lower()), None)
    raw = [("external", "External attacker", "Starts on the internet and goes for the most valuable asset.", start, goal),
           ("workstation", "Compromised workstation", "A staff PC is already infected and the attacker moves inward.", work, goal),
           ("insider", "Insider on an admin machine", "A trusted admin account is abused to reach the top asset.", insider, goal),
           ("backup", "Backup theft", "An outsider goes after the backup machine.", start, backup)]
    return [{"key": k, "name": n, "description": d, "start": s, "goal": g}
            for k, n, d, s, g in raw if s and g and s != g]


def check_shield(net, ids, start, goal, budget=8):
    ids = list(dict.fromkeys(str(x) for x in ids))
    bad = [i for i in ids if i not in net.nodes or i in (start, goal) or net.nodes[i]["type"] == "internet"]
    if bad:
        raise NetworkError(f"Cannot shield: {', '.join(bad)} (unknown, entry, target or the internet).")
    if len(ids) > budget:
        raise NetworkError(f"You can shield at most {budget} machines.")
    return ids


def red_vs_blue(net, start, goal, blue=(), budget=3, runs=500, seed=7):
    """You are Blue: pick shields. Red replans. Then compare with the hill climbing defence."""
    budget = max(1, min(int(budget), 8))
    blue = check_shield(net, blue, start, goal, budget)
    before = simulate(net, start, goal, (), runs, seed)
    after = simulate(net, start, goal, blue, runs, seed)
    ai = hill_climb(net, start, goal, budget, 5, seed)
    ai_after = simulate(net, start, goal, ai["shielded"], runs, seed)
    win = after["win_chance"]
    verdict = "blue" if win < 0.15 else ("red" if win > 0.5 else "draw")
    yours, best = before["win_chance"] - win, before["win_chance"] - ai_after["win_chance"]
    return {"budget": budget, "before": before, "after": after, "verdict": verdict,
            "ai": {"shielded": ai["shielded"], "after": ai_after},
            "score_vs_ai": round(100 * yours / best, 1) if best > 1e-9 else None}
