# ColdSense: Predictive Cold-Chain & Agri-Spoilage Agent

Software-only solution for the "Cold-Chain & Agri-Spoilage Preventive Agent" problem statement.
A simulated refrigerated truck (12-hour route, 5 delivery stops) is run twice on identical events:
a **threshold-alarm truck** and a **predictive-agent truck**. Shelf life is computed with a Q10 spoilage model.

## Run
Needs only Python 3.9+ (no pip install). Double-click `run.bat` (Windows) or `./run.sh` (Mac/Linux), or:

    python server.py        # open http://localhost:8000
    python -m unittest discover -s tests

## Structure
- `agent.py`   physics, Q10 shelf-life model, threshold controller, predictive agent
- `server.py`  stdlib HTTP server + JSON API (`/api/state`, `/api/step`, `/api/event`, `/api/reset`)
- `static/index.html`  live dashboard (temperature chart, shelf life, agent reasoning log)
- `tests/`     unit tests

## How the agent works
1. **Pre-cooling:** 45 min before a scheduled delivery stop it cools extra, so the door opening does not push cargo over the limit.
2. **Trend prediction:** it extrapolates the last hour of temperature; if the forecast crosses the limit it boosts cooling before the alarm would fire.
3. **Fault handling:** if cooling cannot match demand it flags a possible compressor fault, raises a maintenance ticket and speeds up the next unloading.

Shelf-life rate = Q10^((T - Tref)/10) / base-life. Cargo value at risk is Rs 1,00,000 per trip.

## LLM explanation (optional)
`explain.py` turns the agent's decision into a plain-English paragraph. The LLM only explains, it never controls the truck.

    export ANTHROPIC_API_KEY=your_key     # Windows CMD: set ANTHROPIC_API_KEY=your_key
    python server.py

Without a key it uses an offline template, so the app always works.

## Database and history
Finished trips are saved to `coldsense.db` (SQLite, created automatically). The dashboard shows trip history and `Download CSV` exports it.

## Real sensors (ESP32)
`POST /api/ingest` with JSON `{"device":"truck-1","cargo":"tomatoes","temp":13.2,"door":false}` returns
`{"command":"cool_full|cool_boost|cool_normal|idle","reason":"..."}`. Readings are stored and shown in "Live sensor feed".
Example sketch: `esp32/coldsense_node.ino` (written but not tested on hardware).

    curl -X POST localhost:8000/api/ingest -d '{"temp":14.2}'

## Extend to real hardware later
Replace `Sim.step()` inputs with ESP32 MQTT readings (BME280/DHT22, door switch) and send the cooling command back over MQTT.

## Demo without hardware
With the server running, in a second terminal:

    python simulate_esp32.py --scenario fault     # also: normal, door

A virtual ESP32 sends readings and obeys the cooling command. Watch "Live sensor feed" on the dashboard.

## Documentation
`docs/PROJECT_REPORT.md` has the problem statement, architecture, algorithms, API, testing, results and limitations.

## Honest status
Tested: 13 automated tests, HTTP server, virtual device. Not tested: the ESP32 sketch on real hardware, and the live LLM call with a real API key.
