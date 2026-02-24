from pydantic import BaseModel, Field
from enums import Severity, Status
from typing import Optional
from datetime import datetime
from typing import List


class IncidentCreate(BaseModel):
    title: str = Field(min_length=8)
    description: str = Field(min_length=20)
    severity: Severity


class AssignRequest(BaseModel):
    resolver_id: int


class StatusUpdate(BaseModel):
    status: Status
    resolution_notes: Optional[str] = None
    reason: Optional[str] = None
    
    # ================= RESPONSE MODELS =================

class IncidentResponse(BaseModel):
    id: int
    title: str
    description: str
    severity: Severity
    reported_by: int
    assigned_to: Optional[int]
    status: Status
    escalation_level: int
    sla_deadline: datetime
    resolution_notes: Optional[str]
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class AuditResponse(BaseModel):
    id: int
    incident_id: int
    previous_status: Optional[Status]
    new_status: Optional[Status]
    changed_by: int
    reason: Optional[str]
    timestamp: datetime

    class Config:
        from_attributes = True


class MessageResponse(BaseModel):
    message: str