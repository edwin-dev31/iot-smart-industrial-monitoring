# MQTT Topics & Payloads

The ESP32 device publishes three topics and subscribes to one control topic.
The broker is **EMQX Cloud** on port `8883` over TLS. The backend subscribes to
the three publish topics and uses the control topic only to acknowledge alarms.

## Topic overview

| Topic | Direction | QoS | Retain | Frequency |
| ----- | --------- | --- | ------ | --------- |
| `warehouse/esp32/telemetry` | device → broker | 0 | no | every 5 s |
| `warehouse/esp32/alert`     | device → broker | 0 | no | every 5 s while threshold exceeded |
| `warehouse/esp32/status`    | device → broker | 0 | **yes** | on connect + on alert state change |
| `warehouse/esp32/control`   | backend → device | 0 | no | on demand (acknowledge) |

Thresholds: temperature > **37 °C**, humidity > **70 %**.

---

## `warehouse/esp32/status`

Lifecycle / state signal, kept as a retained message so late subscribers see the
last known state.

### Payload

```json
{
  "deviceId": "esp32",
  "status": "ONLINE",
  "alert": false,
  "timestamp": 123456
}
```

| Field | Type | Description |
| ----- | ---- | ----------- |
| `deviceId` | string | Device identifier |
| `status` | string | `"ONLINE"` or `"OFFLINE"` |
| `alert` | boolean | Whether the local alert (LED/buzzer) is currently active |
| `timestamp` | integer | Uptime in milliseconds |

**Backend:** `handle_status` stores measurement `status` encoding ONLINE as `1`
and OFFLINE as `0`.

---

## `warehouse/esp32/telemetry`

Current sensor readings, published every 5 seconds.

### Payload

```json
{
  "deviceId": "esp32",
  "temperature": 25.4,
  "humidity": 60.0,
  "timestamp": 123456
}
```

| Field | Type | Description |
| ----- | ---- | ----------- |
| `deviceId` | string | Device identifier |
| `temperature` | float | Temperature in °C |
| `humidity` | float | Relative humidity in % |
| `timestamp` | integer | Uptime in milliseconds |

Both `temperature` and `humidity` must be numeric. Non-numeric values are
rejected by the backend (see *Validation* below).

**Backend:** `handle_telemetry` stores measurement `telemetry` tagged by
`device_id`.

---

## `warehouse/esp32/alert`

Published every 5 seconds while a reading exceeds a threshold. The local
LED + buzzer are activated the first time, and again after the condition
re-triggers.

### Payload

```json
{
  "deviceId": "esp32",
  "type": "TEMPERATURE",
  "temperature": 38.5,
  "humidity": 65.0,
  "message": "Threshold exceeded",
  "timestamp": 123456
}
```

| Field | Type | Description |
| ----- | ---- | ----------- |
| `deviceId` | string | Device identifier |
| `type` | string | `"TEMPERATURE"`, `"HUMIDITY"` or `"BOTH"` |
| `temperature` | float | Current temperature in °C |
| `humidity` | float | Current relative humidity in % |
| `message` | string | Alert description |
| `timestamp` | integer | Uptime in milliseconds |

`type` must be one of the three enum values; `temperature` and `humidity` must
be numeric.

**Backend:** `handle_alert` stores measurement `alert` (tagged by `device_id`,
`alert_type` and `message`) and sends **one email per alert cycle**. An email is
re-sent only if the alert type changes, and is suppressed after an `OFF`
acknowledgement.

---

## `warehouse/esp32/control`

Published by the backend to command the device (currently only acknowledge).

### Payload

```json
{
  "deviceId": "esp32",
  "command": "OFF"
}
```

| Field | Type | Description |
| ----- | ---- | ----------- |
| `deviceId` | string | Target device identifier |
| `command` | string | `"OFF"` — deactivates LED and buzzer |

**Device side-effect:** the firmware turns off LED/buzzer, marks the alert as
acknowledged and re-publishes `status`.

**Backend side-effect:** publishing `"OFF"` also calls `acknowledge(device_id)`
in the state tracker, suppressing further alert emails until the alert
condition naturally clears. See `backend/app/mqtt/publisher.py`.


## Alert state machine

```mermaid
graph LR
    A[Safe] -->|1. Condición peligrosa| B[Alert<br/>email sent]
    B -->|2. ACK via OFF| C[Alert continues<br/>no email]
    C -->|3. Condition clears<br/>30s timeout| A
    B -->|3. Condition clears<br/>30s timeout| A
    
    style A fill:#4caf50,stroke:#2e7d32,color:#fff
    style B fill:#f44336,stroke:#c62828,color:#fff
    style C fill:#ff9800,stroke:#e65100,color:#fff
```

- `touch()` refreshes a 30 second timer on every incoming alert.
- If no alerts arrive for 30 seconds, the state resets to `Safe`.
- A change in `alert_type` (`TEMPERATURE` → `HUMIDITY`) also resets the cycle
  and triggers a new email.

Source: `backend/app/mqtt/core/state.py`.