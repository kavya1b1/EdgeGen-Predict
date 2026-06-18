from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from database import get_db, Machine, SensorData, Prediction, Alert
from utils.auth import get_current_user

router = APIRouter()


@router.get("/health-trends")
def health_trends(days: int = 7, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    """Health score over time per machine."""
    machines = db.query(Machine).all()
    since = datetime.utcnow() - timedelta(days=days)
    result = {}

    for m in machines:
        readings = db.query(SensorData).filter(
            SensorData.machine_id == m.machine_id,
            SensorData.recorded_at >= since
        ).order_by(SensorData.recorded_at).all()

        result[m.machine_id] = {
            "name": m.name,
            "current_health": m.health_score,
            "status": m.status,
            "timestamps": [r.recorded_at.isoformat() for r in readings],
            "temperature": [r.temperature for r in readings],
            "vibration": [r.vibration for r in readings],
            "pressure": [r.pressure for r in readings],
        }

    return result


@router.get("/failure-trends")
def failure_trends(days: int = 7, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    """Failure probability trends."""
    since = datetime.utcnow() - timedelta(days=days)
    machines = db.query(Machine).all()
    result = {}

    for m in machines:
        preds = db.query(Prediction).filter(
            Prediction.machine_id == m.machine_id,
            Prediction.predicted_at >= since
        ).order_by(Prediction.predicted_at).all()

        result[m.machine_id] = {
            "name": m.name,
            "timestamps": [p.predicted_at.isoformat() for p in preds],
            "failure_probability": [round(p.failure_probability * 100, 1) for p in preds],
        }

    return result


@router.get("/machine-status-distribution")
def status_distribution(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    """Count of machines per status."""
    counts = db.query(Machine.status, func.count(Machine.id)).group_by(Machine.status).all()
    return {status: count for status, count in counts}


@router.get("/alert-trends")
def alert_trends(days: int = 7, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    """Alert counts over time by severity."""
    since = datetime.utcnow() - timedelta(days=days)

    # Group by date and severity
    results = {"warning": {}, "critical": {}}
    alerts = db.query(Alert).filter(Alert.created_at >= since).all()

    for alert in alerts:
        date_str = alert.created_at.strftime("%Y-%m-%d")
        sev = alert.severity
        if sev in results:
            results[sev][date_str] = results[sev].get(date_str, 0) + 1

    # Build sorted date list
    all_dates = sorted(set(list(results["warning"].keys()) + list(results["critical"].keys())))

    return {
        "dates": all_dates,
        "warning": [results["warning"].get(d, 0) for d in all_dates],
        "critical": [results["critical"].get(d, 0) for d in all_dates],
    }


@router.get("/overview")
def overview(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    """Top-level stats for the dashboard overview cards."""
    total_machines = db.query(Machine).count()
    healthy = db.query(Machine).filter(Machine.status == "healthy").count()
    warning = db.query(Machine).filter(Machine.status == "warning").count()
    critical = db.query(Machine).filter(Machine.status == "critical").count()

    avg_health = db.query(func.avg(Machine.health_score)).scalar() or 0
    total_alerts = db.query(Alert).filter(Alert.is_acknowledged == False).count()

    # Latest high-risk prediction
    top_risk = db.query(Prediction).order_by(Prediction.failure_probability.desc()).first()

    return {
        "total_machines": total_machines,
        "healthy": healthy,
        "warning": warning,
        "critical": critical,
        "avg_health_score": round(float(avg_health), 1),
        "unacknowledged_alerts": total_alerts,
        "highest_risk_machine": top_risk.machine_id if top_risk else None,
        "highest_risk_probability": round(top_risk.failure_probability * 100, 1) if top_risk else 0,
    }
