# Testing Guide

The project uses Pytest for automated offline testing.

The tests cover:

- MQTT message validation
- Device identification
- Invalid JSON handling
- Database reading storage
- Duplicate message handling
- Flask API endpoints
- Pollution alert logic

To run the tests:

python -m pytest -q

The tests do not require a live MQTT broker or physical hardware.
