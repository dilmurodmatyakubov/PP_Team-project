import paho.mqtt.client as mqtt
from models import Payload
from config import MQTT_BROKER, MQTT_PORT, MQTT_TLS_ENABLED, MQTT_AUTH_ANONYMOUS, MQTT_TOPIC_PREFIX, DEVICE_IDS
from threading import Lock
import logging

logging.basicConfig(level=logging.INFO)

class MQTTService:
    def __init__(self):
        self.client = mqtt.Client()
        self.client.on_connect = self.on_connect
        self.client.on_message = self.on_message
        self.client.on_disconnect = self.on_disconnect
        self.client.tls_set_context(purpose=mqtt.tls.Purpose.CLIENT_AUTH, cert_reqs=mqtt.tls.CERT_REQUIRED)
        self.client.tls_insecure_set(False)
        self.client.username_pw_set(None, None)
        self.client.connect(MQTT_BROKER, MQTT_PORT, 60)
        self.client.subscribe(f"{MQTT_TOPIC_PREFIX}/airquality/#")
        self.latest_readings = {device_id: None for device_id in DEVICE_IDS}
        self.lock = Lock()
        self.connection_status = False
        self.last_message_time = None
        self.validation_errors = []

    def start(self):
        self.client.loop_start()

    def stop(self):
        self.client.loop_stop()

    def get_latest_readings(self):
        with self.lock:
            return self.latest_readings

    def on_connect(self, client, userdata, flags, rc):
        logging.info(f"Connected with result code {rc}")
        self.connection_status = True

    def on_message(self, client, userdata, msg):
        try:
            payload = Payload.from_dict(msg.payload.decode('utf-8'))
            if payload.device_id in DEVICE_IDS:
                with self.lock:
                    self.latest_readings[payload.device_id] = payload
                logging.info(f"Received valid payload for {payload.device_id}: {payload}")
            else:
                logging.warning(f"Invalid device_id {payload.device_id} in message {msg.topic}")
        except (ValidationError, ValueError) as e:
            logging.error(f"Invalid payload in message {msg.topic}: {e}")
            self.validation_errors.append(str(e))

    def on_disconnect(self, client, userdata, rc):
        logging.info(f"Disconnected with result code {rc}")
        self.connection_status = False

if __name__ == '__main__':
    mqtt_service = MQTTService()
    mqtt_service.start()
    try:
        while True:
            pass
    except KeyboardInterrupt:
        mqtt_service.stop()
