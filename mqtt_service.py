import json
import logging
import threading
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

from models import Payload, ValidationError
from config import (
    MQTT_BROKER,
    MQTT_PORT,
    DEVICE_IDS,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TOPIC_PREFIX = "group09/#"

VALID_TOPICS = {
    f"group09/airquality/{device_id}": device_id
    for device_id in DEVICE_IDS
}


class MQTTService:
    def __init__(self):
        self.lock = threading.RLock()
        self.latest_readings = {
            device_id: None for device_id in DEVICE_IDS
        }
        self.last_received_at = {
            device_id: None for device_id in DEVICE_IDS
        }
        self.connection_status = False
        self.last_message_time = None
        self.validation_errors = []

        self.client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2
        )

        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.on_disconnect = self.on_disconnect

        self.client.tls_set()
        self.client.tls_insecure_set(False)

        self._started = False

    def start(self):
        if self._started:
            return

        self.client.connect_async(
            MQTT_BROKER,
            MQTT_PORT,
            keepalive=60
        )
        self.client.loop_start()
        self._started = True

    def stop(self):
        if self._started:
            self.client.disconnect()
            self.client.loop_stop()
            self._started = False

    def on_connect(self, client, userdata, flags, reason_code, properties):
        if reason_code == 0:
            with self.lock:
                self.connection_status = True

            logger.info("Connected to MQTT broker")
            client.subscribe(TOPIC_PREFIX)
        else:
            logger.error("MQTT connection failed: %s", reason_code)

    def on_disconnect(
        self, client, userdata, disconnect_flags, reason_code, properties
    ):
        with self.lock:
            self.connection_status = False
            self.last_received_at = {
                device_id: None for device_id in DEVICE_IDS
            }

        logger.warning("MQTT disconnected: %s", reason_code)

    def on_message(self, client, userdata, msg):
        try:
            expected_device = VALID_TOPICS.get(msg.topic)

            if expected_device is None:
                raise ValidationError(
                    f"Unsupported MQTT topic: {msg.topic}"
                )

            data = json.loads(msg.payload.decode("utf-8"))
            payload = Payload.from_dict(data)

            if payload.device_id != expected_device:
                raise ValidationError(
                    "Topic device ID does not match payload device_id"
                )

            with self.lock:
                self.latest_readings[payload.device_id] = payload.to_dict()
                self.last_received_at[payload.device_id] = datetime.now(timezone.utc)
                self.last_message_time = datetime.now(timezone.utc)

            logger.info("Received data from %s", payload.device_id)

        except (UnicodeDecodeError, json.JSONDecodeError, ValidationError) as exc:
            logger.error("Invalid MQTT message: %s", exc)

            with self.lock:
                self.validation_errors.append(str(exc))

    def get_latest_readings(self):
        with self.lock:
            return {
                device_id: reading.copy() if reading else None
                for device_id, reading in self.latest_readings.items()
            }

    def get_status(self):
        with self.lock:
            return {
                "connected": self.connection_status,
                "last_message_time": (
                    self.last_message_time.isoformat()
                    if self.last_message_time else None
                ),
                "validation_errors": list(self.validation_errors),
                "last_received_at": {
                    device_id: (
                        last_received_at.isoformat()
                        if last_received_at else None
                    )
                    for device_id, last_received_at in self.last_received_at.items()
                },
            }

    def get_last_received_times(self):
        with self.lock:
            return self.last_received_at.copy()
