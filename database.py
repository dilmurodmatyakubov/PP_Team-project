
import mysql.connector
from datetime import datetime, timezone
from mysql.connector import Error

from config import (
    MYSQL_HOST,
    MYSQL_USER,
    MYSQL_PASSWORD,
    MYSQL_DATABASE,
    CLASSROOM_POLLUTION_THRESHOLDS,
    POLLUTANT_INFO,
)


class Database:
    """
    Each operation gets its own MySQL connection.
    This prevents Flask requests and the MQTT worker from sharing
    one connection across multiple threads.
    """

    def connect(self):
        try:
            return mysql.connector.connect(
                host=MYSQL_HOST,
                user=MYSQL_USER,
                password=MYSQL_PASSWORD,
                database=MYSQL_DATABASE,
                autocommit=False,
            )
        except Error as exc:
            print(f"MySQL connection error: {exc}")
            return None

    @staticmethod
    def close(connection, cursor=None):
        """Close this operation's cursor and connection safely."""
        if cursor is not None:
            try:
                cursor.close()
            except Error as exc:
                print(f"MySQL cursor close error: {exc}")

        if connection is not None:
            try:
                connection.close()
            except Error as exc:
                print(f"MySQL connection close error: {exc}")

    @staticmethod
    def parse_timestamp(value):
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)

        return parsed.astimezone(timezone.utc).replace(tzinfo=None)

    def initialize(self):
        connection = self.connect()

        if connection is None:
            return False

        cursor = None

        try:
            cursor = connection.cursor()

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS air_quality_readings (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY,
                    topic VARCHAR(255) NOT NULL,
                    device_id VARCHAR(50) NOT NULL,
                    timestamp DATETIME(6) NOT NULL,
                    run_id VARCHAR(64) NOT NULL,
                    sequence_number BIGINT NOT NULL,
                    synthetic BOOLEAN NOT NULL,

                    pm25_ug_m3 DOUBLE NOT NULL,
                    pm10_ug_m3 DOUBLE NOT NULL,
                    co2_ppm DOUBLE NOT NULL,
                    co_ppm DOUBLE NOT NULL,
                    no2_ppb DOUBLE NOT NULL,
                    o3_ppb DOUBLE NOT NULL,
                    so2_ppb DOUBLE NOT NULL,
                    voc_ppb DOUBLE NOT NULL,
                    temperature_c DOUBLE NOT NULL,
                    humidity_percent DOUBLE NOT NULL,
                    pressure_hpa DOUBLE NOT NULL,
                    wind_speed_m_s DOUBLE NOT NULL,

                    received_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    UNIQUE KEY unique_reading (
                        topic, run_id, sequence_number
                    ),

                    INDEX idx_device_timestamp (
                        device_id, timestamp
                    )
                )
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS air_quality_events (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY,
                    topic VARCHAR(255) NOT NULL,
                    device_id VARCHAR(50) NOT NULL,
                    run_id VARCHAR(64) NOT NULL,
                    sequence_number BIGINT NOT NULL,
                    pollutant VARCHAR(50) NOT NULL,
                    pollutant_name VARCHAR(50) NOT NULL,
                    measured_value DOUBLE NOT NULL,
                    threshold_value DOUBLE NOT NULL,
                    unit VARCHAR(20) NOT NULL,
                    severity VARCHAR(20) NOT NULL,
                    event_timestamp DATETIME(6) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

                    UNIQUE KEY unique_event_sample (
                        topic, run_id, sequence_number, pollutant
                    ),

                    INDEX idx_event_device_time (
                        device_id, event_timestamp
                    )
                )
            """)

            connection.commit()
            return True

        except Error as exc:
            connection.rollback()
            print(f"Database initialization error: {exc}")
            return False

        finally:
            self.close(connection, cursor)

    def save_reading(self, topic, payload):
        connection = self.connect()

        if connection is None:
            return False

        cursor = None

        fields = [
            "device_id", "timestamp", "run_id", "sequence",
            "synthetic", "pm25_ug_m3", "pm10_ug_m3",
            "co2_ppm", "co_ppm", "no2_ppb", "o3_ppb",
            "so2_ppb", "voc_ppb", "temperature_c",
            "humidity_percent", "pressure_hpa", "wind_speed_m_s",
        ]

        try:
            values = [payload[field] for field in fields]

            timestamp_index = fields.index("timestamp")
            values[timestamp_index] = self.parse_timestamp(
                payload["timestamp"]
            )

            cursor = connection.cursor()

            cursor.execute("""
                INSERT IGNORE INTO air_quality_readings (
                    topic, device_id, timestamp, run_id,
                    sequence_number, synthetic, pm25_ug_m3,
                    pm10_ug_m3, co2_ppm, co_ppm, no2_ppb,
                    o3_ppb, so2_ppb, voc_ppb, temperature_c,
                    humidity_percent, pressure_hpa, wind_speed_m_s
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s, %s, %s, %s, %s
                )
            """, [topic] + values)

            inserted = cursor.rowcount == 1
            connection.commit()
            return inserted

        except (Error, ValueError, KeyError, TypeError) as exc:
            connection.rollback()
            print(f"Save reading error: {exc}")
            return False

        finally:
            self.close(connection, cursor)

    def save_event(self, topic, payload, pollutant, value):
        if pollutant not in CLASSROOM_POLLUTION_THRESHOLDS:
            return False

        if pollutant not in POLLUTANT_INFO:
            return False

        threshold = CLASSROOM_POLLUTION_THRESHOLDS[pollutant]

        if value <= threshold:
            return False

        info = POLLUTANT_INFO[pollutant]
        severity = "HIGH" if value >= threshold * 2 else "WARNING"

        connection = self.connect()

        if connection is None:
            return False

        cursor = None

        try:
            event_timestamp = self.parse_timestamp(
                payload["timestamp"]
            )

            cursor = connection.cursor()

            cursor.execute("""
                INSERT IGNORE INTO air_quality_events (
                    topic, device_id, run_id, sequence_number,
                    pollutant, pollutant_name, measured_value,
                    threshold_value, unit, severity, event_timestamp
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                topic,
                payload["device_id"],
                payload["run_id"],
                payload["sequence"],
                pollutant,
                info["name"],
                float(value),
                float(threshold),
                info["unit"],
                severity,
                event_timestamp,
            ))

            inserted = cursor.rowcount == 1
            connection.commit()
            return inserted

        except (Error, ValueError, KeyError, TypeError) as exc:
            connection.rollback()
            print(f"Save event error: {exc}")
            return False

        finally:
            self.close(connection, cursor)

    def get_events(self, limit=100):
        connection = self.connect()

        if connection is None:
            return []

        cursor = None

        try:
            limit = max(1, min(int(limit), 500))
            cursor = connection.cursor(dictionary=True)

            cursor.execute("""
                SELECT *
                FROM air_quality_events
                ORDER BY event_timestamp DESC
                LIMIT %s
            """, (limit,))

            # fetchall() consumes the complete result before closing.
            return cursor.fetchall()

        except (Error, ValueError, TypeError) as exc:
            print(f"Events query error: {exc}")
            return []

        finally:
            self.close(connection, cursor)

    def get_history(self, device_id, start_time, end_time):
        connection = self.connect()

        if connection is None:
            return []

        cursor = None

        try:
            cursor = connection.cursor(dictionary=True)

            cursor.execute("""
                SELECT *
                FROM air_quality_readings
                WHERE device_id = %s
                  AND timestamp BETWEEN %s AND %s
                ORDER BY timestamp ASC
            """, (device_id, start_time, end_time))

            # Read all rows before closing this connection.
            return cursor.fetchall()

        except Error as exc:
            print(f"History query error: {exc}")
            return []

        finally:
            self.close(connection, cursor)


if __name__ == "__main__":
    database = Database()

    if database.initialize():
        print("Database tables initialized successfully.")
    else:
        print("Database initialization failed.")
