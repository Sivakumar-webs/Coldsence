"""SQLite storage (standard library). Tables: trips (finished simulations) and readings (real sensor data)."""
import csv, io, os, sqlite3, time


def conn():
    path = os.environ.get("COLDSENSE_DB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "coldsense.db"))
    c = sqlite3.connect(path)
    c.row_factory = sqlite3.Row
    c.executescript("""
    CREATE TABLE IF NOT EXISTS trips(id INTEGER PRIMARY KEY, ts TEXT, cargo TEXT, heatwave INT, fault INT,
        agent_peak REAL, threshold_peak REAL, alarm_time TEXT, agent_action_time TEXT,
        shelf_hours_saved REAL, rupees_saved INT);
    CREATE TABLE IF NOT EXISTS readings(id INTEGER PRIMARY KEY, ts TEXT, device TEXT, cargo TEXT,
        temp REAL, humidity REAL, door INT, command TEXT, reason TEXT);""")
    return c


def now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def save_trip(f, events):
    with conn() as c:
        c.execute("INSERT INTO trips(ts,cargo,heatwave,fault,agent_peak,threshold_peak,alarm_time,agent_action_time,"
                  "shelf_hours_saved,rupees_saved) VALUES(?,?,?,?,?,?,?,?,?,?)",
                  (now(), f["cargo"], int("heat" in events), int("fault" in events), f["agent_peak"],
                   f["threshold_peak"], f["alarm_time"], f["agent_first_action"],
                   f["shelf_life_hours_saved"], f["rupees_saved"]))


def list_trips(limit=20):
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM trips ORDER BY id DESC LIMIT ?", (limit,))]


def trips_csv():
    rows = list_trips(100000)
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["id", "ts", "cargo", "heatwave", "fault", "agent_peak", "threshold_peak", "alarm_time",
                "agent_action_time", "shelf_hours_saved", "rupees_saved"])
    for r in reversed(rows):
        w.writerow([r[k] for k in ["id", "ts", "cargo", "heatwave", "fault", "agent_peak", "threshold_peak",
                                    "alarm_time", "agent_action_time", "shelf_hours_saved", "rupees_saved"]])
    return out.getvalue()


def save_reading(device, cargo, temp, humidity, door, command, reason):
    with conn() as c:
        c.execute("INSERT INTO readings(ts,device,cargo,temp,humidity,door,command,reason) VALUES(?,?,?,?,?,?,?,?)",
                  (now(), device, cargo, temp, humidity, int(door), command, reason))


def temps_for(device, n=5):
    with conn() as c:
        rows = c.execute("SELECT temp FROM readings WHERE device=? ORDER BY id DESC LIMIT ?", (device, n - 1)).fetchall()
    return [r["temp"] for r in reversed(rows)]


def recent_readings(limit=5):
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM readings ORDER BY id DESC LIMIT ?", (limit,))]
