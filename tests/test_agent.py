import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from agent import Sim, N, CARGO


class T(unittest.TestCase):
    def run_trip(self, cargo, heat=True, fault_at=10):
        s = Sim(cargo)
        if heat:
            s.event("heat")
        for i in range(N):
            if i == fault_at:
                s.event("fault")
            s.step()
        return s

    def test_agent_saves_shelf_life_all_cargo(self):
        for cargo in CARGO:
            s = self.run_trip(cargo)
            self.assertLess(s.A["x"], s.B["x"], cargo)
            self.assertGreater(s.state()["saved"], 0, cargo)

    def test_agent_acts_before_alarm(self):
        s = self.run_trip("tomatoes")
        self.assertIsNotNone(s.A["act"])
        self.assertTrue(s.B["al"] is None or s.A["act"] <= s.B["al"])

    def test_normal_trip_stays_in_range(self):
        s = self.run_trip("vaccines", heat=False, fault_at=999)
        self.assertLess(max(s.A["h"]), CARGO["vaccines"]["lim"])

    def test_trip_stops_at_end(self):
        s = self.run_trip("fish")
        s.step()
        self.assertEqual(s.k, N)


if __name__ == "__main__":
    unittest.main()
