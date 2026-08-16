import os
import paho.mqtt.client as mqtt
from logger import general, status as log_status, alert as log_alert
from database import Database
from .core.handlers import handle_telemetry, handle_alert, handle_status
from .core.validation import parse_json


class MqttSubscriber:
    TOPIC_HANDLERS = {
        "warehouse/esp32/telemetry": handle_telemetry,
        "warehouse/esp32/alert": handle_alert,
        "warehouse/esp32/status": handle_status,
    }

    def __init__(self, db: Database):
        self.db = db
        self.host = os.getenv("MQTT_HOST", "localhost")
        self.port = int(os.getenv("MQTT_PORT", "1883"))

        self._client = mqtt.Client()

        tls_enabled = os.getenv("MQTT_TLS", "true").lower() in ("1", "true", "yes")
        if tls_enabled:
            self._client.tls_set()

        self._client.username_pw_set(
            os.getenv("MQTT_USERNAME", ""),
            os.getenv("MQTT_PASSWORD", ""),
        )
        self._client.on_connect = self._on_connect
        self._client.on_message = self._on_message

    def _on_connect(self, _client, _userdata, _flags, rc):
        if rc == 0:
            for topic in self.TOPIC_HANDLERS:
                _client.subscribe(topic)
            log_status(f"Subscribed to {len(self.TOPIC_HANDLERS)} topics")
        else:
            log_status(f"Connection failed (rc={rc})")

    def _on_message(self, _client, _userdata, msg):
        handler = self.TOPIC_HANDLERS.get(msg.topic)
        if handler is None:
            general(f"Unhandled topic: {msg.topic}")
            return

        try:
            data = parse_json(msg.payload)
            handler(self.db, data)
        except ValueError as e:
            log_alert(f"Rejected {msg.topic}: {e}")
        except Exception as e:
            log_alert(f"Failed {msg.topic}: {repr(e)}")

    def start(self):
        self._client.connect(self.host, self.port)
        log_status(f"Connecting to MQTT broker at {self.host}:{self.port}")
        self._client.loop_forever()
