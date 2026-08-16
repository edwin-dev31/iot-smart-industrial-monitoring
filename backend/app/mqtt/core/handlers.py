from logger import general, status as log_status, alert as log_alert, telemetry as log_telemetry
from database import Database
from .validation import require_float, require_str, require_str_enum
from .notifier import send_alert_email
from .state import touch, is_new_alert


def handle_telemetry(db: Database, data: dict) -> None:
    device_id = require_str(data, "deviceId")
    temperature = require_float(data, "temperature")
    humidity = require_float(data, "humidity")

    db.write(
        measurement="telemetry",
        fields={"temperature": temperature, "humidity": humidity},
        tags={"device_id": device_id},
    )
    log_telemetry(f"{device_id}: temp={temperature}, hum={humidity}")


def handle_alert(db: Database, data: dict) -> None:
    device_id = require_str(data, "deviceId")
    alert_type = require_str_enum(data, "type", {"TEMPERATURE", "HUMIDITY", "BOTH"})
    temperature = require_float(data, "temperature")
    humidity = require_float(data, "humidity")
    message = require_str(data, "message")

    db.write(
        measurement="alert",
        fields={"temperature": temperature, "humidity": humidity},
        tags={"device_id": device_id, "alert_type": alert_type, "message": message},
    )
    log_alert(f"{device_id}: type={alert_type}, msg={message}")

    touch(device_id)
    if is_new_alert(device_id, alert_type):
        send_alert_email(data)


def handle_status(db: Database, data: dict) -> None:
    device_id = require_str(data, "deviceId")
    status_val = require_str_enum(data, "status", {"ONLINE", "OFFLINE"})

    db.write(
        measurement="status",
        fields={"status_code": 1 if status_val == "ONLINE" else 0},
        tags={"device_id": device_id, "status": status_val},
    )
    log_status(f"{device_id}: {status_val}")
