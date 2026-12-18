"""VibeEngine CyberPath Arena: Flask API. The server is stateless: the browser
sends the whole network with every request, so it also works on serverless hosts."""
import os

from flask import Flask, jsonify, render_template, request

from engine.attack import check_shield, red_vs_blue, scenarios, simulate
from engine.defence import chokepoints, hill_climb
from engine.graph import Network, NetworkError
from engine.nmapimport import parse_nmap_xml
from engine.presets import PRESETS
from engine.search import ALGORITHMS, admissibility_check, run_algorithm, run_race

# Static files live in public/static: Vercel serves public/ from its CDN, and Flask serves the same folder locally.
app = Flask(__name__, static_folder="public/static", static_url_path="/static")


app.config["MAX_CONTENT_LENGTH"] = 3 * 1024 * 1024  # reject huge uploads early


def _body():
    """JSON body as a dict, even if the client sends something else."""
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


@app.after_request
def security_headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "no-referrer"
    return resp


@app.errorhandler(413)
def too_big(_):
    return jsonify({"ok": False, "error": "That upload is too large (3 MB maximum)."}), 413


@app.errorhandler(NetworkError)
def bad_network(err):
    return jsonify({"ok": False, "error": str(err)}), 400


def _setup(payload):
    """Validate the network and resolve start and goal (defaults: internet to top asset)."""
    net = Network.from_payload(payload.get("network"))
    d_start, d_goal = net.suggest()
    start, goal = str(payload.get("start") or d_start), str(payload.get("goal") or d_goal)
    for label, nid in (("start", start), ("goal", goal)):
        if nid not in net.nodes:
            raise NetworkError(f"Unknown {label} node {nid!r}.")
    return net, start, goal


def _num(payload, key, default, lo, hi):
    try:
        return max(lo, min(hi, float(payload.get(key, default))))
    except (TypeError, ValueError):
        return default


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "engine": "VibeEngine CyberPath Arena", "algorithms": list(ALGORITHMS)})


@app.route("/api/presets")
def presets():
    return jsonify({"ok": True, "presets": [{"key": k, "name": v["name"], "description": v["description"]}
                                            for k, v in PRESETS.items()]})


@app.route("/api/presets/<key>")
def preset(key):
    if key not in PRESETS:
        return jsonify({"ok": False, "error": "Unknown preset."}), 404
    return jsonify({"ok": True, "network": PRESETS[key]["network"]})


@app.route("/api/analyze", methods=["POST"])
def analyze():
    payload = _body()
    net, start, goal = _setup(payload)
    return jsonify({"ok": True, **net.to_dict(), "summary": net.summary(), "start": start, "goal": goal,
                    "chokepoints": chokepoints(net, start, goal)})


@app.route("/api/search", methods=["POST"])
def search():
    payload = _body()
    net, start, goal = _setup(payload)
    name = str(payload.get("algorithm", "astar")).lower()
    if name not in ALGORITHMS:
        raise NetworkError(f"Algorithm must be one of {', '.join(ALGORITHMS)}.")
    limit = int(_num(payload, "depth_limit", 4, 1, 30))
    weight = _num(payload, "weight", 1.0, 0.5, 50.0)
    adj = net.build_adj()
    out = {"ok": True, "result": run_algorithm(name, adj, start, goal, limit, weight)}
    if name == "astar":
        out["admissibility"] = admissibility_check(adj, goal, weight)
    return jsonify(out)


@app.route("/api/race", methods=["POST"])
def race():
    payload = _body()
    net, start, goal = _setup(payload)
    adj = net.build_adj()
    weight = _num(payload, "weight", 1.0, 0.5, 50.0)
    return jsonify({"ok": True, **run_race(adj, start, goal, int(_num(payload, "depth_limit", 4, 1, 30)), weight),
                    "admissibility": admissibility_check(adj, goal, weight)})


@app.route("/api/defend", methods=["POST"])
def defend():
    payload = _body()
    net, start, goal = _setup(payload)
    res = hill_climb(net, start, goal, int(_num(payload, "budget", 3, 1, 8)),
                     int(_num(payload, "restarts", 5, 1, 20)), int(_num(payload, "seed", 42, 0, 10**6)))
    return jsonify({"ok": True, **res})


@app.route("/api/import/nmap", methods=["POST"])
def import_nmap():
    payload = _body()
    zone = str(payload.get("zone", "internal")).lower()
    res = parse_nmap_xml(str(payload.get("xml", "")), zone if zone in ("dmz", "internal", "secure") else "internal")
    return jsonify(res), (200 if res["ok"] else 400)


@app.route("/api/scenarios", methods=["POST"])
def scenario_list():
    net = Network.from_payload((_body()).get("network"))
    return jsonify({"ok": True, "scenarios": scenarios(net)})


@app.route("/api/attack", methods=["POST"])
def attack():
    payload = _body()
    net, start, goal = _setup(payload)
    shield = check_shield(net, payload.get("shield") or [], start, goal)
    return jsonify({"ok": True, **simulate(net, start, goal, shield, int(_num(payload, "runs", 500, 50, 5000)))})


@app.route("/api/redblue", methods=["POST"])
def redblue():
    payload = _body()
    net, start, goal = _setup(payload)
    return jsonify({"ok": True, **red_vs_blue(net, start, goal, payload.get("shield") or [],
                                              int(_num(payload, "budget", 3, 1, 8)),
                                              int(_num(payload, "runs", 500, 50, 5000)))})


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/workspace")
def workspace():
    return render_template("workspace.html")


if __name__ == "__main__":
    # Local only by default. Debug mode exposes a code console, so it is opt in: set VE_DEBUG=1.
    app.run(debug=os.environ.get("VE_DEBUG") == "1", host="127.0.0.1", port=5000)
