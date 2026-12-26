
import pytest
from datetime import datetime, timezone

import database as database_module
from database import Database


def make_payload():
    return {
        "device_id": "station01",
        "timestamp": "2026-12-26T04:20:00+00:00",
        "run_id": "test-run-001",
        "sequence": 1,
        "synthetic": True,
        "pm25_ug_m3": 10.5,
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


class FakeCursor:
    def __init__(self, rowcount=1):
        self.rowcount = rowcount
        self.executed_query = None
        self.executed_values = None
        self.closed = False

    def execute(self, query, values=None):
        self.executed_query = query
        self.executed_values = values

    def close(self):
        self.closed = True


class FakeConnection:
    def __init__(self, rowcount=1):
        self.fake_cursor = FakeCursor(rowcount)
        self.committed = False
        self.rolled_back = False
        self.closed = False

    def cursor(self, **kwargs):
        return self.fake_cursor

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True

    def is_connected(self):
        return not self.closed

    def close(self):
        self.closed = True


def test_parse_timestamp_converts_to_utc():
    result = Database.parse_timestamp(
        "2026-12-26T09:20:00+05:00"
    )

    assert result == datetime(2026, 12, 26, 4, 20, 0)
    assert result.tzinfo is None


def test_parse_timestamp_accepts_z_suffix():
    result = Database.parse_timestamp(
        "2026-12-26T04:20:00Z"
    )

    assert result == datetime(2026, 12, 26, 4, 20, 0)


def test_database_saves_reading(monkeypatch):
    fake_connection = FakeConnection(rowcount=1)

    monkeypatch.setattr(
        database_module.mysql.connector,
        "connect",
        lambda **kwargs: fake_connection
    )

    database = Database()
    result = database.save_reading(
        "group09/airquality/station01",
        make_payload()
    )

    assert result is True
    assert fake_connection.committed is True
    assert fake_connection.fake_cursor.closed is True
    assert "INSERT IGNORE INTO air_quality_readings" in (
        fake_connection.fake_cursor.executed_query
    )


def test_database_handles_duplicate_reading(monkeypatch):
    # MySQL INSERT IGNORE returns rowcount=0 for a duplicate.
    fake_connection = FakeConnection(rowcount=0)

    monkeypatch.setattr(
        database_module.mysql.connector,
        "connect",
        lambda **kwargs: fake_connection
    )

    database = Database()
    result = database.save_reading(
        "group09/airquality/station01",
        make_payload()
    )

    assert result is False
    assert fake_connection.committed is True


def test_event_below_threshold_is_not_saved(monkeypatch):
    def unexpected_connection(**kwargs):
        pytest.fail("Database should not be contacted")

    monkeypatch.setattr(
        database_module.mysql.connector,
        "connect",
        unexpected_connection
    )

    database = Database()

    result = database.save_event(
        "group09/airquality/station01",
        make_payload(),
        "pm25_ug_m3",
        10.0
    )

    assert result is False


def test_unknown_pollutant_event_is_rejected(monkeypatch):
    def unexpected_connection(**kwargs):
        pytest.fail("Database should not be contacted")

    monkeypatch.setattr(
        database_module.mysql.connector,
        "connect",
        unexpected_connection
    )

    database = Database()

    result = database.save_event(
        "group09/airquality/station01",
        make_payload(),
        "unknown_pollutant",
        100.0
    )

    assert result is False
