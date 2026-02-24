from datetime import datetime, timedelta
from fastapi import HTTPException
from sqlalchemy.orm import Session

from enums import Severity, Status
from models import Incident, AuditLog

# SLA hours mapping
SLA_MAP = {
    Severity.critical: 4,
    Severity.high: 8,
    Severity.medium: 24,
    Severity.low: 48,
}


def calculate_sla(severity: Severity):
    return datetime.utcnow() + timedelta(hours=SLA_MAP[severity])


# STRICT TRANSITION MATRIX
ALLOWED_TRANSITIONS = {
    Status.open: [Status.assigned, Status.escalated],
    Status.assigned: [Status.in_progress, Status.escalated],
    Status.in_progress: [Status.resolved, Status.escalated],
    Status.resolved: [Status.closed],
}


def validate_transition(old_status, new_status):
    if old_status not in ALLOWED_TRANSITIONS:
        raise HTTPException(status_code=409, detail="Invalid transition")

    if new_status not in ALLOWED_TRANSITIONS[old_status]:
        raise HTTPException(status_code=409, detail="Invalid transition")


def create_audit(db, incident_id, prev, new, user_id, reason=None):
    log = AuditLog(
        incident_id=incident_id,
        previous_status=prev,
        new_status=new,
        changed_by=user_id,
        reason=reason,
    )
    db.add(log)


# 🔥 AUTO ESCALATION ENGINE
def run_auto_escalation(db: Session):
    now = datetime.utcnow()

    incidents = (
        db.query(Incident)
        .filter(
            Incident.status.in_(
                [Status.open, Status.assigned, Status.in_progress]
            ),
            Incident.sla_deadline < now,
        )
        .all()
    )

    for incident in incidents:
        if incident.escalation_level >= 2:
            continue

        prev = incident.status

        incident.escalation_level += 1
        incident.status = Status.escalated
        incident.updated_at = now

        # Level 2 rule → auto assign admin placeholder (0)
        if incident.escalation_level == 2:
            incident.assigned_to = 0

        create_audit(
            db,
            incident.id,
            prev,
            incident.status,
            user_id=0,
            reason="AUTO_ESCALATION",
        )

    db.commit()