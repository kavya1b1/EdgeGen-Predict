from typing import List, Dict

# Normal operating thresholds per machine type
THRESHOLDS = {
    "default": {
        "temperature": {"warning": 80, "critical": 95},
        "pressure": {"warning": 120, "critical": 150},
        "rpm": {"warning": 3200, "critical": 3600},
        "vibration": {"warning": 4.5, "critical": 7.0},
    },
    "Compressor": {
        "temperature": {"warning": 85, "critical": 100},
        "pressure": {"warning": 140, "critical": 170},
        "rpm": {"warning": 3000, "critical": 3500},
        "vibration": {"warning": 5.0, "critical": 8.0},
    },
    "Pump": {
        "temperature": {"warning": 75, "critical": 90},
        "pressure": {"warning": 110, "critical": 135},
        "rpm": {"warning": 2800, "critical": 3200},
        "vibration": {"warning": 4.0, "critical": 6.5},
    },
    "Turbine": {
        "temperature": {"warning": 90, "critical": 110},
        "pressure": {"warning": 160, "critical": 200},
        "rpm": {"warning": 5000, "critical": 6000},
        "vibration": {"warning": 3.5, "critical": 6.0},
    },
}


def detect_anomalies(sensor: dict, machine_type: str = "default") -> List[Dict]:
    thresholds = THRESHOLDS.get(machine_type, THRESHOLDS["default"])
    anomalies = []

    checks = [
        ("temperature", sensor.get("temperature"), "Overheating"),
        ("pressure", sensor.get("pressure"), "Pressure Spike"),
        ("vibration", sensor.get("vibration"), "Abnormal Vibration"),
        ("rpm", sensor.get("rpm"), "RPM Fluctuation"),
    ]

    for key, value, label in checks:
        if value is None:
            continue
        t = thresholds.get(key, THRESHOLDS["default"].get(key, {}))
        if value >= t.get("critical", 999):
            anomalies.append({
                "type": key,
                "label": label,
                "severity": "critical",
                "value": value,
                "threshold": t["critical"],
                "message": f"{label} detected: {key} at {value:.1f} (critical threshold: {t['critical']})"
            })
        elif value >= t.get("warning", 999):
            anomalies.append({
                "type": key,
                "label": label,
                "severity": "warning",
                "value": value,
                "threshold": t["warning"],
                "message": f"{label} detected: {key} at {value:.1f} (warning threshold: {t['warning']})"
            })

    return anomalies


def compute_health_score(sensor: dict, machine_type: str = "default") -> float:
    thresholds = THRESHOLDS.get(machine_type, THRESHOLDS["default"])
    score = 100.0
    penalty_map = {
        "temperature": 25,
        "pressure": 20,
        "vibration": 30,
        "rpm": 25,
    }

    for key, penalty in penalty_map.items():
        value = sensor.get(key)
        if value is None:
            continue
        t = thresholds.get(key, THRESHOLDS["default"].get(key, {}))
        warn = t.get("warning", 999)
        crit = t.get("critical", 9999)
        if value >= crit:
            score -= penalty
        elif value >= warn:
            score -= penalty * (value - warn) / (crit - warn)

    return max(0.0, round(score, 1))
