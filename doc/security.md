# Cybersecurity

The system applies security at every layer in the data path: transport,
broker access, application validation and secret handling.

## Transport — MQTT over TLS

- The device connects to EMQX Cloud on port `8883` (MQTT over TLS) using
  `WiFiClientSecure`.
- The firmware pins the **ISRG Root X1** certificate (Let's Encrypt) as the
  trust anchor (`wokwi-project/src/main.cpp`), so the TLS handshake rejects any
  broker that does not present a valid Let's Encrypt chain.
- The Python backend also connects with TLS (`subscriber.py` calls `tls_set()`)
  and with broker credentials. TLS is controlled by the `MQTT_TLS` env var:

  | Value | Use |
  | ----- | --- |
  | `true` (default) | EMQX Cloud, port 8883 |
  | `false` | local `docker-compose` EMQX, port 1883 — development only |

## Broker access control

- EMQX Cloud enforces **username + password authentication** (`MQTT_USERNAME` /
  `MQTT_PASSWORD`). Clients that fail authentication cannot connect.
- The local `docker-compose.yml` EMQX intentionally runs **without
  authentication** — it is for development only and must not be used for
  anything real. The cloud deployment is the production boundary.

## Application-level input validation

The backend treats every MQTT message as untrusted input
(`backend/app/mqtt/core/validation.py`):

- Payloads must be valid UTF-8 JSON (`parse_json`).
- Required fields are type-checked before use (`require_float`, `require_str`).
- Enumerations are checked against an allow-list: alert `type` and status
  values (`require_str_enum`).
- Invalid payloads are rejected and logged, never written to InfluxDB.

This prevents malformed or forged messages from polluting the time-series data
or triggering spurious alerts.

## Storage access

- InfluxDB calls authenticate either with an **API token** or with
  username/password credentials from `.env` (`influxdb.py`).
- The token should be scoped with the **least privilege** needed (write to the
  `sensors` bucket, read for dashboards) instead of an all-access token.
- The production InfluxDB endpoint is reached over HTTPS
  (`INFLUXDB_URL=https://...`); local development uses `http://localhost:8086`.

## Secrets handling

- Real credentials (broker user/password, InfluxDB token, Gmail app password)
  live only in `backend/.env`, which is **git-ignored** (see `.gitignore`).
- `example.env` is the committed template with placeholders.
- Firmware credentials (broker host, `MQTT_USER`/`MQTT_PASSWORD` and the broker
  CA certificate) live in `wokwi-project/include/secrets.h`, which is
  **git-ignored**; `include/secrets.h.example` is the committed template.
  The firmware `#include "secrets.h"` and reads everything from those macros,
  so no secret lives in committed source code.
- Gmail uses an **App Password**, not the account password
  (created at https://myaccount.google.com/apppasswords after enabling 2FA).
- Do not commit `.env`, `secrets.h`, `*.pem`/`*.key` files, or paste tokens into
  documentation.

## Alert behavior hardening

- **Email deduplication**: only one email is sent per alert cycle, re-sent only
  if the alert type changes. An attacker flooding the `alert` topic cannot
  trigger an email storm (`state.py`).
- **Acknowledge mechanism**: the `OFF` control publishes `acknowledge(device)`,
  muting further emails while the alarm stays active.
- **30 s inactivity timeout**: the alert state auto-resets if no alert arrives
  within 30 seconds, so a stuck device that keeps reporting stale alerts is
  eventually treated as normal.

## Known limitations / recommendations

- MQTT payloads are not cryptographically signed; the broker credentials are
  the only device-side identity. For stronger assurance, enable EMQX per-topic
  ACLs or device certificates (X.509 client auth).
- The alert state machine is **in-memory**; it resets on backend restart.
  For long-running deployments, persist state or add device liveness checks.
- Rotate the InfluxDB token and EMQX password periodically, and regenerate the
  Gmail app password if it leaks.