<p align="center">
  <img src="https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.13">
  <img src="https://img.shields.io/badge/MQTT-paho--mqtt-660066?style=for-the-badge&logo=mqtt&logoColor=white" alt="MQTT (paho-mqtt)">
  <img src="https://img.shields.io/badge/EMQX-Cloud%20Broker-17237c?style=for-the-badge&logoColor=white" alt="EMQX Cloud Broker">
  <img src="https://img.shields.io/badge/InfluxDB-2-22ADF6?style=for-the-badge&logo=influxdb&logoColor=white" alt="InfluxDB 2">
  <img src="https://img.shields.io/badge/Gmail-SMTP%20Alerts-EA4335?style=for-the-badge&logo=gmail&logoColor=white" alt="Gmail SMTP Alerts">
  <img src="https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker Compose">
  <img src="https://img.shields.io/badge/MIT-License-green?style=for-the-badge" alt="MIT License">
</p>

# Backend — MQTT subscriber, InfluxDB storage & email alerts

Python 3 service that powers the **IoT warehouse monitoring** solution. It
subscribes to the MQTT topics published by the ESP32 (Wokwi), validates every
message, stores readings in **InfluxDB** and sends **email alerts** when a
threshold is exceeded.

```
app/
├── main.py                 # entry point: wires InfluxClient + MqttSubscriber
├── logger.py               # colored console logger
├── database/
│   ├── base.py             # Database ABC (write / query / close)
│   └── influxdb.py         # InfluxClient (influxdb-client)
├── mqtt/
│   ├── subscriber.py       # MqttSubscriber, topics, dispatch
│   ├── publisher.py        # publish_control() acknowledge a device (OFF)
│   └── core/
│       ├── validation.py   # parse_json, require_float/str/str_enum
│       ├── handlers.py     # handle_telemetry / handle_alert / handle_status
│       ├── notifier.py     # send_alert_email (Gmail SMTP + HTML template)
│       └── state.py        # per-device alert state machine (30 s timeout)
└── mailer/
    ├── sender.py           # EmailSender (smtplib, string.Template)
    └── templates/
        └── alert.html      # HTML alert email template
```

## Requirements

- Python 3.10+ (developed against 3.13)
- Internet access to the EMQX broker (remote) — or the local Docker stack below

## Installation

```bash
cd backend
python -m venv venv                # create a virtual environment
venv\Scripts\activate              # Windows (bash: source venv/bin/activate)
pip install -r requirements.txt    # paho-mqtt, influxdb-client, python-dotenv
```

## Configuration

Copy the template and fill in the values:

```bash
Copy-Item example.env .env         # Windows PowerShell
cp example.env .env                # macOS / Linux
```

> `.env` is git-ignored. Never commit real credentials; keep `example.env`
> updated with placeholders only.

| Variable | Purpose | Default |
| -------- | ------- | ------- |
| `MQTT_HOST` | Broker host (EMQX Cloud endpoint or `localhost`) | `localhost` |
| `MQTT_PORT` | Broker port | `1883` |
| `MQTT_TLS` | `true` for TLS (cloud, 8883) / `false` for local dev | `true` |
| `MQTT_USERNAME` | Broker authentication username | — |
| `MQTT_PASSWORD` | Broker authentication password | — |
| `INFLUXDB_URL` | InfluxDB HTTP endpoint (`http://localhost:8086` locally) | `http://localhost:8086` |
| `INFLUXDB_TOKEN` | API token (used when no username/password) | — |
| `INFLUXDB_USERNAME` / `INFLUXDB_PASSWORD` | Basic auth alternative to the token | — |
| `INFLUXDB_ORG` | Organization | `iot` |
| `INFLUXDB_BUCKET` | Destination bucket | `sensors` |
| `EMAIL_SENDER` | Gmail account used to send alerts | — |
| `EMAIL_APP_PASSWORD` | Gmail *app password* (not the account password) | — |
| `EMAIL_TO` | Recipient of alert emails | — |

## Where to get the credentials

### EMQX broker (EMQX Cloud)

1. Sign in at **<https://cloud.emqx.com/console/>**.
2. Open your deployment → the **Overview** page shows the connection
   information: **host** and **port** (`8883` for TLS).
3. Create broker credentials under **Access Control → Authentication** → **Add**
   a username/password.
4. Put host/port/credentials in the `MQTT_*` vars.

Local alternative: run EMQX via Docker (below) — no credentials, `MQTT_TLS=false`,
port `1883`.

### InfluxDB API token

1. Log in to your InfluxDB instance (cloud or the local Docker one).
2. UI → **Load Data** → **API Tokens** → **Generate API Token** →
   **Read/Write token** (scoped to the `sensors` bucket) or **All Access**.
3. Copy the token into `INFLUXDB_TOKEN`.

Docs: <https://docs.influxdata.com/influxdb/v2/admin/tokens/create-token/>

### Gmail app password

1. Enable **2-Step Verification** on the Google account.
2. Go to **<https://myaccount.google.com/apppasswords>**.
3. Create an app password (e.g. for *Mail*), copy the 16-character string into
   `EMAIL_APP_PASSWORD` and set `EMAIL_SENDER` = the account address.

## Local infrastructure with Docker

For offline / local development both broker and database can run as containers.
The file `docker-compose.yml` starts:

| Service | Ports | Default access |
| ------- | ----- | -------------- |
| EMQX broker | `1883` MQTT, `8083` WS | Dashboard `http://localhost:18083` → `admin` / `public` |
| InfluxDB 2 | `8086` | UI `http://localhost:8086` → `admin` / `admin123`, org `iot`, bucket `sensors`, token `warehouse-dev-token` |

```bash
cd backend
docker compose up -d
```

Point `.env` at it:

```env
MQTT_HOST=localhost
MQTT_PORT=1883
MQTT_TLS=false

INFLUXDB_URL=http://localhost:8086
INFLUXDB_TOKEN=warehouse-dev-token
INFLUXDB_ORG=iot
INFLUXDB_BUCKET=sensors
```

> ⚠ The Docker EMQX runs **without authentication** (development only). The EMQX
> Cloud deployment is the production boundary (TLS + auth). See
> [`doc/security.md`](../doc/security.md).

## Run

```bash
cd backend
venv\Scripts\activate        # enter the venv you created
cd app
python main.py
```

The service blocks (MQTT `loop_forever`). Terminal shows colored tags:
`STATUS`, `TELEMETRY`, `ALERT`, `NOTIFIER`, `GENERAL`.

It subscribes to:

- `warehouse/esp32/telemetry`
- `warehouse/esp32/alert`
- `warehouse/esp32/status`

(defined in `app/mqtt/subscriber.py`, `TOPIC_HANDLERS`).

### Acknowledge an alarm (publish `control`)

```python
from mqtt import publish_control

publish_control("esp32", "OFF")
```

Publishing `OFF` turns off the device LED/buzzer and suppresses further alert
emails for the current cycle.

## Data in InfluxDB

All points are written to the `sensors` bucket (org `iot`) as:

| Measurement | Fields | Tags |
| ----------- | ------ | ---- |
| `telemetry` | `temperature`, `humidity` | `device_id` |
| `alert` | `temperature`, `humidity` | `device_id`, `alert_type`, `message` |
| `status` | `status_code` (1/0) | `device_id`, `status` |

Example query (Flux) for the last 20 telemetry points:

```flux
from(bucket: "sensors")
  |> range(start: -1h)
  |> filter(fn: (r) => r._measurement == "telemetry")
  |> sort(columns: ["_time"], desc: true)
  |> limit(n: 20)
```

## See also

- General docs: [`doc/`](../doc/) (architecture, hardware, topics, security)
- Firmware: [`wokwi-project/`](../wokwi-project/)
- Broker console: <https://cloud.emqx.com/console/>