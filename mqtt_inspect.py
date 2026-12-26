
import json
import ssl
from datetime import datetime, timezone

import paho.mqtt.client as mqtt


BROKER = "mqtt.digi2t.uz"
PORT = 8883
TOPIC_FILTER = "group09/#"


def on_connect(client, userdata, flags, reason_code, properties):
    print("\nMQTT connection result:", reason_code)

    if reason_code == 0:
        print("TLS connection successful!")

        result, message_id = client.subscribe(TOPIC_FILTER)

        print("Subscription:", TOPIC_FILTER)
        print("Subscribe result:", result)
    else:
        print("MQTT connection rejected:", reason_code)


def on_message(client, userdata, message):
    print("\n" + "=" * 65)
    print("TOPIC:", message.topic)
    print("RECEIVED:", datetime.now(timezone.utc).isoformat())

    try:
        payload = json.loads(message.payload.decode("utf-8"))

        print("JSON TYPE:", type(payload).__name__)

        if isinstance(payload, dict):
            print("\nMESSAGE FIELDS:")

            for key, value in payload.items():
                print(
                    f"  {key}: "
                    f"{type(value).__name__} = {value}"
                )

        print("\nFULL JSON:")
        print(json.dumps(payload, indent=2, ensure_ascii=False))

    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        print("Invalid JSON:", error)
        print("RAW:", repr(message.payload))


def on_disconnect(client, userdata, disconnect_flags,
                  reason_code, properties):
    print("\nMQTT disconnected:", reason_code)


client = mqtt.Client(
    callback_api_version=mqtt.CallbackAPIVersion.VERSION2,
    client_id="group09-air-quality-inspector",
)

# Enable TLS with normal certificate verification.
client.tls_set(
    cert_reqs=ssl.CERT_REQUIRED,
    tls_version=ssl.PROTOCOL_TLS_CLIENT,
)

client.on_connect = on_connect
client.on_message = on_message
client.on_disconnect = on_disconnect

try:
    print(f"Connecting to {BROKER}:{PORT} using TLS...")
    client.connect(BROKER, PORT, keepalive=60)
    client.loop_forever()

except KeyboardInterrupt:
    print("\nInspection stopped.")

except Exception as error:
    print("Connection error:", repr(error))

finally:
    client.disconnect()
