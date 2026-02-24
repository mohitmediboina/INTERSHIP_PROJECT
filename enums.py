from enum import Enum


class Role(str, Enum):
    reporter = "REPORTER"
    resolver = "RESOLVER"
    admin = "ADMIN"


class Status(str, Enum):
    open = "OPEN"
    assigned = "ASSIGNED"
    in_progress = "IN_PROGRESS"
    resolved = "RESOLVED"
    closed = "CLOSED"
    escalated = "ESCALATED"


class Severity(str, Enum):
    low = "LOW"
    medium = "MEDIUM"
    high = "HIGH"
    critical = "CRITICAL"