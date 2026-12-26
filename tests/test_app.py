
import pytest
from datetime import datetime
from unittest.mock import patch

from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True

    with app.test_client() as test_client:
        yield test_client


def test_app_dashboard(client):
    response = client.get("/")

    assert response.status_code == 200
    assert b"Urban Air Quality Monitoring" in response.data


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200

    data = response.get_json()

    assert data["status"] == "ok"
    assert data["devices"] == [
        "station01",
        "station02",
        "station03"
    ]


def test_devices_endpoint(client):
    response = client.get("/api/devices")

    assert response.status_code == 200

    data = response.get_json()

    assert isinstance(data, list)
    assert len(data) == 3

    device_ids = [item["device_id"] for item in data]

    assert device_ids == [
        "station01",
        "station02",
        "station03"
    ]


def test_status_endpoint(client):
    with patch("app.mqtt_service.get_status") as mock_status:
        mock_status.return_value = {
            "connected": True,
            "status": "connected"
        }

        response = client.get("/api/status")

    assert response.status_code == 200
    assert response.get_json()["connected"] is True


def test_events_endpoint(client):
    with patch("app.database.get_events") as mock_events:
        mock_events.return_value = []

        response = client.get("/api/events")

    assert response.status_code == 200

    data = response.get_json()

    assert data["count"] == 0
    assert data["events"] == []


def test_events_invalid_limit(client):
    response = client.get("/api/events?limit=abc")

    assert response.status_code == 400
    assert "error" in response.get_json()


def test_events_limit_out_of_range(client):
    response = client.get("/api/events?limit=501")

    assert response.status_code == 400


def test_history_endpoint(client):
    with patch("app.analytics.get_history", return_value=[]), \
         patch("app.analytics.calculate_statistics", return_value={}):

        response = client.get(
            "/api/history?device_id=station01&hours=24"
        )

    assert response.status_code == 200

    data = response.get_json()

    assert data["device_id"] == "station01"
    assert data["hours"] == 24
    assert data["count"] == 0


def test_history_unknown_device(client):
    response = client.get(
        "/api/history?device_id=station99&hours=24"
    )

    assert response.status_code == 400


def test_history_invalid_hours(client):
    response = client.get(
        "/api/history?device_id=station01&hours=abc"
    )

    assert response.status_code == 400


def test_history_hours_out_of_range(client):
    response = client.get(
        "/api/history?device_id=station01&hours=721"
    )

    assert response.status_code == 400


def test_analytics_endpoint(client):
    with patch("app.analytics.get_history", return_value=[]), \
         patch("app.analytics.calculate_statistics", return_value={}):

        response = client.get(
            "/api/analytics?device_id=station01&hours=24"
        )

    assert response.status_code == 200

    data = response.get_json()

    assert data["device_id"] == "station01"
    assert data["hours"] == 24
    assert data["statistics"] == {}


def test_unsupported_chart_field(client):
    response = client.get(
        "/api/chart/unsupported_field?device_id=station01&hours=24"
    )

    assert response.status_code == 400
