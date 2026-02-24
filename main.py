from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
import threading
import time

from database import Base, engine, get_db, SessionLocal
from models import Incident, AuditLog
from schemas import AuditResponse, IncidentCreate, AssignRequest, IncidentResponse, StatusUpdate
from enums import Role, Status
from auth import get_current_user
from fastapi.responses import JSONResponse
from services import (
    calculate_sla,
    validate_transition,
    create_audit,
    run_auto_escalation,
)

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Incident Escalation System")



def error_response(status_code: int, message: str):
    return JSONResponse(
        status_code=status_code,
        content={"success": False, "message": message},
    )


def success_response(message: str, data=None):
    return {
        "success": True,
        "message": message,
        "data": data,
    }


# ================= CREATE INCIDENT =================
@app.post("/incidents")
def create_incident(
    data: IncidentCreate,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user["role"] != Role.reporter:
        return error_response(403, "Only reporters can create incidents")

    incident = Incident(
        title=data.title.strip(),
        description=data.description.strip(),
        severity=data.severity,
        reported_by=user["id"],
        sla_deadline=calculate_sla(data.severity),
    )

    db.add(incident)
    db.commit()
    db.refresh(incident)

    return success_response(
        "Incident created successfully",
        IncidentResponse.model_validate(incident),
    )

# ================= LIST INCIDENTS =================
@app.get("/incidents")
def list_incidents(
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Incident)

    if user["role"] == Role.reporter:
        query = query.filter(Incident.reported_by == user["id"])
    elif user["role"] == Role.resolver:
        query = query.filter(Incident.assigned_to == user["id"])

    return query.order_by(Incident.created_at.desc()).all()


# ================= GET INCIDENT =================
@app.get("/incidents/{incident_id}")
def get_incident(
    incident_id: int,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    incident = db.get(Incident, incident_id)
    if not incident:
        return error_response(404, "Incident not found")

    if user["role"] == Role.reporter and incident.reported_by != user["id"]:
        return error_response(403, "Access denied")

    if user["role"] == Role.resolver and incident.assigned_to != user["id"]:
        return error_response(403, "Access denied")

    return success_response(
        "Incident fetched successfully",
        IncidentResponse.model_validate(incident),
    )

# ================= ASSIGN =================
@app.patch("/incidents/{incident_id}/assign")
def assign_incident(
    incident_id: int,
    req: AssignRequest,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user["role"] != Role.admin:
        return error_response(403, "Only admin can assign incidents")

    incident = db.get(Incident, incident_id)
    if not incident:
        return error_response(404, "Incident not found")

    validate_transition(incident.status, Status.assigned)

    prev = incident.status
    incident.assigned_to = req.resolver_id
    incident.status = Status.assigned
    incident.updated_at = datetime.utcnow()

    create_audit(db, incident.id, prev, incident.status, user["id"])
    db.commit()

    return success_response(
        "Incident assigned successfully",
        IncidentResponse.model_validate(incident),
    )

# ================= STATUS UPDATE =================
@app.patch("/incidents/{incident_id}/status")
def update_status(
    incident_id: int,
    req: StatusUpdate,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user["role"] != Role.resolver:
        return error_response(403, "Only resolver can update status")

    incident = db.get(Incident, incident_id)
    if not incident:
        return error_response(404, "Incident not found")

    if incident.assigned_to != user["id"]:
        return error_response(403, "This incident is not assigned to you")

    validate_transition(incident.status, req.status)

    if req.status == Status.resolved:
        if not req.resolution_notes or not req.resolution_notes.strip():
            return error_response(422, "Resolution notes are required")
        incident.resolution_notes = req.resolution_notes

    prev = incident.status
    incident.status = req.status
    incident.updated_at = datetime.utcnow()

    create_audit(db, incident.id, prev, incident.status, user["id"])
    db.commit()

    return success_response(
        "Status updated successfully",
        IncidentResponse.model_validate(incident),
    )
    
    
# ================= CLOSE =================
@app.patch("/incidents/{incident_id}/close")
def close_incident(
    incident_id: int,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user["role"] != Role.admin:
        return error_response(403, "Only admin can close incidents")

    incident = db.get(Incident, incident_id)
    if not incident:
        return error_response(404, "Incident not found")

    if incident.status != Status.resolved:
        return error_response(409, "Incident must be resolved before closing")

    prev = incident.status
    incident.status = Status.closed

    create_audit(db, incident.id, prev, incident.status, user["id"])
    db.commit()

    return success_response(
        "Incident closed successfully",
        IncidentResponse.model_validate(incident),
    )
# ================= MANUAL ESCALATE =================
@app.post("/incidents/{incident_id}/escalate")
def manual_escalate(
    incident_id: int,
    user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user["role"] != Role.admin:
        raise HTTPException(status_code=403)

    incident = db.get(Incident, incident_id)
    if not incident:
        raise HTTPException(status_code=404)

    if incident.escalation_level >= 2:
        return {"message": "Already at max escalation"}

    prev = incident.status

    incident.escalation_level += 1
    incident.status = Status.escalated

    if incident.escalation_level == 2:
        incident.assigned_to = user["id"]

    create_audit(db, incident.id, prev, incident.status, user["id"])

    db.commit()
    return incident


# ================= AUDIT HISTORY =================
@app.get("/incidents/{incident_id}/history")
def get_history(
    incident_id: int,
    db: Session = Depends(get_db),
):
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.incident_id == incident_id)
        .order_by(AuditLog.timestamp.asc())
        .all()
    )

    return success_response(
        "Audit history fetched successfully",
        [AuditResponse.model_validate(l) for l in logs],
    )

# ================= AUTO ESCALATION WORKER =================
def escalation_worker():
    while True:
        db = SessionLocal()
        try:
            run_auto_escalation(db)
        finally:
            db.close()
        time.sleep(60)


threading.Thread(target=escalation_worker, daemon=True).start()