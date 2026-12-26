
from datetime import datetime, timedelta, timezone

from device_manager import DeviceManager


class FakeMQTTService:
    def __init__(self):
        self.connected = True
        self.readings = {
            "station01": {"pm25_ug_m3": 12.5},
            "station02": None,
            "station03": None,
        }
        self.receipt_times = {
            "station01": datetime.now(timezone.utc),
            "station02": None,
            "station03": None,
        }

    def get_latest_readings(self):
        return self.readings.copy()

    def get_last_received_times(self):
        return self.receipt_times.copy()

    def get_status(self):
        return {"connected": self.connected}


def test_station_with_fresh_data_is_online():
    service = FakeMQTTService()
    manager = DeviceManager(service)

    manager.update_stations()

    station = manager.get_device_status("station01")
    assert station.online is True
    assert station.stale is False
    assert station.telemetry["pm25_ug_m3"] == 12.5


def test_station_without_data_is_stale():
    service = FakeMQTTService()
    manager = DeviceManager(service)

    manager.update_stations()

    station = manager.get_device_status("station02")
    assert station.online is False
    assert station.stale is True


def test_old_data_is_stale():
    service = FakeMQTTService()
    manager = DeviceManager(service)

    service.receipt_times["station01"] = (
        datetime.now(timezone.utc) - timedelta(seconds=15)
    )

    manager.update_stations()

    station = manager.get_device_status("station01")
    assert station.online is False
    assert station.stale is True


def test_disconnected_mqtt_marks_station_offline():
    service = FakeMQTTService()
    manager = DeviceManager(service)

    service.connected = False
    manager.update_stations()

    station = manager.get_device_status("station01")
    assert station.online is False
    assert station.stale is True


def test_all_three_stations_are_registered():
    service = FakeMQTTService()
    manager = DeviceManager(service)

    stations = manager.get_all_devices_status()

    assert len(stations) == 3
    assert {station.device_id for station in stations} == {
        "station01", "station02", "station03"
    }


def test_unknown_station_returns_none():
    service = FakeMQTTService()
    manager = DeviceManager(service)

    assert manager.get_device_status("station99") is None


def test_station_snapshot_does_not_modify_internal_data():
    service = FakeMQTTService()
    manager = DeviceManager(service)
    manager.update_stations()

    snapshot = manager.get_device_status("station01")
    snapshot.telemetry["pm25_ug_m3"] = 999

    actual = manager.get_device_status("station01")
    assert actual.telemetry["pm25_ug_m3"] == 12.5
