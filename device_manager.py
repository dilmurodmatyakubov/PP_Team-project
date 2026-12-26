
from typing import Dict, List, Optional
from datetime import datetime, timedelta, timezone
from dataclasses import dataclass, field
from copy import deepcopy
import threading
import time

from mqtt_service import MQTTService


@dataclass
class StationStatus:
    """Current status and latest known telemetry of an air-quality station."""
    device_id: str
    online: bool = False
    stale: bool = True
    last_update_time: Optional[datetime] = None
    telemetry: Dict[str, float] = field(default_factory=dict)


class DeviceManager:
    """Track the status of the three Group 09 air-quality stations."""

    def __init__(self, mqtt_service: MQTTService):
        self.mqtt_service = mqtt_service
        self.lock = threading.RLock()
        self.stop_event = threading.Event()

        self.stations = {
            device_id: StationStatus(device_id=device_id)
            for device_id in ("station01", "station02", "station03")
        }

    def get_all_devices_status(self) -> List[StationStatus]:
        """Return independent copies of all station statuses."""
        with self.lock:
            return deepcopy(list(self.stations.values()))

    def get_device_status(self, device_id: str) -> Optional[StationStatus]:
        """Return an independent copy of one station status."""
        with self.lock:
            return deepcopy(self.stations.get(device_id))

    def update_stations(self) -> None:
        """Refresh station states using MQTT readings and receipt times."""
        readings = self.mqtt_service.get_latest_readings()
        receipt_times = self.mqtt_service.get_last_received_times()
        connected = self.mqtt_service.get_status()["connected"]
        now = datetime.now(timezone.utc)

        with self.lock:
            for device_id, station in self.stations.items():
                reading = readings.get(device_id)
                receipt_time = receipt_times.get(device_id)

                if reading is not None:
                    station.telemetry = reading.copy()

                if receipt_time is not None:
                    station.last_update_time = receipt_time

                if not connected:
                    station.online = False
                    station.stale = True
                elif reading is None or receipt_time is None:
                    station.online = False
                    station.stale = True
                elif now - receipt_time > timedelta(seconds=10):
                    station.online = False
                    station.stale = True
                else:
                    station.online = True
                    station.stale = False

    def run(self) -> None:
        """Refresh station statuses until stop() is called."""
        while not self.stop_event.is_set():
            self.update_stations()
            self.stop_event.wait(1)

    def stop(self) -> None:
        """Request the update loop to stop."""
        self.stop_event.set()


if __name__ == "__main__":
    service = MQTTService()
    service.start()
    manager = DeviceManager(service)
    try:
        manager.run()
    except KeyboardInterrupt:
        pass
    finally:
        manager.stop()
        service.stop()
