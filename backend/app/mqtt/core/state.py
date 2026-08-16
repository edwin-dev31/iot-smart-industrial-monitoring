import time
from logger import general

_devices: dict[str, dict] = {}
ALERT_TIMEOUT = 30


def _ensure(device_id: str) -> dict:
    if device_id not in _devices:
        _devices[device_id] = {
            "alert_active": False,
            "acknowledged": False,
            "email_sent": False,
            "last_alert_time": 0.0,
            "alert_type": None,
        }
    return _devices[device_id]


def touch(device_id: str) -> None:
    state = _ensure(device_id)
    now = time.time()

    if state["alert_active"] and now - state["last_alert_time"] > ALERT_TIMEOUT:
        state["alert_active"] = False
        state["email_sent"] = False
        state["alert_type"] = None

    state["last_alert_time"] = now
    state["alert_active"] = True


def is_new_alert(device_id: str, alert_type: str) -> bool:
    state = _ensure(device_id)

    if state["alert_type"] != alert_type:
        state["alert_type"] = alert_type
        state["acknowledged"] = False
        state["email_sent"] = True
        return True

    if state["email_sent"]:
        return False
    state["email_sent"] = True
    return True


def acknowledge(device_id: str) -> None:
    state = _ensure(device_id)
    state["acknowledged"] = True
    general(f"{device_id} acknowledged")
