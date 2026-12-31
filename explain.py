"""Plain-language explanation of the agent's decisions.
The LLM only EXPLAINS what the rule-based agent already decided; it never controls the truck.
Uses the Anthropic API through the standard library (no pip install). Without ANTHROPIC_API_KEY it falls back to a template."""
import json, os, urllib.request
from agent import CARGO, hm

MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")


def facts(sim):
    c = CARGO[sim.cargo]
    A, B = sim.A, sim.B
    return dict(
        cargo=sim.cargo, time=hm(sim.k), set_temp=c["set"], limit=c["lim"],
        agent_temp=round(A["T"], 1), threshold_temp=round(B["T"], 1),
        agent_peak=round(max(A["h"]), 1), threshold_peak=round(max(B["h"]), 1),
        alarm_time=hm(B["al"]) if B["al"] is not None else None,
        agent_first_action=hm(A["act"]) if A["act"] is not None else None,
        heatwave=sim.heat, compressor_fault=sim.fault,
        shelf_life_hours_saved=round((B["x"] - A["x"]) * c["days"] * 24, 2),
        rupees_saved=round((B["x"] - A["x"]) * 100000),
        recent_events=list(reversed(sim.log[:6])),
    )


def template(f):
    s = [f"At {f['time']} the agent truck is at {f['agent_temp']}°C (target {f['set_temp']}°C), "
         f"while the threshold truck is at {f['threshold_temp']}°C."]
    if f["agent_first_action"]:
        s.append(f"The agent started acting at {f['agent_first_action']}, "
                 + (f"but the simple alarm only reacted at {f['alarm_time']}." if f["alarm_time"]
                    else "and the simple alarm has not needed to react yet."))
    else:
        s.append("Conditions are normal, so the agent has not needed to intervene yet.")
    if f["compressor_fault"]:
        s.append("Cooling is not keeping up, which looks like a compressor fault, so a maintenance ticket is raised.")
    if f["heatwave"]:
        s.append("The heatwave is pushing outside heat into the cargo, so cooling is boosted early.")
    if f["rupees_saved"] > 0:
        s.append(f"Acting early has saved about ₹{f['rupees_saved']:,} of cargo value.")
    return " ".join(s)


def call_llm(f):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        return None
    prompt = ("You explain decisions of a cold-chain monitoring agent to a truck owner with no technical background. "
              "Using ONLY the JSON facts below, write 3 to 4 short sentences in plain English: what happened, "
              "what the agent did and why, and what it saved. Do not invent numbers.\n\n" + json.dumps(f))
    body = json.dumps({"model": MODEL, "max_tokens": 300,
                       "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=body, method="POST", headers={
        "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.load(r)
        text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text").strip()
        return text or None
    except Exception:
        return None


def explain(f):
    text = call_llm(f)
    if text:
        return {"text": text, "source": "LLM (" + MODEL + ")"}
    return {"text": template(f), "source": "offline template (set ANTHROPIC_API_KEY to use the LLM)"}
