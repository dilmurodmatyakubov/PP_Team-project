from dataclasses import dataclass
from typing import Optional, Union
import re
from datetime import datetime
from math import isfinite

class ValidationError(Exception):
    pass

@dataclass
class Payload:
    device_id: str
    timestamp: str
    run_id: str
    sequence: int
    synthetic: bool
    pm25_ug_m3: float
    pm10_ug_m3: float
    co2_ppm: float
    co_ppm: float
    no2_ppb: float
    o3_ppb: float
    so2_ppb: float
    voc_ppb: float
    temperature_c: float
    humidity_percent: float
    pressure_hpa: float
    wind_speed_m_s: float

    @classmethod
    def from_dict(cls, data: dict):
        errors = []

        for field in ['device_id', 'timestamp', 'run_id', 'sequence', 'synthetic']:
            if field not in data:
                errors.append(f"{field} is required")
            elif not isinstance(data[field], str) or not data[field]:
                errors.append(f"{field} must be a non-empty string")

        for field in ['pm25_ug_m3', 'pm10_ug_m3', 'co2_ppm', 'co_ppm', 'no2_ppb', 'o3_ppb', 'so2_ppb', 'voc_ppb', 'temperature_c', 'humidity_percent', 'pressure_hpa', 'wind_speed_m_s']:
            if field not in data:
                errors.append(f"{field} is required")
            elif not isinstance(data[field], (int, float)):
                errors.append(f"{field} must be a numeric value")
            elif not isfinite(data[field]):
                errors.append(f"{field} must be a finite numeric value")
            elif isinstance(data[field], bool):
                errors.append(f"{field} must not be a boolean value")

        if 'sequence' in data and not isinstance(data['sequence'], int) or data['sequence'] < 0:
            errors.append("sequence must be a non-negative integer")

        if 'run_id' not in data or not isinstance(data['run_id'], str) or not data['run_id']:
            errors.append("run_id must be a non-empty string")

        if 'device_id' not in data or data['device_id'] not in ['station01', 'station02', 'station03']:
            errors.append("device_id must be station01, station02, or station03")

        if 'timestamp' not in data or not isinstance(data['timestamp'], str) or not datetime.fromisoformat(data['timestamp']).tzinfo.utcoffset(None) == datetime.utcfromtimestamp(0).utcoffset(None):
            errors.append("timestamp must be a valid UTC Z timestamp")

        if errors:
            raise ValidationError(", ".join(errors))
        return cls(
            device_id=data['device_id'],
            timestamp=data['timestamp'],
            run_id=data['run_id'],
            sequence=data['sequence'],
            synthetic=data['synthetic'],
            pm25_ug_m3=data['pm25_ug_m3'],
            pm10_ug_m3=data['pm10_ug_m3'],
            co2_ppm=data['co2_ppm'],
            co_ppm=data['co_ppm'],
            no2_ppb=data['no2_ppb'],
            o3_ppb=data['o3_ppb'],
            so2_ppb=data['so2_ppb'],
            voc_ppb=data['voc_ppb'],
            temperature_c=data['temperature_c'],
            humidity_percent=data['humidity_percent'],
            pressure_hpa=data['pressure_hpa'],
            wind_speed_m_s=data['wind_speed_m_s']
        )

    def to_dict(self) -> dict:
        return {
            'device_id': self.device_id,
            'timestamp': self.timestamp,
            'run_id': self.run_id,
            'sequence': self.sequence,
            'synthetic': self.synthetic,
            'pm25_ug_m3': self.pm25_ug_m3,
            'pm10_ug_m3': self.pm10_ug_m3,
            'co2_ppm': self.co2_ppm,
            'co_ppm': self.co_ppm,
            'no2_ppb': self.no2_ppb,
            'o3_ppb': self.o3_ppb,
            'so2_ppb': self.so2_ppb,
            'voc_ppb': self.voc_ppb,
            'temperature_c': self.temperature_c,
            'humidity_percent': self.humidity_percent,
            'pressure_hpa': self.pressure_hpa,
            'wind_speed_m_s': self.wind_speed_m_s
        }
