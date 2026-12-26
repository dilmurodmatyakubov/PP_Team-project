
import atexit
import io
import threading
from datetime import timezone

from flask import Flask, jsonify, render_template, request, send_file

from config import DEVICE_IDS
from mqtt_service import MQTTService
from device_manager import DeviceManager
from analytics import AirQualityAnalytics
from database import Database


app = Flask(__name__)

mqtt_service = MQTTService()
device_manager = DeviceManager(mqtt_service)
analytics = AirQualityAnalytics()
database = Database()

manager_thread = None
_started = False
_start_lock = threading.Lock()


def start_services():
    global manager_thread, _started

    with _start_lock:
        if _started:
            return

        mqtt_service.start()

        manager_thread = threading.Thread(
            target=device_manager.run,
            daemon=True,
            name="device-manager"
        )
        manager_thread.start()

        _started = True


def stop_services():
    device_manager.stop()
    mqtt_service.stop()

    if manager_thread and manager_thread.is_alive():
        manager_thread.join(timeout=3)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/health")
def health():
    return jsonify({
        "status": "ok",
        "devices": DEVICE_IDS
    })


@app.route("/api/devices")
def api_devices():
    device_manager.update_stations()
    stations = device_manager.get_all_devices_status()

    result = []

    for station in stations:
        result.append({
            "device_id": station.device_id,
            "online": station.online,
            "stale": station.stale,
            "last_update_time": (
                station.last_update_time.isoformat()
                if station.last_update_time else None
            ),
            "telemetry": station.telemetry
        })

    return jsonify(result)


@app.route("/api/status")
def api_status():
    return jsonify(mqtt_service.get_status())


@app.route("/api/events")
def api_events():
    try:
        limit = int(request.args.get("limit", 100))
    except ValueError:
        return jsonify({
            "error": "limit must be an integer"
        }), 400

    if not 1 <= limit <= 500:
        return jsonify({
            "error": "limit must be between 1 and 500"
        }), 400

    try:
        events = database.get_events(limit=limit)

        result = []

        for event in events:
            item = dict(event)

            # Event timestamps originate from MQTT payloads.
            # They are stored as UTC-naive MySQL datetimes.
            # Attach UTC so browsers convert them correctly
            # to the viewer's local timezone.
            event_timestamp = item.get("event_timestamp")

            if event_timestamp:
                item["event_timestamp"] = (
                    event_timestamp
                    .replace(tzinfo=timezone.utc)
                    .isoformat()
                )

            # Do not assume the MySQL server timezone for created_at.
            created_at = item.get("created_at")

            if created_at:
                item["created_at"] = created_at.isoformat()

            result.append(item)

        return jsonify({
            "count": len(result),
            "events": result
        })

    except Exception:
        app.logger.exception("Could not retrieve air quality events")

        return jsonify({
            "error": "Could not retrieve events"
        }), 500


def get_history_parameters():
    device_id = request.args.get("device_id", "station01")

    try:
        hours = int(request.args.get("hours", 24))
    except ValueError:
        return None, None, "hours must be an integer"

    if device_id not in DEVICE_IDS:
        return None, None, "Unknown device_id"

    if not 1 <= hours <= 720:
        return None, None, "hours must be between 1 and 720"

    return device_id, hours, None


@app.route("/api/history")
def api_history():
    device_id, hours, error = get_history_parameters()

    if error:
        return jsonify({"error": error}), 400

    readings = analytics.get_history(device_id, hours)
    statistics = analytics.calculate_statistics(readings)

    result = []

    for row in readings:
        item = dict(row)

        if item.get("timestamp"):
            item["timestamp"] = item["timestamp"].isoformat()

        if item.get("received_at"):
            item["received_at"] = item["received_at"].isoformat()

        result.append(item)

    return jsonify({
        "device_id": device_id,
        "hours": hours,
        "count": len(result),
        "statistics": statistics,
        "readings": result
    })


@app.route("/api/chart/<field>")
def api_chart(field):
    device_id, hours, error = get_history_parameters()

    if error:
        return jsonify({"error": error}), 400

    chart_options = {
        "pm25_ug_m3": {
            "title": "PM2.5 Concentration History",
            "ylabel": "PM2.5 (µg/m³)"
        },
        "pm10_ug_m3": {
            "title": "PM10 Concentration History",
            "ylabel": "PM10 (µg/m³)"
        }
    }

    if field not in chart_options:
        return jsonify({
            "error": "Unsupported chart field"
        }), 400

    readings = analytics.get_history(device_id, hours)

    if not readings:
        return jsonify({
            "error": "No historical data available"
        }), 404

    options = chart_options[field]

    chart_image = analytics.create_chart(
        readings,
        field,
        options["title"],
        options["ylabel"]
    )

    if chart_image is None:
        return jsonify({
            "error": "Could not create chart"
        }), 500

    return send_file(
        io.BytesIO(chart_image),
        mimetype="image/png",
        download_name=f"{device_id}_{field}.png"
    )


@app.route("/api/analytics")
def api_analytics():
    device_id, hours, error = get_history_parameters()

    if error:
        return jsonify({"error": error}), 400

    readings = analytics.get_history(device_id, hours)

    return jsonify({
        "device_id": device_id,
        "hours": hours,
        "statistics": analytics.calculate_statistics(readings)
    })


atexit.register(stop_services)


if __name__ == "__main__":
    start_services()

    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False
    )
