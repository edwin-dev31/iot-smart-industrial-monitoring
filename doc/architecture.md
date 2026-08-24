# Architecture

## Overview

The system follows a classic IoT publish/subscribe topology with an MQTT broker
in the middle. The device side only publishes; the backend side subscribes,
validates, persists and notifies. The broker is the only component that is
always online, which decouples the firmware from the backend lifecycle.

```mermaid
flowchart TB
 subgraph subGraph0["Dispositivo IoT"]
        Wokwi["Wokwi / ESP32<br>- DHT22 temp/hum<br>- buzzer + LED<br>- subscribe control"]
  end
 subgraph subGraph1["Broker MQTT"]
        EMQX["EMQX Cloud<br>TLS 8883<br>auth: user/pass"]
  end
 subgraph Backend["Backend"]
        Python["Python backend<br>- validate payloads<br>- InfluxDB writes<br>- email alerts"]
  end
 subgraph subGraph3["Base de Datos"]
        InfluxDB["InfluxDB time-series<br>measurements:<br>telemetry, alert, status"]
  end
    Wokwi -- publish telemetry<br> and alert status --> EMQX
    EMQX -- subscribe<br>3 topics --> Python
    Python -- escribe datos --> InfluxDB
    EMQX -- publish control --> Wokwi

    style Wokwi fill:#e1f5fe,stroke:#01579b
    style EMQX fill:#fff3e0,stroke:#e65100
    style Python fill:#e8f5e9,stroke:#2e7d32
    style InfluxDB fill:#fce4ec,stroke:#c62828
```

## Components

| Component                 | Technology / implementation                                  |
| ------------------------- | ------------------------------------------------------------ |
| Device firmware           | C++ (Arduino framework) on ESP32 DevKit-C v4, DHT22 sensor   |
| Circuit / simulation      | Wokwi, breadboard half, buzzer, red LED + 220 Ω resistor     |
| MQTT broker               | EMQX Cloud (dedicated deployment), port 8883 over TLS        |
| Backend subscriber        | Python + `paho-mqtt`, TLS + broker auth                      |
| Payload validation        | `parse_json`, `require_float`, `require_str`, `require_str_enum` |
| Storage                   | `influxdb-client` writes points to bucket `sensors` (org `iot`) |
| Email notifier            | Gmail SMTP-SSL via `smtplib`, HTML template (`string.Template`) |
| Alert state machine       | Per-device in-memory tracker (30 s timeout, email dedup, ack) |

## Message flows

### Telemetry loop (every 5 seconds)

1. Firmware reads DHT22 (`dht.readTemperature()` / `readHumidity()`).
2. Publishes `warehouse/esp32/telemetry` (deviceId, temperature, humidity, timestamp).
3. Backend handler `handle_telemetry` validates the fields and writes a point
   to measurement `telemetry` tagged by `device_id`.
4. Values are only rejected if they are not numeric.

### Alert flow (threshold exceeded)

1. `temperature > 37 °C` or `humidity > 70 %` triggers the alert path on device.
2. Firmware publishes `warehouse/esp32/alert` with a `type` of
   `TEMPERATURE`, `HUMIDITY` or `BOTH`, and activates buzzer + LED.
3. Backend `handle_alert` writes measurement `alert`, calls `touch()` (refresh
   the 30 s activity timer) and, only if it is a *new* alert cycle, sends the
   email (`notifier.send_alert_email`).

### Status flow

1. Firmware publishes `warehouse/esp32/status` **with retain=true** when it
   connects and on every local alert state change (`ONLINE`).
2. Backend `handle_status` writes measurement `status` with a boolean
   encoding (`1` = ONLINE, `0` = OFFLINE).

### Control / acknowledgement (operator to device)

1. The backend publishes `warehouse/esp32/control` with `{"command": "OFF"}`
   (`publish_control` in `backend/app/mqtt/publisher.py`).
2. Firmware receives it, calls `turnOffAlert()`, raises `alertAcknowledged` and
   publishes a `status` update.
3. Backend side-effect: publishing `OFF` calls `acknowledge(device_id)`, which
   suppresses further alert emails until the alert condition clears.

## Alert state machine (backend)

```mermaid
graph TD
    A[Safe] -->|Condición peligrosa| B[Alert<br/>email sent]
    B -->|ACK via OFF| C[Alert continues<br/>no email]
    B -->|Condición clears<br/>30s timeout| A
    C -->|Condición clears<br/>30s timeout| A
    
    style A fill:#c8e6c9,stroke:#2e7d32
    style B fill:#ffcdd2,stroke:#c62828
    style C fill:#fff9c4,stroke:#f57f17
```

- `touch()` refreshes a 30 second timer every time an alert message arrives.
- If no alert arrives for 30 seconds the state resets to `Safe`.
- A change in `alert_type` (`TEMPERATURE` → `HUMIDITY`) also resets the cycle
  and triggers a new email.
- `acknowledge()` is the only way to mute emails while the alarm is still active.

Source: `backend/app/mqtt/core/state.py`.