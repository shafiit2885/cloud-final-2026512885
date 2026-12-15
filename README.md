# SenseCloud S01: Tomato Greenhouse

**Name:** Shafi Abdur Raj (샤피 압두르 라즈) | **Student ID:** 2026512885 | **Scenario:** S01 | **Customer:** a farm co-op in Gimhae that monitors a tomato greenhouse.

> **Platform note.** The brief asks for Azure (IoT Hub, Functions, Cosmos DB, SignalR, Event Grid, Logic Apps, Azure Monitor). I built this project on **Railway** instead. Data is stored in a **SQLite database file** on the Railway service, not in Cosmos DB. The Azure items in the brief are replaced as listed in the table below.

| Brief item | Azure service in the brief | What I used |
|---|---|---|
| Device to cloud | IoT Hub (MQTT) | Wokwi ESP32-S3 sends HTTPS POST to the Railway API |
| Archive of raw messages | IoT Hub route to Blob Storage | Every reading is stored in the database (no Blob archive) |
| Processing | processTelemetry Function | `POST /api/telemetry` in `app.py` (FastAPI) |
| Database | Cosmos DB | SQLite file on the Railway service |
| API | HTTP Function with CORS | `GET /api/getReadings`, `GET /api/getHistory` (same origin as the dashboard) |
| Live dashboard | Azure SignalR | WebSocket at `/ws` |
| Email alert | Event Grid + Logic App | Check in `app.py` plus the Resend email API |
| Silent-device alert | Azure Monitor | Background task in `app.py` (10-minute limit) plus Resend |

## 1. Architecture
```mermaid
flowchart LR
W[Wokwi ESP32-S3 + DHT22] -->|HTTPS POST every 30 s| A[Railway service: FastAPI app.py]
A -->|compute vpd + status| DB[(SQLite database)]
A -->|WebSocket /ws| D[Dashboard]
D -->|GET /api/getReadings, /api/getHistory| A
A -->|temperature outside 15 to 32 C| R[Resend email API] --> M[Email]
A -->|no data for 10 min| R
```

## 2. Resource inventory
Railway has no resource tags, so the `course = cloud-final` and `scenario = S01` tags from the brief could not be added. The project name and repository name carry the scenario instead.

| Name | Type | Tier or plan | Region | Notes |
|---|---|---|---|---|
| cloud-final-2026512885 | Railway service (Python, FastAPI) | Trial plan | <<REGION>> | Runs `app.py` and serves the dashboard |
| readings.db | SQLite file inside the service | n/a | same as service | Stores every reading |
| Resend | Email API | Free | n/a | Sends alert emails over HTTPS |
| Wokwi project | Simulator | Free | n/a | ESP32-S3 + DHT22 |
| cloud-final-2026512885 | GitHub repository | Free | n/a | Source code |

## 3. VPD and status
Device ID `s01-2026512885`, `scenario` = `"S01"`, interval 30 seconds. `T` is temperature in °C and `RH` is relative humidity in %.

```
svp = 0.6108 × exp(17.27 × T / (T + 237.3))
vpd = svp × (1 − RH / 100)       (rounded to 2 decimals, stored as vpd)
```

The status is chosen from the rounded value: below 0.4 TOO HUMID, 0.4 up to 1.2 OPTIMAL, 1.2 up to 1.6 DRY, 1.6 or higher STRESS. Each status has its own colour on the dashboard.

| Temperature (°C) | Humidity (%) | vpd | Status | Email |
|---|---|---|---|---|
| 24 | 75 | 0.75 | OPTIMAL | No |
| 30 | 45 | 2.33 | STRESS | No |

**Alert rule:** temperature outside 15 to 32 °C sends an email with the subject `[S01] Greenhouse ALERT: <temperature> C, <humidity> %`. **Silent device:** an email is sent when no telemetry arrives for 10 minutes.
**Dashboard widget:** minimum and maximum vpd over the last 20 readings, computed in the browser.

## 4. Extension: C3 history API and chart
`GET /api/getHistory?start=<UTC ISO time>&to=<UTC ISO time>` returns the readings in that range from the database (newest 1000 at most). The dashboard converts the times picked by the user to UTC and draws a line chart of vpd.
**Why I chose it:** growers need to see how long the greenhouse stayed outside the optimal band, not only the current value. It builds on the readings API, so it needs no new cloud service.

## 5. App settings
Values are set in Railway **Variables** and are not in the repository: `DEVICE_KEY` (shared password between Wokwi and the API), `RESEND_API_KEY`, `ALERT_TO` (the email that receives alerts). `secrets.h` in Wokwi holds the API URL and the device key and is in `.gitignore`.

## 6. Problems and solutions
1. **Server crashed on startup (PostgreSQL).** I first used a Railway PostgreSQL database, but the app crashed with `connection ... socket ... failed` because the database URL was not reaching the service. I replaced it with a SQLite file so the app has no database connection to configure.
2. **Wokwi WiFi kept retrying and the sensor read failed.** The sketch only printed dots, and `DHT read failed` appeared. I corrected the DHT pin to match the wire (GPIO15, since GPIO32 does not exist on the ESP32-S3) and switched to the Adafruit DHT library. **Result:** after these changes the serial monitor prints `HTTP 200` for every reading.
3. **502 "Application failed to respond" on the Railway domain.** I read the Deploy Logs to find the cause, then made the app start even when the `static` folder is missing. **Result:** after uploading the new `app.py` and redeploying, the dashboard opens and shows readings.

## 7. Demo video
https://drive.google.com/file/d/1H9-ZIu_273JAibY59_KD1i9Qt0e3KVPx/view?usp=drive_link
