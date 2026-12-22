from __future__ import annotations
import os
import random
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from flask import Flask, jsonify, render_template, request

ROOT = Path(__file__).resolve().parent
DB = ROOT / "irrigation.db"
app = Flask(__name__)
lock = Lock()
state = {"mode":"AUTO","pump_on":False,"moisture":48.0,"temperature":25.0,"humidity":62.0,"rain_probability":18,"last_updated":None}

def now():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")

def db_connect():
    return sqlite3.connect(DB)

def init_db():
    with db_connect() as db:
        db.execute("CREATE TABLE IF NOT EXISTS readings (id INTEGER PRIMARY KEY, recorded_at TEXT, moisture REAL, temperature REAL, humidity REAL, rain_probability INTEGER, pump_on INTEGER, mode TEXT)")
        db.execute("CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, recorded_at TEXT, event TEXT, detail TEXT)")

def event(name, detail):
    with db_connect() as db:
        db.execute("INSERT INTO events(recorded_at,event,detail) VALUES(?,?,?)",(now(),name,detail))

# Initialize the SQLite tables when the app process starts (including Gunicorn).
init_db()

def tick():
    with lock:
        state["moisture"] = round(max(10,min(90,state["moisture"] + random.uniform(-3.2,2.1) + (1.8 if state["pump_on"] else -0.6))),1)
        state["temperature"] = round(max(15,min(40,state["temperature"] + random.uniform(-.5,.5))),1)
        state["humidity"] = round(max(25,min(95,state["humidity"] + random.uniform(-1.8,1.8))),1)
        state["rain_probability"] = int(max(0,min(100,state["rain_probability"] + random.randint(-5,5))))
        if state["mode"] == "AUTO":
            desired = state["moisture"] < 35 and state["rain_probability"] < 60
            if state["moisture"] >= 65 or state["rain_probability"] >= 60:
                desired = False
            if desired != state["pump_on"]:
                state["pump_on"] = desired
                event("Pump started" if desired else "Pump stopped","Automatic mode adjusted irrigation using simulated conditions.")
        state["last_updated"] = now()
        result = dict(state)
    with db_connect() as db:
        db.execute("INSERT INTO readings(recorded_at,moisture,temperature,humidity,rain_probability,pump_on,mode) VALUES(?,?,?,?,?,?,?)",
                   (result["last_updated"],result["moisture"],result["temperature"],result["humidity"],result["rain_probability"],int(result["pump_on"]),result["mode"]))
    return result

@app.get("/")
def home():
    return render_template("index.html")

@app.get("/api/status")
def status():
    return jsonify(tick())

@app.get("/api/history")
def history():
    limit = min(max(request.args.get("limit",24,type=int),1),100)
    with db_connect() as db:
        rows = db.execute("SELECT recorded_at,moisture,temperature,humidity,rain_probability,pump_on,mode FROM (SELECT * FROM readings ORDER BY id DESC LIMIT ?) ORDER BY id",(limit,)).fetchall()
    keys = ["recorded_at","moisture","temperature","humidity","rain_probability","pump_on","mode"]
    return jsonify([dict(zip(keys,row)) for row in rows])

@app.get("/api/events")
def events():
    with db_connect() as db:
        rows = db.execute("SELECT recorded_at,event,detail FROM events ORDER BY id DESC LIMIT 12").fetchall()
    return jsonify([{"recorded_at":r[0],"event":r[1],"detail":r[2]} for r in rows])

@app.post("/api/mode")
def set_mode():
    payload = request.get_json(silent=True) or {}
    mode = str(payload.get("mode","")).upper()
    if mode not in ("AUTO","MANUAL"):
        return jsonify({"error":"Mode must be AUTO or MANUAL."}),400
    with lock:
        changed = state["mode"] != mode
        state["mode"] = mode
        pump = state["pump_on"]
    if changed:
        event("Mode changed","Irrigation mode set to " + mode + ".")
    return jsonify({"mode":mode,"pump_on":pump})

@app.post("/api/pump")
def set_pump():
    payload = request.get_json(silent=True) or {}
    if not isinstance(payload.get("on"),bool):
        return jsonify({"error":"Provide a boolean on value."}),400
    with lock:
        if state["mode"] != "MANUAL":
            return jsonify({"error":"Switch to MANUAL mode before controlling the pump."}),409
        changed = state["pump_on"] != payload["on"]
        state["pump_on"] = payload["on"]
        pump = state["pump_on"]
    if changed:
        event("Pump started" if pump else "Pump stopped","Pump changed using the manual dashboard control.")
    return jsonify({"pump_on":pump})

@app.post("/api/reset-demo")
def reset_demo():
    with lock:
        state.update({"mode":"AUTO","pump_on":False,"moisture":48.0,"temperature":25.0,"humidity":62.0,"rain_probability":18,"last_updated":now()})
    event("Demo reset","Simulation values returned to their starting state.")
    return jsonify({"ok":True})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
