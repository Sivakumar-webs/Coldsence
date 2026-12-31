import os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["COLDSENSE_DB"] = os.path.join(tempfile.mkdtemp(), "t.db")
import db, explain
from agent import Sim, N, decide_live


class T(unittest.TestCase):
    def test_trip_saved_and_exported(self):
        s = Sim("fish"); s.event("heat")
        for _ in range(N): s.step()
        db.save_trip(explain.facts(s), s.ev)
        r = db.list_trips()[0]
        self.assertEqual((r["cargo"], r["heatwave"], r["fault"]), ("fish", 1, 0))
        self.assertIn("fish", db.trips_csv())

    def test_readings_and_decisions(self):
        for t in (11.8, 12.4, 13.2, 14.1):
            cmd, _ = decide_live("tomatoes", db.temps_for("d1") + [t])
            db.save_reading("d1", "tomatoes", t, None, False, cmd, "")
        self.assertEqual(db.recent_readings()[0]["command"], "cool_full")   # rising trend acts before 15C
        self.assertEqual(decide_live("vaccines", [4.0])[0], "idle")
        self.assertEqual(decide_live("vaccines", [4.0], door=True)[0], "cool_boost")
        self.assertEqual(decide_live("fish", [4.5])[0], "cool_full")
        self.assertIn("compressor", decide_live("tomatoes", [12.5, 12.7, 12.9, 13.1])[1])


if __name__ == "__main__":
    unittest.main()
