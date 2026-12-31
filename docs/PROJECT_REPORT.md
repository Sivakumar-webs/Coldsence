# ColdSense: Predictive Cold-Chain and Agri-Spoilage Agent
Project report

## 1. Problem statement
Perishable cargo (vegetables, fish, vaccines) travels on multi-stop routes. Temperature drifts slowly because of door openings, outside heat and weak cooling units. A normal alarm fires only after the limit is crossed, when shelf life has already been lost.

## 2. Objective
Build a software system whose agent predicts temperature problems and acts before the limit is crossed, then show the benefit against a plain threshold alarm in shelf life and rupees.

## 3. Proposed solution
Two identical simulated trucks run the same 12-hour, 5-stop route and the same events. Truck 1 uses a thermostat plus a threshold alarm. Truck 2 uses a predictive agent with three behaviours:
1. Pre-cooling 45 minutes before each scheduled door opening.
2. Trend prediction: the last hour of readings is extrapolated, and cooling is boosted if the forecast crosses the limit.
3. Fault handling: if cooling cannot keep up, it flags a possible compressor fault and speeds up unloading.

An optional LLM only explains the agent's decisions in plain English. It never controls the truck.

## 4. Architecture
```mermaid
flowchart LR
  ESP[ESP32 or virtual device] -- POST /api/ingest --> API
  UI[Dashboard in browser] -- REST --> API[server.py]
  API --> ENG[agent.py engine and agent]
  API --> DB[(SQLite db.py)]
  API --> EXP[explain.py LLM or template]
```

| File | Role |
|---|---|
| agent.py | Truck physics, Q10 shelf-life model, threshold controller, predictive agent, live decision rule |
| server.py | Standard-library HTTP server and JSON API |
| db.py | SQLite storage of finished trips and sensor readings, CSV export |
| explain.py | Plain-English explanation (Anthropic API if a key is set, otherwise a template) |
| static/index.html | Dashboard: chart, shelf life, reasoning log, history, live feed |
| simulate_esp32.py | Virtual device for testing the sensor pipeline |
| esp32/coldsense_node.ino | Sample firmware (not tested on hardware) |

## 5. Algorithms
Shelf-life consumption per hour = Q10^((T - Tref) / 10) / (base shelf life in hours). A higher Q10 means the cargo spoils faster as temperature rises. Cargo parameters: tomatoes (set 12 C, limit 15 C, 14 days, Q10 2.5), vaccines (5 C, 8 C, 30 days, Q10 3), fish (1 C, 4 C, 7 days, Q10 3).

Cargo temperature changes each 15-minute step by (heat gain - cooling). Heat gain = 0.12 x (outside - cargo) per hour, tripled while the door is open. Cooling = 4 C per hour x compressor effort x capacity. A compressor fault cuts capacity to 45 percent.

## 6. API
| Endpoint | Purpose |
|---|---|
| GET /api/state | Current simulation state |
| POST /api/step, /api/reset, /api/event | Advance, restart, or trigger door, fault or heat |
| POST /api/explain | Plain-English explanation of the situation |
| POST /api/ingest | Sensor reading in, cooling command out |
| GET /api/trips, /api/trips.csv, /api/readings | History and live feed |

## 7. Technology
Python 3.9+ (standard library only), SQLite, HTML/CSS/JavaScript, optional Anthropic API, sample Arduino C++ for ESP32.

## 8. Testing
13 automated tests cover the physics and agent, database and CSV export, sensor decision rules, LLM response parsing with a fake response and offline fallback, and the real HTTP server (validation errors, commands, trip saved exactly once). The virtual ESP32 was run in normal, door and fault scenarios against a live server.

## 9. Results (simulation, Rs 1,00,000 cargo)
| Scenario | Cargo | Peak temp, threshold truck (C) | Peak temp, agent truck (C) | Value saved (Rs) |
|---|---|---|---|---|
| Normal trip | tomatoes | 13.2 | 13.1 | 89 |
| Normal trip | vaccines | 8.8 | 7.3 | 214 |
| Normal trip | fish | 6.2 | 5.9 | 762 |
| Heatwave + compressor fault | tomatoes | 24.3 | 22.1 | 1,053 |
| Heatwave + compressor fault | vaccines | 22.8 | 20.4 | 1,410 |
| Heatwave + compressor fault | fish | 22.2 | 19.6 | 9,929 |

The agent truck stays cooler in every scenario. The benefit is small on a normal trip and grows with heat and faults. Values are simulated and depend on the model parameters above.

## 10. Limitations
- All temperatures come from a simulation or a virtual device. No real vehicle or cargo was measured.
- The agent is rule-based prediction (trend and schedule), not a trained machine-learning model.
- The ESP32 sketch has not been run on real hardware.
- The LLM explanation was tested with a fake response; the live API call needs the user's key.
- Single-user local app: no login, no multi-vehicle fleet view.
- Shelf-life parameters are representative values, not lab-calibrated.

## 11. Future scope
Real ESP32 deployment with a DS18B20 and door sensor, GPS routes and live weather, a model trained on real trip data, multi-truck fleet dashboard with user accounts, SMS alerts to drivers.

## 12. Conclusion
Acting on a prediction instead of an alarm reduces time spent above the safe limit and shelf life lost. ColdSense demonstrates this with a complete software stack: agent, API, database, dashboard and a sensor interface ready for hardware.
