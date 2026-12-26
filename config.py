import os

# MQTT configuration
MQTT_BROKER = "mqtt.digi2t.uz"
MQTT_PORT = 8883
MQTT_TLS_ENABLED = True
MQTT_AUTH_ANONYMOUS = True
MQTT_TOPIC_PREFIX = "group09/#"

DEVICE_IDS = ["station01", "station02", "station03"]

# MySQL configuration
MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "urban_air_quality")

# Classroom demonstration thresholds.
# These are configurable project values, NOT official health standards.
CLASSROOM_POLLUTION_THRESHOLDS = {
    "pm25_ug_m3": 15,
    "pm10_ug_m3": 50,
    "co2_ppm": 1000,
    "co_ppm": 100,
    "no2_ppb": 200,
    "o3_ppb": 200,
    "so2_ppb": 200,
    "voc_ppb": 500,
}

# Display names and units for pollution events.
POLLUTANT_INFO = {
    "pm25_ug_m3": {"name": "PM2.5", "unit": "µg/m³"},
    "pm10_ug_m3": {"name": "PM10", "unit": "µg/m³"},
    "co2_ppm": {"name": "CO2", "unit": "ppm"},
    "co_ppm": {"name": "CO", "unit": "ppm"},
    "no2_ppb": {"name": "NO2", "unit": "ppb"},
    "o3_ppb": {"name": "O3", "unit": "ppb"},
    "so2_ppb": {"name": "SO2", "unit": "ppb"},
    "voc_ppb": {"name": "VOC", "unit": "ppb"},
}