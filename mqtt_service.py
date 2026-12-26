
import json
import logging
import queue
import threading
from datetime import datetime, timezone

import paho.mqtt.client as mqtt

from models import Payload, ValidationError
from config import (
    MQTT_BROKER,
    MQTT_PORT,
    DEVICE_IDS,
    CLASSROOM_POLLUTION_THRESHOLDS,
)
from database import Database

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TOPIC_PREFIX = "group09/#"

# After an alert, re-arm it only when the value falls
# to 90% of the threshold or lower.
ALERT_RESET_RATIO = 0.90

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

        self._above_threshold = {
            device_id: {
                pollutant: False
                for pollutant in CLASSROOM_POLLUTION_THRESHOLDS
            }
            for device_id in DEVICE_IDS
        }

        self.database = Database()
        self.db_queue = queue.Queue()
        self.db_worker = None
        self.db_stop = object()

        self._started = False

        self.client = mqtt.Client(
            callback_api_version=mqtt.CallbackAPIVersion.VERSION2
        )

        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.on_disconnect = self.on_disconnect

        self.client.tls_set()
        self.client.tls_insecure_set(False)

    def start(self):
        if self._started:
            return

        if self.database.initialize():
            logger.info("Database initialized")
        else:
            logger.error(
                "Database unavailable; database writes may fail"
            )

        self.db_worker = threading.Thread(
            target=self._database_worker,
            daemon=True,
            name="database-worker"
        )
        self.db_worker.start()

        self.client.connect_async(
            MQTT_BROKER,
            MQTT_PORT,
            keepalive=60
        )
        self.client.loop_start()

        self._started = True
        logger.info("MQTT service started")

    def stop(self):
        if not self._started:
            return

        self.client.disconnect()
        self.client.loop_stop()

        self.db_queue.put(self.db_stop)

        if self.db_worker and self.db_worker.is_alive():
            self.db_worker.join(timeout=10)

        self._started = False
        logger.info("MQTT service stopped")

    def _database_worker(self):
        while True:
            item = self.db_queue.get()

            try:
                if item is self.db_stop:
                    return

                operation = item[0]

                if operation == "reading":
                    _, topic, payload = item
                    self.database.save_reading(topic, payload)

                elif operation == "event":
                    _, topic, payload, pollutant, value = item
                    self.database.save_event(
                        topic,
                        payload,
                        pollutant,
                        value
                    )

            except Exception:
                logger.exception("Database worker error")

            finally:
                self.db_queue.task_done()

    def on_connect(
        self, client, userdata, flags, reason_code, properties
    ):
        if reason_code == 0:
            with self.lock:
                self.connection_status = True

            logger.info("Connected to MQTT broker")
            client.subscribe(TOPIC_PREFIX)

        else:
            logger.error(
                "MQTT connection failed: %s",
                reason_code
            )

    def on_disconnect(
        self, client, userdata, disconnect_flags,
        reason_code, properties
    ):
        with self.lock:
            self.connection_status = False
            self.last_received_at = {
                device_id: None for device_id in DEVICE_IDS
            }

        logger.warning("MQTT disconnected: %s", reason_code)

    def _check_thresholds(self, topic, payload):
        device_id = payload["device_id"]

        for pollutant, threshold in (
            CLASSROOM_POLLUTION_THRESHOLDS.items()
        ):
            value = payload.get(pollutant)

            if value is None:
                continue

            reset_level = threshold * ALERT_RESET_RATIO

            with self.lock:
                was_above = self._above_threshold[
                    device_id
                ][pollutant]

                if was_above:
                    # Stay in alert state until the value
                    # drops sufficiently below the threshold.
                    is_above = value > reset_level
                else:
                    # Trigger a new alert only above threshold.
                    is_above = value > threshold

                self._above_threshold[
                    device_id
                ][pollutant] = is_above

            if is_above and not was_above:
                self.db_queue.put(
                    (
                        "event",
                        topic,
                        payload,
                        pollutant,
                        value
                    )
                )

                logger.warning(
                    "Threshold exceeded: %s, %s = %s (limit: %s)",
                    device_id,
                    pollutant,
                    value,
                    threshold
                )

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

            reading = payload.to_dict()
            received_at = datetime.now(timezone.utc)

            with self.lock:
                self.latest_readings[payload.device_id] = reading
                self.last_received_at[payload.device_id] = received_at
                self.last_message_time = received_at

            self.db_queue.put(
                ("reading", msg.topic, reading)
            )

            self._check_thresholds(msg.topic, reading)

            logger.info(
                "Received data from %s",
                payload.device_id
            )

        except (
            UnicodeDecodeError,
            json.JSONDecodeError,
            ValidationError,
            KeyError,
            TypeError,
            ValueError
        ) as exc:
            logger.error("Invalid MQTT message: %s", exc)

            with self.lock:
                self.validation_errors.append(str(exc))

    def get_latest_readings(self):
        with self.lock:
            return {
                device_id: (
                    reading.copy() if reading else None
                )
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
                        received_at.isoformat()
                        if received_at else None
                    )
                    for device_id, received_at
                    in self.last_received_at.items()
                },
                "database_queue_size": self.db_queue.qsize()
            }

    def get_last_received_times(self):
        with self.lock:
            return self.last_received_at.copy()


if __name__ == "__main__":
    service = MQTTService()

    try:
        service.start()

        while True:
            threading.Event().wait(1)

    except KeyboardInterrupt:
        pass

    finally:
        service.stop()
