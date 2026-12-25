from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta, timezone
from dataclasses import dataclass, asdict, field
from copy import deepcopy

from mqtt_service import MQTTService
import threading

@dataclass
class StationStatus:
    device_id: str
    online: bool
    stale: bool
    last_update_time: Optional[datetime] = None
    telemetry: Dict[str, float] = field(default_factory=dict)

class DeviceManager:
    def __init__(self, mqtt_service: MQTTService):
        self.mqtt_service = mqtt_service
        self.lock = threading.RLock()
        self.stations: Dict[str, StationStatus] = {
            "station01": StationStatus(device_id="station01", online=False, stale=True),
            "station02": StationStatus(device_id="station02", online=False, stale=True),
            "station03": StationStatus(device_id="station03", online=False, stale=True),
        }
        self.stop_event = threading.Event()

    def get_all_devices_status(self) -> List[StationStatus]:
        with self.lock:
            return deepcopy(list(self.stations.values()))

    def get_device_status(self, device_id: str) -> Optional[StationStatus]:
        with self.lock:
            return deepcopy(self.stations.get(device_id))

    def update_stations(self):
        with self.lock:
            latest_readings = self.mqtt_service.get_latest_readings()
            last_received_times = self.mqtt_service.get_last_received_times()
            status = self.mqtt_service.get_status()

        for device_id, reading in latest_readings.items():
            if device_id in self.stations:
                if reading:
                    self.stations[device_id].online = True
                    self.stations[device_id].stale = False
                    self.stations[device_id].last_update_time = last_received_times.get(device_id, datetime.now(timezone.utc))
                    self.stations[device_id].telemetry = reading
                else:
                    self.stations[device_id].online = False
                    self.stations[device_id].stale = True
                    self.stations[device_id].last_update_time = None
                    self.stations[device_id].telemetry = {}

        # Mark stale stations
        for station in self.stations.values():
            if station.online and station.last_update_time:
                if datetime.now(timezone.utc) - station.last_update_time > timedelta(seconds=10):
                    station.stale = True

    def run(self):
        while not self.stop_event.is_set():
            self.update_stations()
            # Sleep for a short period to avoid high CPU usage
            import time
            time.sleep(1)

    def stop(self):
        self.stop_event.set()

if __name__ == "__main__":
    mqtt_service = MQTTService()
    device_manager = DeviceManager(mqtt_service)
    device_manager.run()
