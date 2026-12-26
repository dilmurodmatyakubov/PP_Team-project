
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from math import isfinite


class ValidationError(ValueError):
    pass


TELEMETRY_FIELDS = (
    "pm25_ug_m3", "pm10_ug_m3", "co2_ppm", "co_ppm",
    "no2_ppb", "o3_ppb", "so2_ppb", "voc_ppb",
    "temperature_c", "humidity_percent", "pressure_hpa",
    "wind_speed_m_s",
)

DEVICES = {"station01", "station02", "station03"}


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
        if not isinstance(data, dict):
            raise ValidationError("Payload must be a JSON object")

        errors = []
        required = (
            "device_id", "timestamp", "run_id",
            "sequence", "synthetic", *TELEMETRY_FIELDS
        )

        for field in required:
            if field not in data:
                errors.append(f"{field} is required")

        if errors:
            raise ValidationError(", ".join(errors))

        if not isinstance(data["device_id"], str) or data["device_id"] not in DEVICES:
            errors.append("Invalid device_id")

        if not isinstance(data["run_id"], str) or not data["run_id"].strip():
            errors.append("run_id must be a non-empty string")

        if isinstance(data["sequence"], bool) or not isinstance(data["sequence"], int) or data["sequence"] < 0:
            errors.append("sequence must be a non-negative integer")

        if not isinstance(data["synthetic"], bool):
            errors.append("synthetic must be a boolean")

        timestamp = data["timestamp"]
        if not isinstance(timestamp, str):
            errors.append("timestamp must be a string")
        else:
            try:
                parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
                if parsed.tzinfo is None or parsed.utcoffset() != timezone.utc.utcoffset(parsed):
                    errors.append("timestamp must include UTC timezone")
            except ValueError:
                errors.append("timestamp must be valid ISO-8601")

        for field in TELEMETRY_FIELDS:
            value = data[field]
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                errors.append(f"{field} must be numeric")
            elif not isfinite(value):
                errors.append(f"{field} must be finite")

        if errors:
            raise ValidationError("; ".join(errors))

        return cls(**{field: data[field] for field in required})

    def to_dict(self) -> dict:
        return asdict(self)
