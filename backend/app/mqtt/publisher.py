import os
import json
from logger import general
from paho.mqtt import publish
from .core.state import acknowledge


def publish_control(device_id: str, command: str, hostname: str | None = None) -> None:
    host = hostname or os.getenv("MQTT_HOST", "localhost")
    port = int(os.getenv("MQTT_PORT", "1883"))
    topic = f"warehouse/{device_id}/control"

    payload = json.dumps({"deviceId": device_id, "command": command})
    tls_enabled = os.getenv("MQTT_TLS", "true").lower() in ("1", "true", "yes")
    publish.single(
        topic,
        payload,
        hostname=host,
        port=port,
        tls={} if tls_enabled else None,
        auth={
            "username": os.getenv("MQTT_USERNAME", ""),
            "password": os.getenv("MQTT_PASSWORD", ""),
        },
    )
    general(f"Published to {topic}: {payload}")

    if command == "OFF":
        acknowledge(device_id)
