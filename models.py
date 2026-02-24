from sqlalchemy import Column, Integer, String, DateTime, Enum, Text
from datetime import datetime
from database import Base
from enums import Status, Severity


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    severity = Column(Enum(Severity), nullable=False)

    reported_by = Column(Integer, nullable=False)
    assigned_to = Column(Integer, nullable=True)

    status = Column(Enum(Status), default=Status.open, index=True)
    escalation_level = Column(Integer, default=0)

    sla_deadline = Column(DateTime, nullable=False)
    resolution_notes = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(Integer, nullable=False)
    previous_status = Column(Enum(Status))
    new_status = Column(Enum(Status))
    changed_by = Column(Integer)
    reason = Column(Text, nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)