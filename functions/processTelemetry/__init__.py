import json, math, uuid
from datetime import datetime, timezone
import azure.functions as func

def vpd_status(t, rh):
    svp = 0.6108 * math.exp(17.27 * t / (t + 237.3))
    vpd = round(svp * (1 - rh / 100), 2)
    if vpd < 0.4: status = "TOO HUMID"
    elif vpd < 1.2: status = "OPTIMAL"
    elif vpd < 1.6: status = "DRY"
    else: status = "STRESS"
    return vpd, status

def main(event: func.EventHubEvent, doc: func.Out[func.Document], signal: func.Out[str]):
    m = json.loads(event.get_body().decode("utf-8"))
    if m.get("scenario") != "S01":
        return
    vpd, status = vpd_status(float(m["temperature"]), float(m["humidity"]))
    now = datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    r = {"id": str(uuid.uuid4()), "deviceId": m["deviceId"], "scenario": "S01",
         "temperature": m["temperature"], "humidity": m["humidity"],
         "vpd": vpd, "status": status, "timestamp": now}
    doc.set(func.Document.from_dict(r))
    signal.set(json.dumps({"target": "reading", "arguments": [r]}))
