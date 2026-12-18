"""Run:  python -m unittest discover -s tests -v"""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import app
from engine.attack import red_vs_blue, scenarios, simulate, step_chances
from engine.graph import Network, NetworkError
from engine.presets import PRESETS


class AttackTests(unittest.TestCase):
    def setUp(self):
        self.net = Network.from_payload(PRESETS["small_office"]["network"])
        self.start, self.goal = self.net.suggest()

    def test_chances_in_range(self):
        for nid in self.net.nodes:
            p, d = step_chances(self.net, nid)
            self.assertTrue(0 < p <= 0.95 and 0 < d <= 0.9)

    def test_simulation(self):
        sim = simulate(self.net, self.start, self.goal)
        self.assertEqual(len(sim["steps"]), len(sim["path"]) - 1)
        self.assertAlmostEqual(sim["win_chance"], sim["success_chance"] * sim["undetected_chance"], places=3)
        self.assertAlmostEqual(sum(sim["outcomes"].values()), 1.0, places=2)
        self.assertIn(sim["example"]["result"], ("success", "failed", "caught"))

    def test_shield_lowers_win_chance(self):
        base = simulate(self.net, self.start, self.goal)
        shielded = simulate(self.net, self.start, self.goal, ["app", "fw", "router"])
        self.assertLess(shielded["win_chance"], base["win_chance"])

    def test_scenarios_and_redblue(self):
        sc = scenarios(self.net)
        self.assertGreaterEqual(len(sc), 3)
        for s in sc:
            simulate(self.net, s["start"], s["goal"])
        res = red_vs_blue(self.net, self.start, self.goal, ["app", "router"], budget=3)
        self.assertIn(res["verdict"], ("blue", "red", "draw"))
        with self.assertRaises(NetworkError):
            red_vs_blue(self.net, self.start, self.goal, ["db"], budget=3)

    def test_api(self):
        c = app.test_client()
        body = {"network": PRESETS["campus"]["network"], "shield": ["core"], "budget": 2}
        self.assertEqual(c.post("/api/scenarios", json=body).status_code, 200)
        self.assertEqual(c.post("/api/attack", json=body).status_code, 200)
        self.assertEqual(c.post("/api/redblue", json=body).status_code, 200)
        self.assertEqual(c.post("/api/attack", json={**body, "shield": ["nope"]}).status_code, 400)


if __name__ == "__main__":
    unittest.main()
