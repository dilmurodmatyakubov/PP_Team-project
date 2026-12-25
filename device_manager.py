from typing import Dict, List, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict

from mqtt_service import MQTTService

@dataclass
class StationStatus:
    device_id: str
    online: bool
    stale: bool
    last_update_time: Optional[datetime] = None
    telemetry: Dict[str, float] = None

class DeviceManager:
    def __init__(self, mqtt_service: MQTTService):
        self.mqtt_service = mqtt_service
        self.stations: Dict[str, StationStatus] = {
            "station01": StationStatus(device_id="station01", online=False, stale=False),
            "station02": StationStatus(device_id="station02", online=False, stale=False),
            "station03": StationStatus(device_id="station03", online=False, stale=False),
        }

    def get_all_devices_status(self) -> List[StationStatus]:
        return list(self.stations.values())

    def get_device_status(self, device_id: str) -> Optional[StationStatus]:
        return self.stations.get(device_id)

    def update_stations(self):
        latest_readings = self.mqtt_service.get_latest_readings()
        last_received_times = self.mqtt_service.get_last_received_times()

        for device_id, reading in latest_readings.items():
            if reading:
                self.stations[device_id].online = True
                self.stations[device_id].stale = False
                self.stations[device_id].last_update_time = last_received_times.get(device_id, datetime.now())
                self.stations[device_id].telemetry = reading
            else:
                self.stations[device_id].online = False
                self.stations[device_id].stale = True
                self.stations[device_id].last_update_time = None
                self.stations[device_id].telemetry = None

        # Mark stale stations
        for station in self.stations.values():
            if station.online and station.last_update_time:
                if datetime.now() - station.last_update_time > timedelta(seconds=10):
                    station.stale = True

    def run(self):
        while True:
            self.update_stations()
            # Sleep for a short period to avoid high CPU usage
            import time
            time.sleep(1)

if __name__ == "__main__":
    mqtt_service = MQTTService()
    device_manager = DeviceManager(mqtt_service)
    device_manager.run()
