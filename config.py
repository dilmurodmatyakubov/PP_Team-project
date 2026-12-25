import os

MQTT_BROKER = 'mqtt.digi2t.uz'
MQTT_PORT = 8883
MQTT_TLS_ENABLED = True
MQTT_AUTH_ANONYMOUS = True
MQTT_TOPIC_PREFIX = 'group09/#'

DEVICE_IDS = ['station01', 'station02', 'station03']

MYSQL_HOST = os.getenv('MYSQL_HOST', 'localhost')
MYSQL_USER = os.getenv('MYSQL_USER', 'root')
MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', 'password')
MYSQL_DATABASE = os.getenv('MYSQL_DATABASE', 'urban_air_quality')

CLASSROOM_POLLUTION_THRESHOLDS = {
    'pm25': 15,
    'pm10': 50,
    'co2': 1000,
    'co': 100,
    'no2': 200,
    'o3': 200,
    'so2': 200,
    'voc': 500,
    'temperature': 30,
    'humidity': 60,
    'pressure': 1013.25,
    'wind_speed': 10
}
