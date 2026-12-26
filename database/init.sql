
CREATE DATABASE IF NOT EXISTS urban_air_quality
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE urban_air_quality;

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
);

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
);
