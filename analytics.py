
from datetime import datetime, timedelta, timezone

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt

from database import Database


class AirQualityAnalytics:
    """Historical air-quality analysis and chart generation."""

    def __init__(self, database=None):
        self.database = database or Database()

    def get_history(
        self,
        device_id,
        hours=24
    ):
        """Get readings for the selected station and period."""
        end_time = datetime.now(timezone.utc).replace(tzinfo=None)
        start_time = end_time - timedelta(hours=hours)

        return self.database.get_history(
            device_id,
            start_time,
            end_time
        )

    def calculate_statistics(self, readings):
        """Calculate average and peak pollutant concentrations."""
        fields = (
            "pm25_ug_m3",
            "pm10_ug_m3",
            "co2_ppm",
            "co_ppm",
            "no2_ppb",
            "o3_ppb",
            "so2_ppb",
            "voc_ppb",
        )

        statistics = {}

        for field in fields:
            values = [
                float(row[field])
                for row in readings
                if row.get(field) is not None
            ]

            if values:
                statistics[field] = {
                    "average": round(sum(values) / len(values), 2),
                    "maximum": round(max(values), 2),
                    "minimum": round(min(values), 2),
                }
            else:
                statistics[field] = {
                    "average": None,
                    "maximum": None,
                    "minimum": None,
                }

        return statistics

    def create_chart(
        self,
        readings,
        field,
        title,
        ylabel
    ):
        """Create a PNG chart and return its bytes."""
        if field not in (
            "pm25_ug_m3",
            "pm10_ug_m3",
        ):
            raise ValueError("Unsupported chart field")

        if not readings:
            return None

        timestamps = [
            row["timestamp"] for row in readings
        ]
        values = [
            float(row[field]) for row in readings
        ]

        fig, ax = plt.subplots(figsize=(10, 4))

        ax.plot(
            timestamps,
            values,
            marker=".",
            linewidth=1.5
        )

        ax.set_title(title)
        ax.set_xlabel("Time")
        ax.set_ylabel(ylabel)
        ax.grid(True, alpha=0.3)

        fig.autofmt_xdate()
        fig.tight_layout()

        import io

        image_buffer = io.BytesIO()
        fig.savefig(
            image_buffer,
            format="png",
            dpi=120
        )
        plt.close(fig)

        image_buffer.seek(0)
        return image_buffer.getvalue()
