from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from database import get_db, Machine, SensorData
from utils.auth import get_current_user

router = APIRouter()


class MachineCreate(BaseModel):
    machine_id: str
    name: str
    type: str
    location: Optional[str] = None


@router.get("/")
def list_machines(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    machines = db.query(Machine).all()
    result = []
    for m in machines:
        # Get latest sensor reading
        latest = db.query(SensorData).filter(
            SensorData.machine_id == m.machine_id
        ).order_by(SensorData.recorded_at.desc()).first()

        result.append({
            "id": m.id,
            "machine_id": m.machine_id,
            "name": m.name,
            "type": m.type,
            "location": m.location,
            "status": m.status,
            "health_score": m.health_score,
            "last_maintenance": m.last_maintenance,
            "installed_at": m.installed_at,
            "latest_sensor": {
                "temperature": latest.temperature if latest else None,
                "pressure": latest.pressure if latest else None,
                "rpm": latest.rpm if latest else None,
                "vibration": latest.vibration if latest else None,
                "power_consumption": latest.power_consumption if latest else None,
                "recorded_at": latest.recorded_at if latest else None,
            } if latest else None
        })
    return result


@router.get("/summary")
def get_summary(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    total = db.query(Machine).count()
    healthy = db.query(Machine).filter(Machine.status == "healthy").count()
    warning = db.query(Machine).filter(Machine.status == "warning").count()
    critical = db.query(Machine).filter(Machine.status == "critical").count()
    offline = db.query(Machine).filter(Machine.status == "offline").count()

    return {
        "total": total,
        "healthy": healthy,
        "warning": warning,
        "critical": critical,
        "offline": offline
    }


@router.get("/{machine_id}")
def get_machine(machine_id: str, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    machine = db.query(Machine).filter(Machine.machine_id == machine_id).first()
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found")

    # Get last 50 sensor readings
    sensors = db.query(SensorData).filter(
        SensorData.machine_id == machine_id
    ).order_by(SensorData.recorded_at.desc()).limit(50).all()

    return {
        "machine": {
            "id": machine.id,
            "machine_id": machine.machine_id,
            "name": machine.name,
            "type": machine.type,
            "location": machine.location,
            "status": machine.status,
            "health_score": machine.health_score,
            "last_maintenance": machine.last_maintenance,
            "installed_at": machine.installed_at,
        },
        "sensor_history": [
            {
                "temperature": s.temperature,
                "pressure": s.pressure,
                "rpm": s.rpm,
                "vibration": s.vibration,
                "power_consumption": s.power_consumption,
                "recorded_at": s.recorded_at,
            } for s in reversed(sensors)
        ]
    }


@router.post("/")
def create_machine(data: MachineCreate, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    if db.query(Machine).filter(Machine.machine_id == data.machine_id).first():
        raise HTTPException(status_code=400, detail="Machine ID already exists")
    machine = Machine(**data.dict())
    db.add(machine)
    db.commit()
    db.refresh(machine)
    return {"message": "Machine created", "machine_id": machine.machine_id}


@router.put("/{machine_id}/maintenance")
def mark_maintenance(machine_id: str, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    machine = db.query(Machine).filter(Machine.machine_id == machine_id).first()
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found")
    machine.last_maintenance = datetime.utcnow()
    machine.health_score = min(100.0, machine.health_score + 20)
    machine.status = "healthy" if machine.health_score >= 70 else machine.status
    db.commit()
    return {"message": "Maintenance recorded"}
