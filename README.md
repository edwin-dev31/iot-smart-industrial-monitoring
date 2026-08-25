<p align="center">
  <img src="https://img.shields.io/badge/ESP32-DevKit--C%20V4-E7352C?style=for-the-badge&logo=espressif&logoColor=white" alt="ESP32">
  <img src="https://img.shields.io/badge/PlatformIO-Arduino-F5822A?style=for-the-badge&logoColor=white" alt="PlatformIO">
  <img src="https://img.shields.io/badge/Wokwi-Simulator-000000?style=for-the-badge&logoColor=white" alt="Wokwi">
  <img src="https://img.shields.io/badge/Python-3.13-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.13">
  <img src="https://img.shields.io/badge/MQTT-TLS%208883-660066?style=for-the-badge&logo=mqtt&logoColor=white" alt="MQTT TLS">
  <img src="https://img.shields.io/badge/EMQX-Cloud-17237c?style=for-the-badge&logoColor=white" alt="EMQX">
  <img src="https://img.shields.io/badge/InfluxDB-2-22ADF6?style=for-the-badge&logo=influxdb&logoColor=white" alt="InfluxDB">
  <img src="https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker">
</p>

# IoT Capstone — Warehouse Environmental Monitoring

Real-time monitoring system for a **food storage warehouse** that must never exceed **37 °C** or **70%** relative humidity. End-to-end solution: ESP32 firmware simulated in Wokwi + MQTT broker (EMQX Cloud) + Python backend + time-series storage (InfluxDB) + email alerts.

> Follows the "design everything" rule: hardware, communication, persistence and cybersecurity at every layer.

## Architecture

```mermaid
flowchart TB
    Wokwi["Wokwi / ESP32<br>DHT22 + buzzer + LED + servo"]
    EMQX["EMQX Cloud<br>TLS 8883 + auth"]
    Backend["Python Backend<br>validation + InfluxDB + email"]
    DB["InfluxDB 2<br>telemetry / alert / status"]

    Wokwi -- "telemetry / alert / status" --> EMQX
    EMQX -- "subscribe 3 topics" --> Backend
    Backend -- "write points" --> DB
    Backend -- "control OFF" --> EMQX
    EMQX -- "control" --> Wokwi

    style Wokwi fill:#e1f5fe,stroke:#01579b
    style EMQX fill:#fff3e0,stroke:#e65100
    style Backend fill:#e8f5e9,stroke:#2e7d32
    style DB fill:#fce4ec,stroke:#c62828
```

**How it works in 30 seconds:** ESP32 reads DHT22 every 5s → publishes `telemetry`; if thresholds are exceeded it publishes `alert` and activates LED/buzzer/servo → backend validates, writes to InfluxDB and sends one email per alert cycle → operator can silence it with `control OFF`.

Details: [`doc/architecture.md`](doc/architecture.md)

## Repository Structure

```
capstone/
├── wokwi-project/        # ESP32 firmware (C++ / Arduino / PlatformIO)
│   ├── src/main.cpp      # WiFi, MQTT, DHT22, alerts logic
│   ├── include/secrets.h.example  # Credentials template (git-ignored)
│   ├── diagram.json      # Wokwi circuit
│   ├── platformio.ini    # Board az-delivery-devkit-v4 + lib_deps
│   └── docs/vscode-guide.md
├── backend/              # Python service: subscriber + storage + alerts
│   ├── app/main.py       # Entry point
│   ├── app/mqtt/         # subscriber, publisher, validation, state machine
│   ├── app/database/     # InfluxClient
│   ├── app/mailer/       # Gmail SMTP + HTML template
│   ├── docker-compose.yml# Local EMQX + InfluxDB
│   └── requirements.txt
├── doc/                  # Formal documentation
│   ├── architecture.md
│   ├── hardware.md
│   ├── mqtt-topics.md
│   ├── security.md
└── assets/               # Images
```

## Components

| Component | Technology | Role |
|---|---|---|
| Firmware | C++ Arduino on ESP32 DevKit-C v4 | Reads DHT22, publishes MQTT, local alert |
| Simulation | Wokwi (`diagram.json`) | Breadboard + DHT22 + buzzer + LED + servo |
| Broker | EMQX Cloud (8883/TLS) | Pub/sub relay, user/pass authentication |
| Backend | Python 3.13 + `paho-mqtt` | Subscribes, validates, persists, notifies |
| Storage | InfluxDB 2 (`sensors` / org `iot`) | Time-series data |
| Notifier | Gmail SMTP-SSL (`smtplib`) | HTML email per alert cycle |

## MQTT Topics

| Topic | Direction | Retain | Frequency |
|---|---|---|---|
| `warehouse/esp32/telemetry` | device → broker | no | every 5s |
| `warehouse/esp32/alert` | device → broker | no | every 5s while threshold exceeded |
| `warehouse/esp32/status` | device → broker | **yes** | on connect + state change |
| `warehouse/esp32/control` | backend → device | no | on demand (`OFF`) |

**Thresholds:** `TEMP > 37 °C` or `HUM > 70%` → `type: TEMPERATURE | HUMIDITY | BOTH`.

Payloads and 30s state machine: [`doc/mqtt-topics.md`](doc/mqtt-topics.md)

## Hardware

| ESP32 Pin | Destination | Notes |
|---|---|---|
| GPIO 13 | DHT22 data (SDA) | One-wire |
| GPIO 26 | Buzzer + | Active high |
| GPIO 27 | Red LED via 220 Ω | Active high |
| GPIO 33 | Servo PWM | 0° normal / 90° alert |
| 5V / GND | Breadboard rails | Power |

Full circuit in `wokwi-project/diagram.json`. Details: [`doc/hardware.md`](doc/hardware.md)

## Quick Start

### 1. Firmware (Wokwi + PlatformIO)

```bash
cd wokwi-project
cp include/secrets.h.example include/secrets.h  # edit with EMQX credentials + CA cert
# Open in VS Code → PlatformIO: Build → Wokwi: Start Simulator
```

Requires VS Code + PlatformIO and Wokwi extensions. Step-by-step guide: [`wokwi-project/docs/vscode-guide.md`](wokwi-project/docs/vscode-guide.md)

Libs (`platformio.ini`): `DHT sensor library`, `PubSubClient`, `ArduinoJson`, `ESP32Servo`.

### 2. Backend

```bash
cd backend
python -m venv venv && venv\Scripts\activate  # Windows | source venv/bin/activate
pip install -r requirements.txt
Copy-Item example.env .env   # fill MQTT_HOST/PORT/TLS, INFLUXDB_*, EMAIL_*
python app/main.py           # loop_forever, colored logs: STATUS/TELEMETRY/ALERT
```

**Local infrastructure (optional):**

```bash
cd backend
docker compose up -d   # EMQX 1883 + InfluxDB 8086 (admin/admin123, iot/sensors)
# .env for local: MQTT_HOST=localhost MQTT_PORT=1883 MQTT_TLS=false
#                INFLUXDB_URL=http://localhost:8086 INFLUXDB_TOKEN=warehouse-dev-token
```

Cloud credentials (EMQX, InfluxDB token, Gmail app password): see [`backend/README.md`](backend/README.md)

### 3. Verify Data (InfluxDB Flux)

```flux
from(bucket: "sensors") |> range(start: -1h)
  |> filter(fn: (r) => r._measurement == "telemetry")
  |> sort(columns: ["_time"], desc: true) |> limit(n: 20)
```

## Documentation

| Document | Contents |
|---|---|
| [`doc/architecture.md`](doc/architecture.md) | Component diagram and data flows |
| [`doc/hardware.md`](doc/hardware.md) | Parts, circuit and pin mapping |
| [`doc/mqtt-topics.md`](doc/mqtt-topics.md) | Topics, JSON payloads, QoS and state machine |
| [`doc/security.md`](doc/security.md) | TLS, auth, validation, secrets handling |
| [`wokwi-project/README.md`](wokwi-project/README.md) | Simulator setup + topic reference |
| [`backend/README.md`](backend/README.md) | Backend install, tokens, Docker and usage |

Formal Typst/PDF report: [`doc/capstone-doc.typ`](doc/capstone-doc.typ) / [`doc/capstone-doc.pdf`](doc/capstone-doc.pdf)

## Security

- **Transport:** MQTT over TLS 8883 with `WiFiClientSecure` + ISRG Root X1 cert; backend uses `tls_set()`.
- **Broker:** EMQX Cloud requires username/password; local `docker-compose` without auth is development only.
- **Validation:** every payload is validated (`parse_json`, `require_float/str/str_enum`) before writing to InfluxDB.
- **Secrets:** `backend/.env` and `wokwi-project/include/secrets.h` are git-ignored; only `example.env` / `secrets.h.example` are versioned.
- **Alerts:** deduplication (1 email per cycle), `acknowledge(OFF)` and 30s timeout prevent spam.

See [`doc/security.md`](doc/security.md) for limitations and recommendations (ACLs, state persistence, token rotation).
