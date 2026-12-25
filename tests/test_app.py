import pytest
from app import app

def test_app_dashboard():
    with app.test_client() as client:
        response = client.get('/')
        assert response.status_code == 200
        assert b'Flask Dashboard' in response.data

def test_app_json_payload():
    with app.test_client() as client:
        response = client.post('/data', json={'station': 'station01', 'pollutant': 'CO2', 'value': 100})
        assert response.status_code == 200
        assert b'JSON payload is valid' in response.data

def test_app_station_identification():
    with app.test_client() as client:
        response = client.get('/station01')
        assert response.status_code == 200
        assert b'station01' in response.data

def test_app_unsupported_mqtt_topic():
    with app.test_client() as client:
        response = client.post('/mqtt', json={'topic': 'unsupported/topic'})
        assert response.status_code == 404
        assert b'Unsupported MQTT topic' in response.data
