#!/usr/bin/env python3
"""
Seed script — populates the database with realistic historical sensor data,
predictions, and alerts so the dashboard looks alive on first boot.

Usage:
    python scripts/seed_data.py
    # or inside Docker:
    docker exec edgegen_backend python /app/../scripts/seed_data.py
"""

import sys
import os
import random
import math
from datetime import datetime, timedelta

# Make sure backend modules are importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from database import SessionLocal, Machine, SensorData, Prediction, Alert
from utils.anomaly import detect_anomalies, compute_health_score
from ml.model import predict_failure

MACHINES = [
    {"machine_id": "MCH-001", "type": "Compressor"},
    {"machine_id": "MCH-002", "type": "Pump"},
    {"machine_id": "MCH-003", "type": "Turbine"},
    {"machine_id": "MCH-004", "type": "Conveyor"},
    {"machine_id": "MCH-005", "type": "Press"},
    {"machine_id": "MCH-006", "type": "Cooling"},
]

BASE_READINGS = {
    "MCH-001": {"temperature": 68, "pressure": 95, "rpm": 2600, "vibration": 2.2, "power_consumption": 48},
    "MCH-002": {"temperature": 72, "pressure": 108, "rpm": 2400, "vibration": 3.8, "power_consumption": 42},
    "MCH-003": {"temperature": 88, "pressure": 155, "rpm": 5100, "vibration": 4.8, "power_consumption": 95},
    "MCH-004": {"temperature": 55, "pressure": 75,  "rpm": 1800, "vibration": 1.5, "power_consumption": 30},
    "MCH-005": {"temperature": 76, "pressure": 122, "rpm": 2200, "vibration": 4.1, "power_consumption": 60},
    "MCH-006": {"temperature": 42, "pressure": 65,  "rpm": 1500, "vibration": 1.2, "power_consumption": 25},
}

# Degradation multipliers — MCH-003 is failing, MCH-002 is warning
DEGRADATION = {
    "MCH-001": 0.0,
    "MCH-002": 0.25,
    "MCH-003": 0.55,
    "MCH-004": 0.02,
    "MCH-005": 0.18,
    "MCH-006": 0.0,
}


def make_reading(machine_id, base, deg, t_offset_minutes):
    t = t_offset_minutes / 60.0
    drift = math.sin(t * 0.3) * 0.04
    noise = lambda v: v * (1 + random.uniform(-0.02, 0.02))

    r = {k: noise(v * (1 + drift)) for k, v in base.items()}
    r["temperature"] *= (1 + deg * 0.8)
    r["vibration"] *= (1 + deg * 1.6)
    r["pressure"] *= (1 + deg * 0.4)

    # Occasional spikes
    if random.random() < 0.04:
        sensor = random.choice(["temperature", "vibration", "pressure"])
        r[sensor] *= random.uniform(1.1, 1.3)

    for k in r:
        r[k] = round(r[k], 2)

    return r


def seed(hours_back=48, interval_minutes=5):
    db = SessionLocal()
    total_readings = 0
    total_alerts = 0
    total_preds = 0

    print(f"Seeding {hours_back}h of data at {interval_minutes}min intervals...")
    print(f"That's {int(hours_back * 60 / interval_minutes)} readings per machine.\n")

    now = datetime.utcnow()

    for m in MACHINES:
        mid = m["machine_id"]
        mtype = m["type"]
        base = BASE_READINGS[mid]
        deg = DEGRADATION[mid]

        minutes_total = int(hours_back * 60)
        steps = range(minutes_total, 0, -interval_minutes)

        for offset in steps:
            ts = now - timedelta(minutes=offset)
            r = make_reading(mid, base, deg, minutes_total - offset)

            sensor = SensorData(
                machine_id=mid,
                temperature=r["temperature"],
                pressure=r["pressure"],
                rpm=r["rpm"],
                vibration=r["vibration"],
                power_consumption=r["power_consumption"],
                recorded_at=ts
            )
            db.add(sensor)
            total_readings += 1

            # Every 5 readings, add a prediction
            if total_readings % 5 == 0:
                pred_result = predict_failure(r, runtime_hours=1000 + (minutes_total - offset) / 60)
                pred = Prediction(
                    machine_id=mid,
                    failure_probability=pred_result["failure_probability"],
                    estimated_failure_hours=pred_result["estimated_failure_hours"],
                    failure_type=pred_result["failure_type"],
                    confidence=pred_result["confidence"],
                    predicted_at=ts
                )
                db.add(pred)
                total_preds += 1

            # Anomaly detection → alerts
            anomalies = detect_anomalies(r, mtype)
            for anomaly in anomalies:
                alert = Alert(
                    machine_id=mid,
                    alert_type=anomaly["type"],
                    severity=anomaly["severity"],
                    message=anomaly["message"],
                    value=anomaly["value"],
                    threshold=anomaly["threshold"],
                    is_acknowledged=random.random() < 0.6,  # 60% already acked
                    created_at=ts
                )
                db.add(alert)
                total_alerts += 1

        # Update machine health score based on latest reading
        latest_r = make_reading(mid, base, deg, minutes_total)
        health = compute_health_score(latest_r, mtype)
        status = "healthy" if health >= 75 else "warning" if health >= 45 else "critical"

        machine = db.query(Machine).filter(Machine.machine_id == mid).first()
        if machine:
            machine.health_score = health
            machine.status = status

        print(f"  ✓ {mid} ({mtype}): health={health:.1f}% [{status}]")

    db.commit()
    db.close()

    print(f"\nSeeding complete:")
    print(f"  Sensor readings: {total_readings}")
    print(f"  Predictions:     {total_preds}")
    print(f"  Alerts:          {total_alerts}")


if __name__ == "__main__":
    seed(hours_back=48, interval_minutes=5)
