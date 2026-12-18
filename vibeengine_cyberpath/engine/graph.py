"""Network model: validates input, runs the flaw analysis, builds the weighted graph.

Cost of an attacker stepping INTO a machine = 1 + (10 - ease) + link extra,
where ease is the worst finding severity on that machine (0 if none).
So a critical flaw makes a machine cheap to enter; a clean machine is expensive.
Firewalls and shielded machines add a flat penalty.
"""
import re
from .vulns import analyse_node, network_findings, risk_score, risk_label

ZONES = ("internet", "dmz", "internal", "secure")
NODE_TYPES = ("internet", "firewall", "router", "switch", "server", "database", "workstation", "iot")
MAX_NODES, MAX_EDGES = 80, 300
FIREWALL_PENALTY = 6.0
SHIELD_PENALTY = 12.0
ID_RE = re.compile(r"^[A-Za-z0-9_.\-]{1,40}$")


class NetworkError(ValueError):
    pass


def _text(v, limit):
    return str("" if v is None else v).strip()[:limit]


def _num(v, lo, hi, default):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, x))


def _clean_node(raw):
    if not isinstance(raw, dict):
        raise NetworkError("Every node must be an object.")
    nid = _text(raw.get("id"), 40)
    if not ID_RE.match(nid):
        raise NetworkError(f"Bad node id {nid!r}: use letters, digits, _ . - (max 40).")
    ntype = _text(raw.get("type"), 20).lower() or "server"
    zone = _text(raw.get("zone"), 20).lower() or "internal"
    if zone not in ZONES:
        raise NetworkError(f"Node {nid}: zone must be one of {', '.join(ZONES)}.")
    services = []
    for s in (raw.get("services") or [])[:20]:
        if isinstance(s, dict):
            services.append({"port": int(_num(s.get("port"), 0, 65535, 0)),
                             "name": _text(s.get("name"), 30).lower(),
                             "product": _text(s.get("product"), 60),
                             "version": _text(s.get("version"), 30)})
    return {"id": nid, "label": _text(raw.get("label"), 40) or nid,
            "type": ntype if ntype in NODE_TYPES else "server", "zone": zone,
            "os": _text(raw.get("os"), 40), "services": services,
            "value": int(_num(raw.get("value"), 1, 10, 5)),
            "patch_days": int(_num(raw.get("patch_days"), 0, 5000, 0)),
            "default_creds": bool(raw.get("default_creds")),
            "privilege": "admin" if _text(raw.get("privilege"), 10).lower() == "admin" else "user",
            "shield": bool(raw.get("shield"))}


class Network:
    def __init__(self, nodes, edges):
        self.nodes, self.edges = nodes, edges
        for n in self.nodes.values():  # run the flaw analysis once, up front
            n["findings"] = analyse_node(n)
            n["ease"] = max((f["severity"] for f in n["findings"]), default=0.0)
            n["risk"] = risk_score(n)
            n["risk_label"] = risk_label(n["risk"])
        self.net_findings = network_findings(self.nodes, self.edges)

    @classmethod
    def from_payload(cls, payload):
        if not isinstance(payload, dict):
            raise NetworkError("Network must be an object with nodes and edges.")
        raw_nodes, raw_edges = payload.get("nodes"), payload.get("edges") or []
        if not isinstance(raw_nodes, list) or not raw_nodes:
            raise NetworkError("The network needs at least one node.")
        if len(raw_nodes) > MAX_NODES or len(raw_edges) > MAX_EDGES:
            raise NetworkError(f"Too large: max {MAX_NODES} nodes and {MAX_EDGES} links.")
        nodes = {}
        for r in raw_nodes:
            n = _clean_node(r)
            if n["id"] in nodes:
                raise NetworkError(f"Duplicate node id {n['id']!r}.")
            nodes[n["id"]] = n
        edges, seen = [], set()
        for r in raw_edges:
            a, b = _text(r.get("source"), 40), _text(r.get("target"), 40)
            if a not in nodes or b not in nodes:
                raise NetworkError(f"Link {a!r} to {b!r} points at a missing node.")
            if a == b or frozenset((a, b)) in seen:
                continue
            seen.add(frozenset((a, b)))
            edges.append({"source": a, "target": b, "extra": round(_num(r.get("extra"), 0, 50, 0.0), 2)})
        return cls(nodes, edges)

    def enter_cost(self, nid, shield=frozenset()):
        n = self.nodes[nid]
        cost = 1.0 + (10.0 - n["ease"])
        if n["type"] == "firewall":
            cost += FIREWALL_PENALTY
        if n["shield"] or nid in shield:
            cost += SHIELD_PENALTY
        return round(cost, 2)

    def build_adj(self, shield=frozenset()):
        """adj[u] = sorted list of (neighbour, cost of stepping u -> neighbour)."""
        adj = {nid: [] for nid in self.nodes}
        for e in self.edges:
            a, b, x = e["source"], e["target"], e["extra"]
            adj[a].append((b, round(self.enter_cost(b, shield) + x, 2)))
            adj[b].append((a, round(self.enter_cost(a, shield) + x, 2)))
        for nid in adj:
            adj[nid].sort()
        return adj

    def suggest(self):
        """Default attacker entry (internet) and default target (most valuable asset)."""
        ids = sorted(self.nodes)
        start = next((i for i in ids if self.nodes[i]["type"] == "internet"), ids[0])
        goal = max((i for i in ids if i != start),
                   key=lambda i: (self.nodes[i]["value"], self.nodes[i]["zone"] == "secure"), default=start)
        return start, goal

    def summary(self):
        counts = {"critical": 0, "high": 0, "medium": 0, "low": 0, "none": 0}
        for n in self.nodes.values():
            counts[n["risk_label"]] += 1
        top = sorted(self.nodes.values(), key=lambda n: -n["risk"])[:5]
        return {"risk_counts": counts,
                "total_findings": sum(len(n["findings"]) for n in self.nodes.values()) + len(self.net_findings),
                "top_risks": [{"id": n["id"], "label": n["label"], "risk": n["risk"]} for n in top]}

    def to_dict(self):
        adj = self.build_adj()
        cost = {(u, v): c for u, nb in adj.items() for v, c in nb}
        edges = [{**e, "cost_forward": cost[(e["source"], e["target"])],
                  "cost_back": cost[(e["target"], e["source"])]} for e in self.edges]
        return {"nodes": list(self.nodes.values()), "edges": edges, "network_findings": self.net_findings}
