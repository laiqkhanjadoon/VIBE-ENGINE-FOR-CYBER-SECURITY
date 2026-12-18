"""Search algorithms in pure Python. Every function returns the exact visit
order, so the 3D frontend can replay the search node by node.

adj format: adj[node] = [(neighbour, cost), ...]  (cost = attacker effort)
"""
import heapq
import time
from collections import deque

INF = float("inf")
ALGORITHMS = ("bfs", "dfs", "dls", "bidirectional", "astar")
LABELS = {"bfs": "Breadth First Search", "dfs": "Depth First Search", "dls": "Depth Limited Search",
          "bidirectional": "Bidirectional Search", "astar": "A Star Search"}


def _rebuild(parent, node):
    path = []
    while node is not None:
        path.append(node)
        node = parent[node]
    return path[::-1]


def _finish(name, adj, path, order, sides, t0, **extra):
    """Pack a result; the cost is measured along the final path."""
    cost = None
    if path is not None:
        lookup = {(u, v): c for u, nb in adj.items() for v, c in nb}
        cost = round(sum(lookup[(a, b)] for a, b in zip(path, path[1:])), 2)
    return {"algorithm": name, "label": LABELS[name], "found": path is not None, "path": path or [],
            "cost": cost, "hops": len(path) - 1 if path else None, "visited_order": order,
            "visited_sides": sides or ["f"] * len(order), "nodes_expanded": len(order),
            "time_ms": round((time.perf_counter() - t0) * 1000, 3), **extra}


def bfs(adj, start, goal):
    t0, order, parent, queue = time.perf_counter(), [], {start: None}, deque([start])
    while queue:
        node = queue.popleft()
        order.append(node)
        if node == goal:
            return _finish("bfs", adj, _rebuild(parent, node), order, None, t0)
        for nb, _ in adj[node]:
            if nb not in parent:
                parent[nb] = node
                queue.append(nb)
    return _finish("bfs", adj, None, order, None, t0)


def dfs(adj, start, goal):
    t0, order, parent, stack = time.perf_counter(), [], {}, [(start, None)]
    while stack:
        node, par = stack.pop()
        if node in parent:
            continue
        parent[node] = par
        order.append(node)
        if node == goal:
            return _finish("dfs", adj, _rebuild(parent, node), order, None, t0)
        for nb, _ in reversed(adj[node]):  # reversed keeps left to right order
            if nb not in parent:
                stack.append((nb, node))
    return _finish("dfs", adj, None, order, None, t0)


def dls(adj, start, goal, limit=4):
    """Recursive depth limited search. 'cutoff' means the limit hid a possible answer."""
    t0, order, seen = time.perf_counter(), [], {start: limit}  # seen[node] = best depth left

    def rec(node, left, path):
        order.append(node)
        if node == goal:
            return "found", path
        if left == 0:
            return "cutoff", None
        cut = False
        for nb, _ in adj[node]:
            if seen.get(nb, -1) >= left - 1:  # already explored at least as deeply
                continue
            seen[nb] = left - 1
            status, res = rec(nb, left - 1, path + [nb])
            if status == "found":
                return status, res
            cut = cut or status == "cutoff"
        return ("cutoff" if cut else "fail"), None

    status, path = rec(start, limit, [start])
    return _finish("dls", adj, path, order, None, t0, depth_limit=limit, cutoff=(status == "cutoff"))


def bidirectional(adj, start, goal):
    """Two BFS waves, one from the attacker and one from the target, until they touch."""
    t0, order, sides = time.perf_counter(), [], []
    pf, pb = {start: None}, {goal: None}
    qf, qb, meet = deque([start]), deque([goal]), None
    if start == goal:
        return _finish("bidirectional", adj, [start], [start], ["f"], t0, meeting_node=start)
    while qf and qb and meet is None:
        for side, q, mine, other in (("f", qf, pf, pb), ("b", qb, pb, pf)):
            if not q:
                continue
            node = q.popleft()
            order.append(node)
            sides.append(side)
            for nb, _ in adj[node]:
                if nb not in mine:
                    mine[nb] = node
                    q.append(nb)
                    if nb in other:
                        meet = nb
                        break
            if meet is not None:
                break
    if meet is None:
        return _finish("bidirectional", adj, None, order, sides, t0, meeting_node=None)
    path, n = _rebuild(pf, meet), pb[meet]
    while n is not None:
        path.append(n)
        n = pb[n]
    return _finish("bidirectional", adj, path, order, sides, t0, meeting_node=meet)


def hop_heuristic(adj, goal):
    """h(n) = fewest hops to the goal x the cheapest single step in the graph.
    Every real step costs at least that much, so h never overestimates (admissible)."""
    hops, queue = {goal: 0}, deque([goal])
    while queue:
        n = queue.popleft()
        for nb, _ in adj[n]:
            if nb not in hops:
                hops[nb] = hops[n] + 1
                queue.append(nb)
    min_cost = min((c for nbs in adj.values() for _, c in nbs), default=0.0)
    return {n: h * min_cost for n, h in hops.items()}


def astar(adj, start, goal, weight=1.0):
    """f(n) = g(n) + w*h(n). w = 1 is optimal; a big w makes it greedy and may miss the cheapest path."""
    t0, h = time.perf_counter(), hop_heuristic(adj, goal)
    g, parent, order, count = {start: 0.0}, {start: None}, [], 0
    heap = [(weight * h.get(start, 0.0), count, start, 0.0)]
    while heap:
        _, _, node, gval = heapq.heappop(heap)
        if gval > g[node]:
            continue  # stale queue entry
        order.append(node)
        if node == goal:
            return _finish("astar", adj, _rebuild(parent, node), order, None, t0, weight=weight)
        for nb, c in adj[node]:
            ng = gval + c
            if ng < g.get(nb, INF):
                g[nb], parent[nb] = ng, node
                count += 1
                heapq.heappush(heap, (ng + weight * h.get(nb, 0.0), count, nb, ng))
    return _finish("astar", adj, None, order, None, t0, weight=weight)


def _dijkstra(adj, start, goal=None, banned=frozenset()):
    dist, parent, heap = {start: 0.0}, {start: None}, [(0.0, start)]
    while heap:
        d, n = heapq.heappop(heap)
        if d > dist.get(n, INF):
            continue
        if n == goal:
            break
        for nb, c in adj[n]:
            if nb not in banned and d + c < dist.get(nb, INF):
                dist[nb], parent[nb] = d + c, n
                heapq.heappush(heap, (d + c, nb))
    return dist, parent


def shortest(adj, start, goal, banned=frozenset()):
    """Cheapest path (cost, path), or (INF, None) if the goal cannot be reached."""
    dist, parent = _dijkstra(adj, start, goal, banned)
    return (dist[goal], _rebuild(parent, goal)) if goal in dist else (INF, None)


def admissibility_check(adj, goal, weight=1.0):
    """Compare h(n) with the true remaining cost h*(n) found by Dijkstra from the goal on reversed edges."""
    radj = {n: [] for n in adj}
    for u, nbs in adj.items():
        for v, c in nbs:
            radj[v].append((u, c))
    exact, _ = _dijkstra(radj, goal)
    h = hop_heuristic(adj, goal)
    bad = sorted(n for n in exact if weight * h.get(n, 0.0) > exact[n] + 1e-9)
    return {"admissible": not bad and h.get(goal, 0) == 0, "weight": weight,
            "violations": bad, "checked": len(exact)}


def run_algorithm(name, adj, start, goal, depth_limit=4, weight=1.0):
    if name == "bfs":
        return bfs(adj, start, goal)
    if name == "dfs":
        return dfs(adj, start, goal)
    if name == "dls":
        return dls(adj, start, goal, depth_limit)
    if name == "bidirectional":
        return bidirectional(adj, start, goal)
    if name == "astar":
        return astar(adj, start, goal, weight)
    raise ValueError(f"Unknown algorithm {name!r}")


def run_race(adj, start, goal, depth_limit=4, weight=1.0):
    """Run all five on the same network and award badges."""
    results = [run_algorithm(a, adj, start, goal, depth_limit, weight) for a in ALGORITHMS]
    best, _ = shortest(adj, start, goal)
    for r in results:
        r["optimal"] = bool(r["found"] and abs(r["cost"] - best) < 1e-6)
    ok = [r for r in results if r["found"]]
    badges = {}
    if ok:
        badges = {"cheapest": min(ok, key=lambda r: r["cost"])["algorithm"],
                  "fewest_hops": min(ok, key=lambda r: r["hops"])["algorithm"],
                  "least_explored": min(ok, key=lambda r: r["nodes_expanded"])["algorithm"],
                  "fastest": min(ok, key=lambda r: r["time_ms"])["algorithm"]}
    return {"results": results, "optimal_cost": None if best == INF else round(best, 2), "badges": badges}
