from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db, Alert, Machine
from utils.auth import get_current_user

router = APIRouter()


@router.get("/")
def list_alerts(
    severity: str = None,
    acknowledged: bool = None,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    query = db.query(Alert).join(Machine, Alert.machine_id == Machine.machine_id)

    if severity:
        query = query.filter(Alert.severity == severity)
    if acknowledged is not None:
        query = query.filter(Alert.is_acknowledged == acknowledged)

    alerts = query.order_by(Alert.created_at.desc()).limit(limit).all()

    return [
        {
            "id": a.id,
            "machine_id": a.machine_id,
            "machine_name": db.query(Machine).filter(Machine.machine_id == a.machine_id).first().name,
            "alert_type": a.alert_type,
            "severity": a.severity,
            "message": a.message,
            "value": a.value,
            "threshold": a.threshold,
            "is_acknowledged": a.is_acknowledged,
            "created_at": a.created_at.isoformat()
        } for a in alerts
    ]


@router.put("/{alert_id}/acknowledge")
def acknowledge_alert(alert_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.is_acknowledged = True
    db.commit()
    return {"message": "Alert acknowledged"}


@router.get("/summary")
def alert_summary(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    total = db.query(Alert).count()
    critical = db.query(Alert).filter(Alert.severity == "critical", Alert.is_acknowledged == False).count()
    warning = db.query(Alert).filter(Alert.severity == "warning", Alert.is_acknowledged == False).count()
    unacked = db.query(Alert).filter(Alert.is_acknowledged == False).count()

    return {
        "total": total,
        "critical_unacked": critical,
        "warning_unacked": warning,
        "total_unacknowledged": unacked
    }
