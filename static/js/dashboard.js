
const metricDefinitions = [
    ["pm25_ug_m3", "PM2.5", "µg/m³"],
    ["pm10_ug_m3", "PM10", "µg/m³"],
    ["co2_ppm", "CO2", "ppm"],
    ["co_ppm", "CO", "ppm"],
    ["no2_ppb", "NO2", "ppb"],
    ["o3_ppb", "O3", "ppb"],
    ["so2_ppb", "SO2", "ppb"],
    ["voc_ppb", "VOC", "ppb"],
    ["temperature_c", "Temperature", "°C"],
    ["humidity_percent", "Humidity", "%"],
    ["pressure_hpa", "Pressure", "hPa"],
    ["wind_speed_m_s", "Wind speed", "m/s"]
];

let historyRequestId = 0;

function createStationCard(station) {
    const card = document.createElement("article");
    card.className = "station-card";

    const heading = document.createElement("h3");
    heading.textContent = station.device_id;

    const status = document.createElement("p");
    status.className = "station-status";
    status.textContent = station.stale ? "OFFLINE / STALE" : "ONLINE";
    status.style.color = station.stale ? "#dc2626" : "#16a34a";

    const grid = document.createElement("div");
    grid.className = "telemetry";

    metricDefinitions.forEach(([key, label, unit]) => {
        const metric = document.createElement("div");
        metric.className = "metric";

        const metricLabel = document.createElement("span");
        metricLabel.className = "metric-label";
        metricLabel.textContent = label;

        const metricValue = document.createElement("span");
        metricValue.className = "metric-value";

        const value = station.telemetry ? station.telemetry[key] : null;

        metricValue.textContent =
            typeof value === "number" && Number.isFinite(value)
                ? `${value.toFixed(2)} ${unit}`
                : `-- ${unit}`;

        metric.append(metricLabel, metricValue);
        grid.appendChild(metric);
    });

    const lastUpdate = document.createElement("p");
    lastUpdate.className = "last-update";
    lastUpdate.textContent = station.last_update_time
        ? `Last update: ${new Date(station.last_update_time).toLocaleString()}`
        : "No data received yet";

    card.append(heading, status, grid, lastUpdate);
    return card;
}

async function updateDashboard() {
    try {
        const [devicesResponse, statusResponse] = await Promise.all([
            fetch("/api/devices"),
            fetch("/api/status")
        ]);

        if (!devicesResponse.ok || !statusResponse.ok) {
            throw new Error("Server returned an error");
        }

        const devices = await devicesResponse.json();
        const mqttStatus = await statusResponse.json();

        const stationsContainer = document.getElementById("stations");

        stationsContainer.replaceChildren(
            ...devices.map(createStationCard)
        );

        const indicator = document.getElementById("connection-indicator");
        const connectionText = document.getElementById("connection-text");

        indicator.className = mqttStatus.connected
            ? "indicator online"
            : "indicator offline";

        connectionText.textContent = mqttStatus.connected
            ? "MQTT Connected"
            : "MQTT Disconnected";

    } catch (error) {
        console.error("Dashboard update failed:", error);

        document.getElementById("connection-indicator").className =
            "indicator offline";

        document.getElementById("connection-text").textContent =
            "Server unavailable";
    }
}

async function loadEvents() {
    const container = document.getElementById("events-list");

    if (!container) return;

    try {
        const response = await fetch("/api/events?limit=100");

        if (!response.ok) {
            throw new Error(`Events request failed: ${response.status}`);
        }

        const data = await response.json();
        container.replaceChildren();

        if (!data.events || data.events.length === 0) {
            const empty = document.createElement("p");
            empty.textContent = "No air quality events recorded yet.";
            container.appendChild(empty);
            return;
        }

        data.events.forEach(event => {
            const card = document.createElement("article");
            card.className = "event-card";

            const severity = document.createElement("span");
            severity.className =
                `event-severity ${String(event.severity).toLowerCase()}`;
            severity.textContent = event.severity;

            const title = document.createElement("h3");
            title.textContent =
                `${event.pollutant_name} — ${event.device_id}`;

            const measurement = document.createElement("p");
            measurement.textContent =
                `Measured: ${event.measured_value} ${event.unit}`;

            const threshold = document.createElement("p");
            threshold.textContent =
                `Classroom threshold: ${event.threshold_value} ${event.unit}`;

            const timestamp = document.createElement("p");
            timestamp.className = "event-time";
            timestamp.textContent = event.event_timestamp
                ? new Date(event.event_timestamp).toLocaleString()
                : "Time unavailable";

            card.append(severity, title, measurement, threshold, timestamp);
            container.appendChild(card);
        });

    } catch (error) {
        console.error("Events loading failed:", error);
        container.textContent = "Could not load air quality events.";
    }
}

async function fetchChartImage(field, query) {
    const response = await fetch(`/api/chart/${field}?${query}`);

    if (!response.ok) {
        throw new Error(`Chart ${field} failed: HTTP ${response.status}`);
    }

    const blob = await response.blob();

    if (!blob.type.includes("image")) {
        throw new Error(`Chart ${field} did not return an image`);
    }

    const objectUrl = URL.createObjectURL(blob);

    try {
        const preload = new Image();
        preload.src = objectUrl;

        await preload.decode();

        return objectUrl;
    } catch (error) {
        URL.revokeObjectURL(objectUrl);
        throw error;
    }
}

function replaceChartImage(imageId, newUrl) {
    const image = document.getElementById(imageId);

    if (!image) {
        URL.revokeObjectURL(newUrl);
        return;
    }

    const oldUrl = image.dataset.objectUrl;

    image.src = newUrl;
    image.dataset.objectUrl = newUrl;

    if (oldUrl) {
        URL.revokeObjectURL(oldUrl);
    }
}

async function loadHistory() {
    const deviceElement = document.getElementById("history-device");
    const hoursElement = document.getElementById("history-hours");
    const summary = document.getElementById("history-summary");
    const button = document.getElementById("load-history");

    if (!deviceElement || !hoursElement || !summary || !button) return;

    const requestId = ++historyRequestId;
    const device = deviceElement.value;
    const hours = hoursElement.value;

    const query =
        `device_id=${encodeURIComponent(device)}&hours=${encodeURIComponent(hours)}`;

    button.disabled = true;
    summary.textContent = "Loading historical data...";

    try {
        const [historyResponse, pm25Url, pm10Url] = await Promise.all([
            fetch(`/api/history?${query}`),
            fetchChartImage("pm25_ug_m3", query),
            fetchChartImage("pm10_ug_m3", query)
        ]);

        if (!historyResponse.ok) {
            URL.revokeObjectURL(pm25Url);
            URL.revokeObjectURL(pm10Url);
            throw new Error(`History request failed: ${historyResponse.status}`);
        }

        const data = await historyResponse.json();

        // Ignore results from older requests.
        if (requestId !== historyRequestId) {
            URL.revokeObjectURL(pm25Url);
            URL.revokeObjectURL(pm10Url);
            return;
        }

        replaceChartImage("pm25-chart", pm25Url);
        replaceChartImage("pm10-chart", pm10Url);

        summary.replaceChildren();

        const title = document.createElement("h3");
        title.textContent =
            `${device} — ${data.count} historical readings`;

        summary.appendChild(title);

        const statistics = data.statistics || {};

        for (const [field, label] of [
            ["pm25_ug_m3", "PM2.5"],
            ["pm10_ug_m3", "PM10"],
            ["co2_ppm", "CO2"],
            ["no2_ppb", "NO2"]
        ]) {
            const stat = statistics[field];
            const paragraph = document.createElement("p");

            if (stat && stat.average !== null) {
                paragraph.textContent =
                    `${label}: average ${stat.average}, peak ${stat.maximum}`;
            } else {
                paragraph.textContent = `${label}: no data`;
            }

            summary.appendChild(paragraph);
        }

        if (data.count === 0) {
            summary.append("No historical readings for this station and period.");
        }

    } catch (error) {
        if (requestId === historyRequestId) {
            console.error("History loading failed:", error);
            summary.textContent =
                "Could not load historical data. Previous charts are preserved.";
        }
    } finally {
        if (requestId === historyRequestId) {
            button.disabled = false;
        }
    }
}

document.addEventListener("DOMContentLoaded", () => {
    updateDashboard();
    loadEvents();

    setInterval(updateDashboard, 1000);
    setInterval(loadEvents, 5000);

    const loadButton = document.getElementById("load-history");
    const deviceElement = document.getElementById("history-device");
    const hoursElement = document.getElementById("history-hours");

    if (loadButton && deviceElement && hoursElement) {
        loadButton.addEventListener("click", loadHistory);
        deviceElement.addEventListener("change", loadHistory);
        hoursElement.addEventListener("change", loadHistory);

        loadHistory();
    }
});
