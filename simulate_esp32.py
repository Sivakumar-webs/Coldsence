"""Virtual ESP32: sends fake sensor readings to a running ColdSense server and obeys its cooling command.
Lets you demo and test the whole sensor pipeline without hardware.
    python simulate_esp32.py --scenario fault --cargo tomatoes
Scenarios: normal | door (door opens every 6th reading) | fault (compressor loses 55% power after reading 8)"""
import argparse, json, random, time, urllib.request
from agent import CARGO

EFFECT = {"cool_full": 1.0, "cool_boost": 0.7, "cool_normal": 0.5, "idle": 0.0}  # degrees removed per reading


def post(server, payload):
    req = urllib.request.Request(server + "/api/ingest", data=json.dumps(payload).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=5) as r:
        return json.load(r)


def run(server="http://localhost:8000", cargo="tomatoes", scenario="normal", count=24, interval=0.5,
        device="virtual-esp32", seed=1):
    rnd, T, cmd, out = random.Random(seed), float(CARGO[cargo]["set"]), "idle", []
    for i in range(count):
        door = scenario == "door" and i % 6 == 5
        eff = EFFECT[cmd] * (0.45 if scenario == "fault" and i >= 8 else 1.0)
        T += 0.35 + (2.0 if door else 0.0) - eff + rnd.gauss(0, 0.05)   # 0.35 = heat leaking in per reading
        r = post(server, {"device": device, "cargo": cargo, "temp": round(T, 1), "door": door})
        cmd = r["command"]
        out.append((round(T, 1), cmd))
        print(f"#{i + 1:02d} temp {T:5.1f}C door {'open' if door else 'shut'} -> {cmd:11s} ({r['reason']})")
        time.sleep(interval)
    return out


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--server", default="http://localhost:8000")
    a.add_argument("--cargo", default="tomatoes", choices=list(CARGO))
    a.add_argument("--scenario", default="normal", choices=["normal", "door", "fault"])
    a.add_argument("--count", type=int, default=24)
    a.add_argument("--interval", type=float, default=0.5)
    a = a.parse_args()
    run(a.server, a.cargo, a.scenario, a.count, a.interval)
