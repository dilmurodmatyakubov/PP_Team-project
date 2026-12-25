from dataclasses import dataclass
from typing import Optional, Union
import re

@dataclass
class Payload:
    device_id: str
    timestamp: str
    run_id: str
    sequence: int
    synthetic: bool

    @classmethod
    def from_dict(cls, data: dict):
        return cls(
            device_id=data.get('device_id', ''),
            timestamp=data.get('timestamp', ''),
            run_id=data.get('run_id', ''),
            sequence=data.get('sequence', 0),
            synthetic=data.get('synthetic', False)
        )

    def to_dict(self) -> dict:
        return {
            'device_id': self.device_id,
            'timestamp': self.timestamp,
            'run_id': self.run_id,
            'sequence': self.sequence,
            'synthetic': self.synthetic
        }

    def validate(self) -> Optional[str]:
        errors = []

        if not self.device_id:
            errors.append('device_id is required')
        elif not re.match(r'^[a-zA-Z0-9_]+$', self.device_id):
            errors.append('device_id must be alphanumeric or underscore')

        if not self.timestamp:
            errors.append('timestamp is required')
        elif not re.match(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$', self.timestamp):
            errors.append('timestamp must be in ISO 8601 format')

        if not self.run_id:
            errors.append('run_id is required')
        elif not re.match(r'^[a-zA-Z0-9_]+$', self.run_id):
            errors.append('run_id must be alphanumeric or underscore')

        if not isinstance(self.sequence, int) or self.sequence < 0:
            errors.append('sequence must be a non-negative integer')

        if not isinstance(self.synthetic, bool):
            errors.append('synthetic must be a boolean')

        if errors:
            return ', '.join(errors)
        return None
