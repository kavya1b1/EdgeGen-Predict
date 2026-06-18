from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from database import get_db, Machine, SensorData, Alert, Prediction, MaintenanceReport
from utils.auth import get_current_user
from utils.gemini import generate_maintenance_report
from utils.anomaly import detect_anomalies
from io import BytesIO
import json
from datetime import datetime

router = APIRouter()


@router.post("/{machine_id}/generate")
def generate_report(machine_id: str, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    """Generate an AI-powered maintenance report using Groq AI (LLaMA-3)."""
    machine = db.query(Machine).filter(Machine.machine_id == machine_id).first()
    if not machine:
        raise HTTPException(status_code=404, detail="Machine not found")

    # Get latest sensor reading
    latest_sensor = db.query(SensorData).filter(
        SensorData.machine_id == machine_id
    ).order_by(SensorData.recorded_at.desc()).first()

    # Get latest prediction
    latest_pred = db.query(Prediction).filter(
        Prediction.machine_id == machine_id
    ).order_by(Prediction.predicted_at.desc()).first()

    sensor_dict = {}
    if latest_sensor:
        sensor_dict = {
            "temperature": latest_sensor.temperature,
            "pressure": latest_sensor.pressure,
            "rpm": latest_sensor.rpm,
            "vibration": latest_sensor.vibration,
            "power_consumption": latest_sensor.power_consumption,
        }

    anomalies = detect_anomalies(sensor_dict, machine.type)

    pred_dict = {}
    if latest_pred:
        pred_dict = {
            "failure_probability": latest_pred.failure_probability,
            "estimated_failure_hours": latest_pred.estimated_failure_hours,
            "failure_type": latest_pred.failure_type,
        }

    machine_dict = {
        "name": machine.name,
        "type": machine.type,
        "location": machine.location,
        "health_score": machine.health_score,
        "status": machine.status,
    }

    # Call Groq AI
    ai_result = generate_maintenance_report(machine_dict, sensor_dict, anomalies, pred_dict)

    # Save report to DB
    report = MaintenanceReport(
        machine_id=machine_id,
        generated_by=current_user.id,
        risk_summary=ai_result.get("risk_summary"),
        root_cause=ai_result.get("root_cause"),
        recommendations=ai_result.get("recommendations"),
        anomalies_detected=anomalies,
        report_data={
            "sensor": sensor_dict,
            "prediction": pred_dict,
            "ai_result": ai_result
        }
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    return {
        "report_id": report.id,
        "machine_id": machine_id,
        "machine_name": machine.name,
        "risk_summary": ai_result.get("risk_summary"),
        "root_cause": ai_result.get("root_cause"),
        "recommendations": ai_result.get("recommendations"),
        "priority": ai_result.get("priority"),
        "estimated_downtime": ai_result.get("estimated_downtime"),
        "anomalies": anomalies,
        "sensor_data": sensor_dict,
        "prediction": pred_dict,
        "generated_at": report.created_at.isoformat()
    }


@router.get("/{machine_id}")
def list_reports(machine_id: str, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    reports = db.query(MaintenanceReport).filter(
        MaintenanceReport.machine_id == machine_id
    ).order_by(MaintenanceReport.created_at.desc()).limit(10).all()

    return [
        {
            "id": r.id,
            "risk_summary": r.risk_summary,
            "root_cause": r.root_cause,
            "recommendations": r.recommendations,
            "created_at": r.created_at.isoformat()
        } for r in reports
    ]


@router.get("/{machine_id}/pdf/{report_id}")
def download_pdf(machine_id: str, report_id: int, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    """Generate and download PDF report."""
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable

    report = db.query(MaintenanceReport).filter(
        MaintenanceReport.id == report_id,
        MaintenanceReport.machine_id == machine_id
    ).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")

    machine = db.query(Machine).filter(Machine.machine_id == machine_id).first()

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, topMargin=0.75*inch, bottomMargin=0.75*inch)
    styles = getSampleStyleSheet()
    elements = []

    # Title
    title_style = ParagraphStyle("title", parent=styles["Title"], textColor=colors.HexColor("#0d6efd"), fontSize=20)
    elements.append(Paragraph("EdgeGen Predict — Maintenance Report", title_style))
    elements.append(Spacer(1, 12))
    elements.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#0d6efd")))
    elements.append(Spacer(1, 12))

    # Machine info table
    machine_info = [
        ["Machine", machine.name],
        ["Type", machine.type],
        ["Location", machine.location or "N/A"],
        ["Health Score", f"{machine.health_score:.1f}%"],
        ["Status", machine.status.upper()],
        ["Report Generated", report.created_at.strftime("%Y-%m-%d %H:%M UTC")],
    ]
    t = Table(machine_info, colWidths=[2*inch, 4*inch])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#f0f4ff")),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#dee2e6")),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(t)
    elements.append(Spacer(1, 18))

    header_style = ParagraphStyle("h2", parent=styles["Heading2"], textColor=colors.HexColor("#1a1a2e"), fontSize=13)
    body_style = ParagraphStyle("body", parent=styles["Normal"], fontSize=10, leading=14)

    for section_title, content in [
        ("Risk Summary", report.risk_summary),
        ("Root Cause Analysis", report.root_cause),
        ("Maintenance Recommendations", report.recommendations),
    ]:
        if content:
            elements.append(Paragraph(section_title, header_style))
            elements.append(Spacer(1, 4))
            elements.append(Paragraph(content.replace("\n", "<br/>"), body_style))
            elements.append(Spacer(1, 14))

    # Anomalies
    if report.anomalies_detected:
        elements.append(Paragraph("Detected Anomalies", header_style))
        elements.append(Spacer(1, 4))
        for a in report.anomalies_detected:
            color = "#dc3545" if a.get("severity") == "critical" else "#fd7e14"
            p = Paragraph(f'<font color="{color}">• [{a["severity"].upper()}] {a["message"]}</font>', body_style)
            elements.append(p)
        elements.append(Spacer(1, 14))

    elements.append(HRFlowable(width="100%", thickness=0.5, color=colors.grey))
    elements.append(Spacer(1, 6))
    elements.append(Paragraph("Generated by EdgeGen Predict AI Copilot", ParagraphStyle("footer", parent=styles["Normal"], fontSize=8, textColor=colors.grey)))

    doc.build(elements)
    buffer.seek(0)

    return StreamingResponse(
        buffer,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=report_{machine_id}_{report_id}.pdf"}
    )
