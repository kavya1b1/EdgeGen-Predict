#!/usr/bin/env python3
"""
EdgeGen Predict — Edge Simulator
Generates realistic sensor readings and pushes them to the FastAPI backend.
Usage: python edge_simulator.py [--url http://localhost:8000] [--interval 5] [--cycles 100]
"""

import argparse
import time
import random
import math
import requests
from datetime import datetime

MACHINES = [
    {"machine_id": "MCH-001", "type": "Compressor", "base": {"temperature": 68, "pressure": 95, "rpm": 2600, "vibration": 2.2, "power_consumption": 48}},
    {"machine_id": "MCH-002", "type": "Pump",       "base": {"temperature": 72, "pressure": 108, "rpm": 2400, "vibration": 3.8, "power_consumption": 42}},
    {"machine_id": "MCH-003", "type": "Turbine",    "base": {"temperature": 88, "pressure": 155, "rpm": 5100, "vibration": 4.8, "power_consumption": 95}},
    {"machine_id": "MCH-004", "type": "Conveyor",   "base": {"temperature": 55, "pressure": 75, "rpm": 1800, "vibration": 1.5, "power_consumption": 30}},
    {"machine_id": "MCH-005", "type": "Press",      "base": {"temperature": 76, "pressure": 122, "rpm": 2200, "vibration": 4.1, "power_consumption": 60}},
    {"machine_id": "MCH-006", "type": "Cooling",    "base": {"temperature": 42, "pressure": 65, "rpm": 1500, "vibration": 1.2, "power_consumption": 25}},
]

# Machines with degrading behavior (simulate failure buildup)
DEGRADING = {"MCH-003": 0.0, "MCH-002": 0.0}


def add_noise(value, pct=0.03):
    return value * (1 + random.uniform(-pct, pct))


def simulate_reading(machine: dict, cycle: int) -> dict:
    mid = machine["machine_id"]
    base = machine["base"]

    # Sinusoidal drift to mimic real operational cycles
    t = cycle / 10.0
    drift = math.sin(t) * 0.05

    reading = {k: add_noise(v * (1 + drift)) for k, v in base.items()}

    # Degrading machines get progressively worse
    if mid in DEGRADING:
        deg = DEGRADING[mid]
        DEGRADING[mid] = min(deg + 0.003, 0.6)
        reading["temperature"] *= (1 + deg)
        reading["vibration"] *= (1 + deg * 1.5)
        reading["pressure"] *= (1 + deg * 0.5)

    # Occasional spikes
    if random.random() < 0.05:
        sensor = random.choice(["temperature", "vibration", "pressure"])
        reading[sensor] *= random.uniform(1.15, 1.35)

    # Round nicely
    for k in reading:
        reading[k] = round(reading[k], 2)

    reading["machine_id"] = mid
    return reading


def push_reading(url: str, reading: dict, token: str = None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        r = requests.post(f"{url}/api/sensors/ingest", json=reading, headers=headers, timeout=5)
        if r.status_code == 200:
            data = r.json()
            health = data.get("health_score", "?")
            status = data.get("machine_status", "?")
            anomalies = len(data.get("anomalies", []))
            print(f"[{datetime.now().strftime('%H:%M:%S')}] {reading['machine_id']} | "
                  f"T={reading['temperature']:.1f}°C P={reading['pressure']:.1f}psi "
                  f"RPM={reading['rpm']:.0f} Vib={reading['vibration']:.2f} | "
                  f"Health={health:.1f}% [{status.upper()}] | Anomalies={anomalies}")
        else:
            print(f"[ERROR] {reading['machine_id']}: {r.status_code} {r.text[:80]}")
    except requests.exceptions.ConnectionError:
        print(f"[WARN] Could not connect to {url}. Is the backend running?")
    except Exception as e:
        print(f"[ERROR] {e}")


def get_token(url: str, username: str = "admin", password: str = "admin123") -> str:
    try:
        r = requests.post(f"{url}/api/auth/login", json={"username": username, "password": password}, timeout=5)
        if r.status_code == 200:
            token = r.json().get("access_token")
            print(f"[AUTH] Logged in as {username}")
            return token
        print(f"[AUTH] Login failed: {r.text}")
    except Exception as e:
        print(f"[AUTH] Could not authenticate: {e}")
    return None


def main():
    parser = argparse.ArgumentParser(description="EdgeGen Predict — Edge Sensor Simulator")
    parser.add_argument("--url", default="http://localhost:8000", help="Backend API URL")
    parser.add_argument("--interval", type=float, default=3.0, help="Seconds between readings")
    parser.add_argument("--cycles", type=int, default=0, help="Number of cycles (0=infinite)")
    parser.add_argument("--username", default="admin")
    parser.add_argument("--password", default="admin123")
    args = parser.parse_args()

    print(f"EdgeGen Predict — Edge Simulator")
    print(f"Backend: {args.url}")
    print(f"Interval: {args.interval}s | Machines: {len(MACHINES)}")
    print("-" * 80)

    token = get_token(args.url, args.username, args.password)

    cycle = 0
    try:
        while True:
            for machine in MACHINES:
                reading = simulate_reading(machine, cycle)
                push_reading(args.url, reading, token)

            cycle += 1
            if args.cycles > 0 and cycle >= args.cycles:
                print(f"\nCompleted {args.cycles} cycles. Exiting.")
                break

            time.sleep(args.interval)

    except KeyboardInterrupt:
        print("\nSimulator stopped.")


if __name__ == "__main__":
    main()
