# IoT Warehouse Monitoring — Project Documentation

Documentation for the capstone **IoT environmental monitoring in an industrial environment**: a smart food-storage warehouse that must never exceed `37 °C` or `70 %` relative humidity.

This folder covers the whole solution (firmware + broker + backend + storage). On top of these Markdown notes, the same information is available as a formal

## The challenge

Detect, store and alert **in real time** when temperature or humidity cross the
thresholds, following the "design everything" rule: hardware, communication,
storage, a dashboard and cybersecurity on every layer.

## Solution at a glance

| Component                         | Role                                                        | Location                        |
| --------------------------------- | ----------------------------------------------------------- | ------------------------------- |
| ESP32 firmware (DHT22 + buzzer + LED) | Reads sensors, publishes telemetry/alert/status, receives control | [`wokwi-project/`](../wokwi-project/) |
| EMQX MQTT broker (cloud)          | Relay of messages between devices and backend, TLS + auth   | remote (`*.emqxcloud.com`)      |
| Python backend                    | Subscribes topics, validates payloads, stores and notifies  | [`backend/`](../backend/)       |
| InfluxDB 2 (NoSQL time-series)    | Stores `telemetry`, `alert` and `status` points             | remote / [`docker-compose`](../backend/docker-compose.yml) |
| Gmail SMTP                        | Sends the alert email                                        | configured via `backend/.env`   |


## Docs index

| Document | Contents |
| -------- | -------- |
| [architecture.md](architecture.md) | Component diagram and data flow (telemetry, alert, status, control) |
| [hardware.md](hardware.md) | Elements used, circuit and pin mapping of the ESP32 board |
| [mqtt-topics.md](mqtt-topics.md) | Topics, payload JSON, field tables, QoS and alert state machine |
| [security.md](security.md) | Cybersecurity measures: TLS, auth, validation, secret handling |
| [wokwi-project/README](../wokwi-project/README.md) | Simulator project setup + quick reference of topics and payloads |
| [wokwi-project/docs/vscode-guide](../wokwi-project/docs/vscode-guide.md) | VS Code guide: PlatformIO + Wokwi extensions |
| [backend/README](../backend/README.md) | Backend install, tokens, Docker and usage |

## How it works (30 seconds)

1. The Wokwi ESP32 boots, connects to Wi-Fi and to EMQX Cloud over TLS (`8883`).
2. Every **5 seconds** it reads the DHT22 and publishes `telemetry`.
3. If a reading exceeds the thresholds it also publishes `alert` and lights the
   on-device LED + buzzer.
4. The backend is subscribed to all topics, validates every payload, writes
   `telemetry`/`alert`/`status` points to InfluxDB and sends one email per alert
   cycle.
5. An operator can acknowledge the alarm from the backend (`control` topic with
   `OFF`), which turns off LED/buzzer and suppresses further alert emails until
   the condition clears.

## Learn more

- Project challenge: environmental monitoring of a food warehouse.
- Thresholds: temperature > **37 °C**, humidity > **70 %**.
- Device: ESP32 DevKit-C v4 simulated in [Wokwi](https://wokwi.com).
- Broker: [EMQX Cloud](https://cloud.emqx.com/console/).
- Storage: [InfluxDB](https://docs.influxdata.com/influxdb/v2/).