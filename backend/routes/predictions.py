from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db, Prediction, Machine
from utils.auth import get_current_user

router = APIRouter()


@router.get("/")
def list_predictions(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    """Get latest prediction per machine."""
    machines = db.query(Machine).all()
    results = []

    for m in machines:
        pred = db.query(Prediction).filter(
            Prediction.machine_id == m.machine_id
        ).order_by(Prediction.predicted_at.desc()).first()

        results.append({
            "machine_id": m.machine_id,
            "machine_name": m.name,
            "machine_status": m.status,
            "health_score": m.health_score,
            "prediction": {
                "failure_probability": pred.failure_probability if pred else 0.0,
                "estimated_failure_hours": pred.estimated_failure_hours if pred else None,
                "failure_type": pred.failure_type if pred else None,
                "confidence": pred.confidence if pred else None,
                "predicted_at": pred.predicted_at if pred else None
            } if pred else None
        })

    return results


@router.get("/{machine_id}")
def get_machine_predictions(machine_id: str, limit: int = 20, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    machine = db.query(Machine).filter(Machine.machine_id == machine_id).first()
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found")

    preds = db.query(Prediction).filter(
        Prediction.machine_id == machine_id
    ).order_by(Prediction.predicted_at.desc()).limit(limit).all()

    return [
        {
            "id": p.id,
            "failure_probability": p.failure_probability,
            "estimated_failure_hours": p.estimated_failure_hours,
            "failure_type": p.failure_type,
            "confidence": p.confidence,
            "predicted_at": p.predicted_at.isoformat()
        } for p in preds
    ]
