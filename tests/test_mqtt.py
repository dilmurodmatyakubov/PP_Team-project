
import json
from types import SimpleNamespace

from mqtt_service import MQTTService, VALID_TOPICS


def make_payload(
    device_id="station01",
    pm25=10.0,
    sequence=1
):
    return {
        "device_id": device_id,
        "timestamp": "2026-12-26T04:20:00+00:00",
        "run_id": "mqtt-test-run",
        "sequence": sequence,
        "synthetic": True,
        "pm25_ug_m3": pm25,
        "pm10_ug_m3": 25.0,
        "co2_ppm": 450.0,
        "co_ppm": 0.5,
        "no2_ppb": 20.0,
        "o3_ppb": 30.0,
        "so2_ppb": 8.0,
        "voc_ppb": 100.0,
        "temperature_c": 23.0,
        "humidity_percent": 45.0,
        "pressure_hpa": 1012.0,
        "wind_speed_m_s": 2.5,
    }


def make_message(topic, payload):
    if isinstance(payload, dict):
        payload = json.dumps(payload).encode("utf-8")

    return SimpleNamespace(
        topic=topic,
        payload=payload
    )


def test_valid_mqtt_message_is_processed():
    service = MQTTService()

    try:
        message = make_message(
            "group09/airquality/station01",
            make_payload()
        )

        service.on_message(None, None, message)

        readings = service.get_latest_readings()

        assert readings["station01"] is not None
        assert readings["station01"]["pm25_ug_m3"] == 10.0

        queued_item = service.db_queue.get_nowait()
        assert queued_item[0] == "reading"
        assert queued_item[1] == "group09/airquality/station01"

    finally:
        service.client.disconnect()


def test_unsupported_topic_is_rejected():
    service = MQTTService()

    try:
        message = make_message(
            "group09/unknown/station01",
            make_payload()
        )

        service.on_message(None, None, message)

        assert service.get_latest_readings()["station01"] is None
        assert len(service.get_status()["validation_errors"]) == 1

    finally:
        service.client.disconnect()


def test_invalid_json_is_rejected():
    service = MQTTService()

    try:
        message = make_message(
            "group09/airquality/station01",
            b"this is not valid json"
        )

        service.on_message(None, None, message)

        assert service.get_latest_readings()["station01"] is None
        assert len(service.get_status()["validation_errors"]) == 1

    finally:
        service.client.disconnect()


def test_topic_and_payload_device_must_match():
    service = MQTTService()

    try:
        message = make_message(
            "group09/airquality/station01",
            make_payload(device_id="station02")
        )

        service.on_message(None, None, message)

        assert service.get_latest_readings()["station01"] is None
        assert service.get_latest_readings()["station02"] is None
        assert len(service.get_status()["validation_errors"]) == 1

    finally:
        service.client.disconnect()


def test_valid_topics_include_three_stations():
    assert VALID_TOPICS == {
        "group09/airquality/station01": "station01",
        "group09/airquality/station02": "station02",
        "group09/airquality/station03": "station03",
    }


def test_alert_is_triggered_only_once_until_reset():
    service = MQTTService()

    try:
        topic = "group09/airquality/station01"

        # First threshold crossing creates an event.
        service._check_thresholds(
            topic,
            make_payload(pm25=16.0)
        )

        first_event = service.db_queue.get_nowait()
        assert first_event[0] == "event"
        assert first_event[3] == "pm25_ug_m3"

        # Another high reading must not create another event.
        service._check_thresholds(
            topic,
            make_payload(pm25=17.0, sequence=2)
        )

        assert service.db_queue.empty()

        # PM2.5 must fall to 90% of threshold or lower.
        service._check_thresholds(
            topic,
            make_payload(pm25=13.5, sequence=3)
        )

        # A new crossing can now create another event.
        service._check_thresholds(
            topic,
            make_payload(pm25=16.0, sequence=4)
        )

        second_event = service.db_queue.get_nowait()
        assert second_event[0] == "event"
        assert second_event[3] == "pm25_ug_m3"
        assert service.db_queue.empty()

    finally:
        service.client.disconnect()
