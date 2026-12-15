import asyncio, math, os, time
from contextlib import asynccontextmanager
from datetime import datetime
import httpx, psycopg
from psycopg.rows import dict_row
from fastapi import FastAPI, Header, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import sqlite3
from datetime import timezone

from urllib.parse import urlparse
_u = os.environ.get("DATABASE_URL", "")
print("DBCHECK length:", len(_u), "prefix ok:", _u.startswith("postgresql://"), "host:", urlparse(_u).hostname, flush=True)
DEVICE_ID = "s01-2026512885"
clients, last_seen, silent_sent = set(), time.time(), False

def query(sql, args=()):
    sql = (sql.replace("%s", "?").replace("::numeric", "").replace("::float", "")
           .replace("serial PRIMARY KEY", "integer PRIMARY KEY")
           .replace("timestamptz DEFAULT now()", "text DEFAULT (strftime('%Y-%m-%dT%H:%M:%f+00:00','now'))"))
    args = [a.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000+00:00") if isinstance(a, datetime) else a for a in args]
    con = sqlite3.connect("/data/readings.db" if os.path.isdir("/data") else "readings.db")
    con.row_factory = sqlite3.Row
    with con:
        rows = [dict(r) for r in con.execute(sql, args).fetchall()]
    con.close()
    for r in rows:
        if "ts" in r: r["ts"] = datetime.fromisoformat(r["ts"])
    return rows

def out(r):
    r["timestamp"] = r.pop("ts").isoformat()
    return r

def vpd_status(t, rh):
    vpd = round(0.6108 * math.exp(17.27 * t / (t + 237.3)) * (1 - rh / 100), 2)
    if vpd < 0.4: return vpd, "TOO HUMID"
    if vpd < 1.2: return vpd, "OPTIMAL"
    if vpd < 1.6: return vpd, "DRY"
    return vpd, "STRESS"

async def email(subject, text):
    try:
        async with httpx.AsyncClient() as h:
            r = await h.post("https://api.resend.com/emails",
                headers={"Authorization": "Bearer " + os.environ["RESEND_API_KEY"]},
                json={"from": "onboarding@resend.dev", "to": [os.environ["ALERT_TO"]],
                      "subject": subject, "text": text})
            print("email", r.status_code, r.text, flush=True)
    except Exception as e:
        print("email failed:", e, flush=True)

async def watchdog():
    global silent_sent
    while True:
        await asyncio.sleep(30)
        if not silent_sent and time.time() - last_seen > 600:
            silent_sent = True
            await email("[S01] Device silent", f"No telemetry from {DEVICE_ID} for 10 minutes.")

@asynccontextmanager
async def lifespan(app):
    query("""CREATE TABLE IF NOT EXISTS readings (id serial PRIMARY KEY, "deviceId" text,
      temperature real, humidity real, vpd real, status text, ts timestamptz DEFAULT now())""")
    task = asyncio.create_task(watchdog())
    yield
    task.cancel()

app = FastAPI(lifespan=lifespan)
COLS = '"deviceId", round(temperature::numeric,1)::float AS temperature, round(humidity::numeric,1)::float AS humidity, round(vpd::numeric,2)::float AS vpd, status, ts'

class Telemetry(BaseModel):
    deviceId: str
    scenario: str
    temperature: float
    humidity: float

@app.post("/api/telemetry")
async def telemetry(m: Telemetry, x_device_key: str = Header("")):
    global last_seen, silent_sent
    if x_device_key != os.environ["DEVICE_KEY"]:
        raise HTTPException(401)
    if m.deviceId != DEVICE_ID or m.scenario != "S01":
        raise HTTPException(400)
    last_seen, silent_sent = time.time(), False
    vpd, status = vpd_status(m.temperature, m.humidity)
    row = out(query(f'INSERT INTO readings ("deviceId",temperature,humidity,vpd,status) VALUES (%s,%s,%s,%s,%s) RETURNING {COLS}',
                    (m.deviceId, m.temperature, m.humidity, vpd, status))[0])
    for ws in list(clients):
        try: await ws.send_json(row)
        except Exception: clients.discard(ws)
    if not 15 <= m.temperature <= 32:
        asyncio.create_task(email(f"[S01] Greenhouse ALERT: {m.temperature} C, {m.humidity} %",
                                  "Temperature is outside 15 to 32 C."))
    return row

@app.get("/api/getReadings")
def readings():
    return [out(r) for r in query(f"SELECT {COLS} FROM readings ORDER BY ts DESC LIMIT 50")]

@app.get("/api/getHistory")
def history(to: datetime, start: datetime):
    return [out(r) for r in query(f"SELECT {COLS} FROM readings WHERE ts BETWEEN %s AND %s ORDER BY ts DESC LIMIT 1000", (start, to))]

@app.websocket("/ws")
async def live(ws: WebSocket):
    await ws.accept()
    clients.add(ws)
    try:
        while True: await ws.receive_text()
    except WebSocketDisconnect:
        clients.discard(ws)

app.mount("/", StaticFiles(directory="static", html=True))
