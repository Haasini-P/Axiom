"""
AXIOM — Telemetry Simulator
Background thread that pushes realistic SCADA sensor data to TimescaleDB.
"""

import threading
import time
import random
import math
import psycopg2
import logging
from datetime import datetime

logger = logging.getLogger("axiom.telemetry")


class TelemetryGenerator:
    """
    Simulates realistic industrial telemetry data for demo purposes.
    Generates readings for pressure, temperature, vibration, flow, and gas detection.
    """

    # Simulated sensor tags and their normal operating parameters
    SENSORS = {
        "12-PT-101A": {"type": "pressure", "unit": "bar", "normal": 35.0, "noise": 2.0, "alarm_high": 42.0},
        "12-TT-101A": {"type": "temperature", "unit": "°C", "normal": 75.0, "noise": 5.0, "alarm_high": 95.0},
        "12-VT-101A-DE": {"type": "vibration", "unit": "mm/s", "normal": 4.5, "noise": 1.5, "alarm_high": 11.0},
        "12-VT-101A-NDE": {"type": "vibration", "unit": "mm/s", "normal": 3.8, "noise": 1.2, "alarm_high": 11.0},
        "12-FT-101": {"type": "flow", "unit": "m3/h", "normal": 340.0, "noise": 15.0, "alarm_high": 380.0},
        "GD-2201-LEL": {"type": "gas", "unit": "% LEL", "normal": 2.0, "noise": 1.5, "alarm_high": 10.0},
        "12-PT-201": {"type": "pressure", "unit": "bar", "normal": 2.8, "noise": 0.3, "alarm_high": 3.5},
        "12-TT-301": {"type": "temperature", "unit": "°C", "normal": 255.0, "noise": 10.0, "alarm_high": 320.0},
    }

    def __init__(self, dsn: str, interval_sec: int = 5):
        self._dsn = dsn
        self._interval = interval_sec
        self._running = False
        self._thread = None
        self._tick = 0
        # Anomaly scenario: gas detector elevated reading
        self._gas_elevated = True  # Matches the demo script scenario
        # In-memory cache: always kept up-to-date, used as DB fallback
        self._latest_readings: dict = {}

    def start(self):
        """Start the telemetry generator in a background thread."""
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()
        logger.info(f"Telemetry generator started (interval: {self._interval}s)")

    def stop(self):
        """Stop the telemetry generator."""
        self._running = False
        if self._thread:
            self._thread.join(timeout=10)
        logger.info("Telemetry generator stopped")

    def _run_loop(self):
        """Main generation loop."""
        while self._running:
            try:
                readings = self._generate_readings()
                # Always update in-memory cache regardless of DB availability
                for r in readings:
                    self._latest_readings[r["tag_id"]] = r
                self._write_readings(readings)
                self._tick += 1
            except Exception as e:
                logger.error(f"Telemetry generation error: {e}")
            time.sleep(self._interval)

    def _generate_readings(self):
        """Generate one batch of sensor readings."""
        readings = []
        now = datetime.utcnow()

        for tag_id, config in self.SENSORS.items():
            normal = config["normal"]
            noise = config["noise"]

            # Base value with sinusoidal drift + random noise
            drift = math.sin(self._tick * 0.1) * noise * 0.3
            jitter = random.gauss(0, noise * 0.2)
            value = normal + drift + jitter

            # Special scenario: Gas detector elevated (demo scenario)
            if tag_id == "GD-2201-LEL" and self._gas_elevated:
                value = 15.0 + random.gauss(0, 1.5)  # 15% LEL ± noise

            # Special scenario: Pump vibration trending up (bearing wear)
            if "VT-101A" in tag_id:
                wear_trend = min(self._tick * 0.01, 5.0)  # Gradual increase
                value += wear_trend

            # Clamp to reasonable range
            value = max(0.0, value)

            # Determine status code
            status = 0  # 0=normal, 1=alarm, 2=trip
            if value > config["alarm_high"]:
                status = 1
            if value > config["alarm_high"] * 1.2:
                status = 2

            readings.append({
                "time": now,
                "tag_id": tag_id,
                "val": round(value, 2),
                "unit": config["unit"],
                "status_code": status,
                "quality": "GOOD",
            })

        return readings

    def _write_readings(self, readings):
        """Write readings to TimescaleDB."""
        try:
            conn = psycopg2.connect(self._dsn)
            with conn.cursor() as cur:
                for r in readings:
                    cur.execute("""
                        INSERT INTO tag_telemetry (time, tag_id, val, unit, status_code, quality)
                        VALUES (%s, %s, %s, %s, %s, %s)
                    """, (r["time"], r["tag_id"], r["val"], r["unit"],
                          r["status_code"], r["quality"]))
            conn.commit()
            conn.close()
        except Exception as e:
            logger.debug(f"Telemetry write skipped (DB not ready): {e}")

    def get_latest_readings(self) -> list:
        """Get latest reading for each sensor (for API use).
        Tries PostgreSQL first; falls back to in-memory cache when DB unavailable.
        """
        # Try PostgreSQL first
        try:
            conn = psycopg2.connect(self._dsn)
            with conn.cursor() as cur:
                cur.execute("""
                    SELECT DISTINCT ON (tag_id)
                        tag_id, val, unit, status_code, quality, time
                    FROM tag_telemetry
                    ORDER BY tag_id, time DESC
                """)
                rows = cur.fetchall()
            conn.close()
            if rows:
                return [
                    {"tag_id": r[0], "val": r[1], "unit": r[2],
                     "status_code": r[3], "quality": r[4],
                     "time": r[5].isoformat() if r[5] else ""}
                    for r in rows
                ]
        except Exception:
            pass

        # Fallback: return in-memory cache (works without PostgreSQL)
        if self._latest_readings:
            return list(self._latest_readings.values())

        # If cache is also empty, generate a fresh snapshot immediately
        readings = self._generate_readings()
        for r in readings:
            self._latest_readings[r["tag_id"]] = r
        return readings
