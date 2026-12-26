# Group 09 - Urban Air Quality Monitoring
# MQTT Data Dictionary (observed schema)

## MQTT Connection

Broker: mqtt.digi2t.uz
Port: 8883
Transport: MQTT over TLS
Authentication: Anonymous
Topic prefix: group09/#
Format: JSON
Publishing interval: approximately 1 second

## Devices

- group09/airquality/station01
- group09/airquality/station02
- group09/airquality/station03

## Common Metadata

| Field | Type | Description |
|---|---|---|
| device_id | string | Device identifier |
| timestamp | string | ISO-8601 timestamp |
| run_id | string | Generator run identifier |
| sequence | integer | Message sequence number |
| synthetic | boolean | Synthetic-data indicator |

## Telemetry Fields

| Field | JSON type | Unit |
|---|---|---|
| pm25_ug_m3 | number | ug/m3 |
| pm10_ug_m3 | number | ug/m3 |
| co2_ppm | number | ppm |
| co_ppm | number | ppm |
| no2_ppb | number | ppb |
| o3_ppb | number | ppb |
| so2_ppb | number | ppb |
| voc_ppb | number | ppb |
| temperature_c | number | Celsius |
| humidity_percent | number | percent |
| pressure_hpa | number | hPa |
| wind_speed_m_s | number | m/s |

Observed numeric values are represented as floating-point
numbers in the received JSON messages.

## Initial Validation Requirements

- Payload must be valid JSON.
- Payload must be a JSON object.
- All 17 required fields must be present.
- device_id must match the station in the MQTT topic.
- timestamp must be a valid ISO-8601 timestamp.
- run_id must be a non-empty string.
- sequence must be an integer.
- synthetic must be a boolean.
- Telemetry values must be numeric and finite.
- Unsupported topics must be rejected safely.

Pollutant alert thresholds remain configurable and must be
documented separately. Do not infer regulatory thresholds
from the observed messages.

Note: This is an observed schema from live MQTT messages.
Reconcile it with the official teacher data dictionary
if that document becomes available.
