"""Run:  python -m unittest discover -s tests -v"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine.defence import chokepoints, hill_climb
from engine.graph import Network, NetworkError
from engine.nmapimport import parse_nmap_xml
from engine.presets import PRESETS
from engine.search import ALGORITHMS, admissibility_check, run_algorithm, run_race, shortest
from engine.vulns import parse_version, version_in_ranges

NMAP = """<?xml version="1.0"?><nmaprun><host><status state="up"/><address addr="10.0.0.5" addrtype="ipv4"/>
<hostnames><hostname name="db01"/></hostnames><os><osmatch name="Linux 5.x"/></os><ports>
<port protocol="tcp" portid="3306"><state state="open"/><service name="mysql" product="MySQL" version="5.7.30"/></port>
<port protocol="tcp" portid="23"><state state="open"/><service name="telnet"/></port></ports></host></nmaprun>"""


class EngineTests(unittest.TestCase):
    def test_versions(self):
        self.assertEqual(parse_version("9.2p1"), (9, 2, 1))
        self.assertEqual(parse_version("1.0.1f"), (1, 0, 1, 6))
        self.assertTrue(version_in_ranges("1.0.1e", [["1.0.1", "1.0.1f"]]))
        self.assertFalse(version_in_ranges("1.0.1g", [["1.0.1", "1.0.1f"]]))
        self.assertFalse(version_in_ranges("weird", [["1.0", "2.0"]]))

    def test_presets_all_algorithms(self):
        for key, p in PRESETS.items():
            net = Network.from_payload(p["network"])
            start, goal = net.suggest()
            adj = net.build_adj()
            best, _ = shortest(adj, start, goal)
            for name in ALGORITHMS:
                r = run_algorithm(name, adj, start, goal)
                if name != "dls":
                    self.assertTrue(r["found"], f"{key} {name}")
                self.assertEqual(r["path"][0] if r["path"] else start, start)
            a1 = run_algorithm("astar", adj, start, goal, weight=1.0)
            self.assertAlmostEqual(a1["cost"], best, places=4, msg=key)
            self.assertTrue(admissibility_check(adj, goal)["admissible"])
            race = run_race(adj, start, goal)
            self.assertEqual(len(race["results"]), 5)

    def test_defence_never_worse(self):
        net = Network.from_payload(PRESETS["small_office"]["network"])
        start, goal = net.suggest()
        res = hill_climb(net, start, goal, budget=2, restarts=3, seed=1)
        self.assertGreaterEqual(res["improvement"], 0)
        self.assertEqual(len(res["shielded"]), 2)
        self.assertTrue(chokepoints(net, start, goal))

    def test_findings(self):
        net = Network.from_payload(PRESETS["small_office"]["network"])
        ids = {f["id"] for f in net.nodes["backup"]["findings"]}
        self.assertIn("CVE-2011-2523", ids)
        self.assertEqual(net.nodes["internet"]["risk_label"], "none")

    def test_bad_input(self):
        with self.assertRaises(NetworkError):
            Network.from_payload({"nodes": [{"id": "a b"}]})
        with self.assertRaises(NetworkError):
            Network.from_payload({"nodes": [{"id": "a"}], "edges": [{"source": "a", "target": "zz"}]})

    def test_nmap(self):
        res = parse_nmap_xml(NMAP)
        self.assertTrue(res["ok"])
        net = Network.from_payload({"nodes": res["nodes"], "edges": res["edges"]})
        self.assertIn("RULE-TELNET", {f["id"] for f in net.nodes["nm_10_0_0_5"]["findings"]})
        self.assertFalse(parse_nmap_xml('<!DOCTYPE x [<!ENTITY a "b">]><nmaprun/>')["ok"])


if __name__ == "__main__":
    unittest.main()
