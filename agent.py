"""ColdSense engine: truck physics, shelf-life model, threshold controller and predictive agent."""
import math

CARGO = {
    "tomatoes": dict(set=12, lim=15, ref=12, days=14, q=2.5),
    "vaccines": dict(set=5, lim=8, ref=5, days=30, q=3.0),
    "fish": dict(set=1, lim=4, ref=0, days=7, q=3.0),
}
DOORS = [8, 16, 24, 32, 40]   # tick numbers of the 5 delivery stops
N, DT, VALUE = 48, 0.25, 100000  # 48 ticks x 15 min = 12 h route, cargo worth Rs 1,00,000


def hm(k):
    m = k * 15
    return f"{m // 60:02d}:{m % 60:02d}"


def thermo(T, c):
    return 0.85 if T > c["set"] else 0.1


class Sim:
    def __init__(self, cargo="tomatoes"):
        self.reset(cargo)

    def reset(self, cargo=None):
        if cargo in CARGO:
            self.cargo = cargo
        elif not hasattr(self, "cargo"):
            self.cargo = "tomatoes"
        c = CARGO[self.cargo]
        self.k, self.door, self.fault, self.heat, self.fault_noted = 0, 0, False, False, False
        self.log = []
        self.saved, self.ev = False, set()  # saved: trip stored in DB; ev: events used this trip
        self.B = dict(T=c["set"], x=0.0, u=0.3, al=None, h=[c["set"]])            # threshold truck
        self.A = dict(T=c["set"], x=0.0, u=0.3, act=None, key="", h=[c["set"]])   # agent truck

    def note(self, msg):
        self.log.insert(0, f"{hm(self.k)}  {msg}")
        del self.log[7:]

    def event(self, kind):
        if kind == "door":
            self.door = 1
            self.note("Door opened manually.")
        elif kind == "fault":
            self.fault = not self.fault
            if self.fault:
                self.ev.add("fault")
            self.fault_noted = False
            self.note("Compressor capacity dropped to 45%." if self.fault else "Compressor restored.")
        elif kind == "heat":
            self.heat = not self.heat
            if self.heat:
                self.ev.add("heat")
            self.note("Heatwave: ambient +8°C." if self.heat else "Heatwave ended.")

    def step(self):
        if self.k >= N:
            return
        c, B, A = CARGO[self.cargo], self.B, self.A
        self.k += 1
        if self.k in DOORS:
            self.door = 1
        amb = 30 + 3 * math.sin(math.pi * self.k * DT / 12) + (8 if self.heat else 0)
        cap = 0.45 if self.fault else 1.0
        nd = next((d for d in DOORS if d > self.k), None)

        # Controller 1: thermostat + alarm that only reacts once the limit is crossed
        B["u"] = 1.0 if B["T"] > c["lim"] else thermo(B["T"], c)
        if B["T"] > c["lim"] and B["al"] is None:
            B["al"] = self.k
            self.note(f"Threshold truck: alarm fires at {B['T']:.1f}°C. Driver is only told now.")

        # Controller 2: predictive agent (pre-cools before doors, acts on temperature trend)
        h, n = A["h"], len(A["h"])
        slope = (h[-1] - h[max(0, n - 5)]) / min(4, n - 1) if n > 1 else 0.0
        Tp = A["T"] + slope * 4
        u, key = thermo(A["T"], c), ""
        if nd and nd - self.k <= 3 and A["T"] > c["set"] - 4:
            u, key = 1.0, f"pre{nd}"
            if A["key"] != key:
                self.note(f"Agent: door opens in {(nd - self.k) * 15} min. Pre-cooling to build a thermal buffer.")
        elif Tp > c["lim"] - 0.5:
            u, key = 1.0, "trend"
            if A["key"] != key:
                self.note(f"Agent: trend predicts {Tp:.1f}°C within an hour, before the {c['lim']}°C limit. Boosting cooling now.")
        if self.fault and u == 1.0 and slope > 0 and not self.fault_noted:
            self.fault_noted = True
            self.note("Agent: cooling output is not matching demand (possible compressor fault). Raising a maintenance ticket and prioritising the next drop.")
        if key and A["act"] is None:
            A["act"] = self.k
        A["u"], A["key"] = u, key

        # Physics + Q10 shelf-life consumption, identical for both trucks
        for X in (B, A):
            door_f = 1.5 if (X is A and self.fault_noted) else 3  # agent speeds up unloading after a fault
            gain = 0.12 * (amb - X["T"]) * (door_f if self.door else 1)
            X["T"] += (gain - 4 * X["u"] * cap) * DT
            X["x"] += c["q"] ** ((X["T"] - c["ref"]) / 10) / (c["days"] * 24) * DT
            X["h"].append(X["T"])
        if self.door:
            self.door -= 1
        if self.k >= N:
            self.note("Trip complete.")

    def state(self):
        return dict(cargo=self.cargo, cfg=CARGO[self.cargo], k=self.k, n=N, doors=DOORS, fault=self.fault,
                    heat=self.heat, A=self.A, B=self.B, log=self.log, done=self.k >= N,
                    saved=(self.B["x"] - self.A["x"]) * VALUE, clock=hm(self.k))


def decide_live(cargo, temps, door=False):
    """Same predictive rule for REAL sensor readings (one reading every ~15 min). Returns (command, reason)."""
    c, T, n = CARGO[cargo], temps[-1], len(temps)
    slope = (temps[-1] - temps[max(0, n - 5)]) / min(4, n - 1) if n > 1 else 0.0
    Tp = T + slope * 4
    if T > c["lim"]:
        return "cool_full", f"{T:.1f}C is above the {c['lim']}C limit"
    if Tp > c["lim"] - 0.5:
        return "cool_full", f"trend predicts {Tp:.1f}C within an hour"
    if T > c["set"] and n >= 3 and slope > 0.05:
        return "cool_full", "temperature keeps rising above the set point, boosting cooling (check the compressor if this continues)"
    if door:
        return "cool_boost", "door is open, boosting cooling to protect the cargo"
    if T > c["set"]:
        return "cool_normal", f"{T:.1f}C is above the {c['set']}C set point"
    return "idle", "within range"
