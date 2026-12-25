from dataclasses import dataclass
from typing import Optional, Union
import re
from datetime import datetime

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

        if 'device_id' not in data:
            errors.append('device_id is required')
        elif data['device_id'] not in ['station01', 'station02', 'station03']:
            errors.append('device_id must be station01, station02, or station03')

        if 'timestamp' not in data:
            errors.append('timestamp is required')
        elif not isinstance(data['timestamp'], str) or not datetime.fromisoformat(data['timestamp']).tzinfo.utcoffset(None) == datetime.utcfromtimestamp(0).utcoffset(None):
            errors.append('timestamp must be a UTC Z timestamp')

        if 'run_id' not in data:
            errors.append('run_id is required')
        elif not isinstance(data['run_id'], str):
            errors.append('run_id must be a string')

        if 'sequence' not in data:
            errors.append('sequence is required')
        elif not isinstance(data['sequence'], int) or data['sequence'] < 0:
            errors.append('sequence must be a non-negative integer')

        if 'synthetic' not in data:
            errors.append('synthetic is required')
        elif not isinstance(data['synthetic'], bool):
            errors.append('synthetic must be a boolean')

        if 'pm25_ug_m3' not in data:
            errors.append('pm25_ug_m3 is required')
        elif not isinstance(data['pm25_ug_m3'], (int, float)) or not float(data['pm25_ug_m3']).isfinite():
            errors.append('pm25_ug_m3 must be a numeric, finite value')

        if 'pm10_ug_m3' not in data:
            errors.append('pm10_ug_m3 is required')
        elif not isinstance(data['pm10_ug_m3'], (int, float)) or not float(data['pm10_ug_m3']).isfinite():
            errors.append('pm10_ug_m3 must be a numeric, finite value')

        if 'co2_ppm' not in data:
            errors.append('co2_ppm is required')
        elif not isinstance(data['co2_ppm'], (int, float)) or not float(data['co2_ppm']).isfinite():
            errors.append('co2_ppm must be a numeric, finite value')

        if 'co_ppm' not in data:
            errors.append('co_ppm is required')
        elif not isinstance(data['co_ppm'], (int, float)) or not float(data['co_ppm']).isfinite():
            errors.append('co_ppm must be a numeric, finite value')

        if 'no2_ppb' not in data:
            errors.append('no2_ppb is required')
        elif not isinstance(data['no2_ppb'], (int, float)) or not float(data['no2_ppb']).isfinite():
            errors.append('no2_ppb must be a numeric, finite value')

        if 'o3_ppb' not in data:
            errors.append('o3_ppb is required')
        elif not isinstance(data['o3_ppb'], (int, float)) or not float(data['o3_ppb']).isfinite():
            errors.append('o3_ppb must be a numeric, finite value')

        if 'so2_ppb' not in data:
            errors.append('so2_ppb is required')
        elif not isinstance(data['so2_ppb'], (int, float)) or not float(data['so2_ppb']).isfinite():
            errors.append('so2_ppb must be a numeric, finite value')

        if 'voc_ppb' not in data:
            errors.append('voc_ppb is required')
        elif not isinstance(data['voc_ppb'], (int, float)) or not float(data['voc_ppb']).isfinite():
            errors.append('voc_ppb must be a numeric, finite value')

        if 'temperature_c' not in data:
            errors.append('temperature_c is required')
        elif not isinstance(data['temperature_c'], (int, float)) or not float(data['temperature_c']).isfinite():
            errors.append('temperature_c must be a numeric, finite value')

        if 'humidity_percent' not in data:
            errors.append('humidity_percent is required')
        elif not isinstance(data['humidity_percent'], (int, float)) or not float(data['humidity_percent']).isfinite():
            errors.append('humidity_percent must be a numeric, finite value')

        if 'pressure_hpa' not in data:
            errors.append('pressure_hpa is required')
        elif not isinstance(data['pressure_hpa'], (int, float)) or not float(data['pressure_hpa']).isfinite():
            errors.append('pressure_hpa must be a numeric, finite value')

        if 'wind_speed_m_s' not in data:
            errors.append('wind_speed_m_s is required')
        elif not isinstance(data['wind_speed_m_s'], (int, float)) or not float(data['wind_speed_m_s']).isfinite():
            errors.append('wind_speed_m_s must be a numeric, finite value')

        if errors:
            return ', '.join(errors)
        return None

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
