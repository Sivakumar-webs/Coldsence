import json, os, sys, tempfile, threading, unittest, urllib.error, urllib.request
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
os.environ["COLDSENSE_DB"] = os.path.join(tempfile.mkdtemp(), "s.db")
from http.server import ThreadingHTTPServer
import server


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.Handler)
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()

    def call(self, path, body=None):
        req = urllib.request.Request(self.base + path, method="GET" if body is None else "POST",
                                     data=None if body is None else json.dumps(body).encode())
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()

    def test_dashboard_served(self):
        s, b = self.call("/")
        self.assertEqual(s, 200)
        self.assertIn(b"ColdSense", b)

    def test_ingest_validation(self):
        self.assertEqual(self.call("/api/ingest", {"temp": "abc"})[0], 400)
        self.assertEqual(self.call("/api/ingest", {"temp": 500})[0], 400)
        self.assertEqual(self.call("/api/ingest", {})[0], 400)

    def test_ingest_returns_command(self):
        s, b = self.call("/api/ingest", {"device": "hot-truck", "cargo": "tomatoes", "temp": 16})
        self.assertEqual(s, 200)
        self.assertEqual(json.loads(b)["command"], "cool_full")

    def test_finished_trip_saved_once(self):
        before = len(json.loads(self.call("/api/trips")[1]))
        self.call("/api/reset", {"cargo": "vaccines"})
        for _ in range(48):
            self.call("/api/step", {})
        self.call("/api/step", {})   # extra step after the end must not duplicate the trip
        trips = json.loads(self.call("/api/trips")[1])
        self.assertEqual(len(trips), before + 1)
        self.assertIn(b"vaccines", self.call("/api/trips.csv")[1])


if __name__ == "__main__":
    unittest.main()
