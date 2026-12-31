"""Zero-dependency web server: python server.py  ->  http://localhost:8000"""
import json, os, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from agent import Sim, CARGO, decide_live
import db, explain

sim, lock = Sim(), threading.Lock()
INDEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "index.html")


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json", extra=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj=None, code=200):
        self._send(code, json.dumps(sim.state() if obj is None else obj).encode())

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/state":
            with lock:
                return self._json()
        if path == "/api/trips":
            return self._json(db.list_trips())
        if path == "/api/trips.csv":
            return self._send(200, db.trips_csv().encode(), "text/csv",
                              {"Content-Disposition": "attachment; filename=coldsense_trips.csv"})
        if path == "/api/readings":
            return self._json(db.recent_readings())
        if path in ("/", "/index.html"):
            with open(INDEX, "rb") as f:
                return self._send(200, f.read(), "text/html; charset=utf-8")
        self._send(404, b"{}")

    def _ingest(self, body):
        """ESP32 sends {"device","temp","humidity","door","cargo"}; the reply is the cooling command."""
        try:
            temp = float(body["temp"])
            assert -60 <= temp <= 100
        except (KeyError, TypeError, ValueError, AssertionError):
            return self._json({"error": "temp is required, a number between -60 and 100"}, 400)
        device = str(body.get("device", "truck-1"))[:40]
        cargo = body.get("cargo") if body.get("cargo") in CARGO else "tomatoes"
        door = bool(body.get("door", False))
        try:
            hum = float(body["humidity"])
        except (KeyError, TypeError, ValueError):
            hum = None
        command, reason = decide_live(cargo, db.temps_for(device) + [temp], door)
        db.save_reading(device, cargo, temp, hum, door, command, reason)
        self._json({"command": command, "reason": reason})

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        except ValueError:
            return self._json({"error": "invalid JSON"}, 400)
        if path == "/api/explain":
            with lock:
                f = explain.facts(sim)
            return self._send(200, json.dumps(explain.explain(f)).encode())  # LLM call runs outside the lock
        if path == "/api/ingest":
            return self._ingest(body)
        with lock:
            if path == "/api/step":
                sim.step()
                if sim.k >= sim.state()["n"] and not sim.saved:
                    db.save_trip(explain.facts(sim), sim.ev)   # finished trips are stored automatically
                    sim.saved = True
            elif path == "/api/reset":
                sim.reset(body.get("cargo"))
            elif path == "/api/event":
                sim.event(body.get("type"))
            else:
                return self._send(404, b"{}")
            self._json()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print("ColdSense running at http://localhost:8000  (Ctrl+C to stop)")
    ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
