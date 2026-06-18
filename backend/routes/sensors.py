from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from database import get_db, Machine, SensorData, Alert, Prediction
from utils.anomaly import detect_anomalies, compute_health_score
from ml.model import predict_failure

router = APIRouter()


class SensorReading(BaseModel):
    machine_id: str
    temperature: float
    pressure: float
    rpm: float
    vibration: float
    power_consumption: Optional[float] = 50.0


@router.post("/ingest")
def ingest_sensor(data: SensorReading, db: Session = Depends(get_db)):
    """Ingest a sensor reading, run anomaly detection and ML prediction."""
    machine = db.query(Machine).filter(Machine.machine_id == data.machine_id).first()
    if not machine:
        raise HTTPException(status_code=404, detail=f"Machine {data.machine_id} not found")

    # Save raw sensor reading
    reading = SensorData(
        machine_id=data.machine_id,
        temperature=data.temperature,
        pressure=data.pressure,
        rpm=data.rpm,
        vibration=data.vibration,
        power_consumption=data.power_consumption,
    )
    db.add(reading)

    sensor_dict = data.dict()

    # Anomaly detection
    anomalies = detect_anomalies(sensor_dict, machine.type)
    health_score = compute_health_score(sensor_dict, machine.type)

    # Save alerts for anomalies
    for anomaly in anomalies:
        alert = Alert(
            machine_id=data.machine_id,
            alert_type=anomaly["type"],
            severity=anomaly["severity"],
            message=anomaly["message"],
            value=anomaly["value"],
            threshold=anomaly["threshold"]
        )
        db.add(alert)

    # ML prediction
    runtime_hours = 1000.0  # could be tracked per machine
    prediction = predict_failure(sensor_dict, runtime_hours)

    pred_record = Prediction(
        machine_id=data.machine_id,
        failure_probability=prediction["failure_probability"],
        estimated_failure_hours=prediction["estimated_failure_hours"],
        failure_type=prediction["failure_type"],
        confidence=prediction["confidence"]
    )
    db.add(pred_record)

    # Update machine status based on health score
    if health_score >= 75:
        status = "healthy"
    elif health_score >= 45:
        status = "warning"
    else:
        status = "critical"

    machine.health_score = health_score
    machine.status = status

    db.commit()

    return {
        "status": "ingested",
        "machine_id": data.machine_id,
        "health_score": health_score,
        "machine_status": status,
        "anomalies": anomalies,
        "prediction": prediction
    }


@router.get("/{machine_id}/latest")
def get_latest(machine_id: str, db: Session = Depends(get_db)):
    reading = db.query(SensorData).filter(
        SensorData.machine_id == machine_id
    ).order_by(SensorData.recorded_at.desc()).first()

    if not reading:
        raise HTTPException(status_code=404, detail="No sensor data found")

    return {
        "machine_id": machine_id,
        "temperature": reading.temperature,
        "pressure": reading.pressure,
        "rpm": reading.rpm,
        "vibration": reading.vibration,
        "power_consumption": reading.power_consumption,
        "recorded_at": reading.recorded_at
    }


@router.get("/{machine_id}/history")
def get_history(machine_id: str, limit: int = 100, db: Session = Depends(get_db)):
    readings = db.query(SensorData).filter(
        SensorData.machine_id == machine_id
    ).order_by(SensorData.recorded_at.desc()).limit(limit).all()

    return [
        {
            "temperature": r.temperature,
            "pressure": r.pressure,
            "rpm": r.rpm,
            "vibration": r.vibration,
            "power_consumption": r.power_consumption,
            "recorded_at": r.recorded_at.isoformat()
        } for r in reversed(readings)
    ]
