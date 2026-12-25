import pytest
from app import mqtt
from unittest.mock import patch

@patch('app.mqtt.publish')
def test_mqtt_processing(mock_publish):
    mqtt.process_mqtt_message('station01', 'CO2', 100)
    mock_publish.assert_called_once_with('station01', '{"station": "station01", "pollutant": "CO2", "value": 100}')
