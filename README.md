# 🚨 Incident Escalation & SLA Tracking System

A production-style FastAPI backend that manages enterprise incidents with strict workflow control, SLA monitoring, automatic escalation, role-based access, and immutable audit logging.

This project is designed to simulate how real companies (IT helpdesk, SRE teams, support operations) manage and escalate critical issues.

---

# 🧠 What This System Does

This system allows organizations to:

* Employees (Reporters) raise incidents
* Admin assigns incidents to resolvers
* Resolvers work and resolve issues
* System automatically escalates overdue incidents
* Every state change is permanently audited

⚠️ This is **not a simple CRUD app** — it enforces workflow rules, time-based logic, and role permissions.

---

# 🏗️ Tech Stack

* FastAPI
* SQLAlchemy
* SQLite
* Pydantic
* Python threading (demo auto-escalation worker)

---

# 📁 Project Structure

```
incident-escalation-system/
│
├── main.py          # API routes & background worker
├── database.py      # DB connection & session
├── models.py        # ORM models
├── schemas.py       # Request/response schemas
├── enums.py         # Roles, Status, Severity
├── auth.py          # Header-based auth simulation
├── services.py      # Core business logic
└── requirements.txt
```

---

# 👥 User Roles

## 1. Reporter

Can:

* Create incidents
* View own incidents

Cannot:

* Assign
* Resolve
* Close

---

## 2. Resolver

Can:

* Accept assigned incidents
* Move to In Progress
* Mark as Resolved

Cannot:

* Close incidents
* Assign incidents

---

## 3. Admin

Can:

* Assign incidents
* Close incidents
* Manually escalate
* View all incidents

---

# 🔄 Incident Lifecycle

```
OPEN → ASSIGNED → IN_PROGRESS → RESOLVED → CLOSED
                  ↘ ESCALATED
```

🚫 Illegal transitions are blocked with **409 Conflict**.

---

# ⏱️ SLA Logic (Time Engine)

Each severity has a deadline:

| Severity | SLA      |
| -------- | -------- |
| Critical | 4 hours  |
| High     | 8 hours  |
| Medium   | 24 hours |
| Low      | 48 hours |

Formula:

```
SLA Deadline = CreatedAt + Severity Duration
```

If deadline is crossed and incident is not resolved/closed → **auto escalation triggers**.

---

# 🔺 Escalation Logic

Escalation levels:

| Level | Meaning                   |
| ----- | ------------------------- |
| 0     | Normal                    |
| 1     | Warning                   |
| 2     | Critical (Admin involved) |

Rules:

* Auto or manual escalation increments level
* Max level = 2
* At Level 2 → Admin auto-assigned
* Further breaches do NOT increase level

---

# 🤖 Auto Escalation Worker

A background thread runs every 60 seconds and:

1. Finds overdue incidents
2. Skips resolved/closed
3. Increments escalation level
4. Updates status to ESCALATED
5. Writes audit log

⚠️ In production this would use Celery/cron.

---

# 📜 Audit Log (Immutable History)

Every status change creates an audit entry.

Fields:

* incident_id
* previous_status
* new_status
* changed_by
* reason
* timestamp

✅ Logs are append-only (never edited or deleted).

---

# 🚀 Setup Instructions

## 1. Clone or create project

```bash
mkdir incident-escalation-system
cd incident-escalation-system
```

## 2. Create virtual environment

```bash
python -m venv venv
```

Activate:

**Windows**

```
venv\Scripts\activate
```

**Mac/Linux**

```
source venv/bin/activate
```

## 3. Install dependencies

```bash
pip install -r requirements.txt
```

## 4. Run server

```bash
uvicorn main:app --reload
```

Open Swagger:

👉 [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

---

# 🔐 Authentication (Demo Mode)

This project uses header-based role simulation.

Every request must include:

```
x-user-role: REPORTER | RESOLVER | ADMIN
x-user-id: <integer>
```

Example:

```
x-user-role: REPORTER
x-user-id: 101
```

---

# 📡 API Endpoints

## Create Incident

**POST** `/incidents`

Role: Reporter

---

## List Incidents

**GET** `/incidents`

* Reporter → own incidents
* Resolver → assigned incidents
* Admin → all incidents

---

## Get Incident

**GET** `/incidents/{id}`

---

## Assign Incident

**PATCH** `/incidents/{id}/assign`

Role: Admin

---

## Update Status

**PATCH** `/incidents/{id}/status`

Role: Resolver (must be assigned owner)

---

## Close Incident

**PATCH** `/incidents/{id}/close`

Role: Admin

---

## Manual Escalation

**POST** `/incidents/{id}/escalate`

Role: Admin

---

## Audit History

**GET** `/incidents/{id}/history`

Returns full immutable timeline.

---

# 🧪 Recommended Test Flow

1. Reporter creates incident
2. Admin assigns
3. Resolver moves to In Progress
4. Resolver resolves (with notes)
5. Admin closes
6. Check audit history
7. Force SLA breach → verify auto escalation

---

# 🔍 How to Verify Auto Escalation

1. Create CRITICAL incident
2. Manually set `sla_deadline` in DB to past
3. Wait ~60 seconds
4. Fetch incident

Expected:

* escalation_level increases
* status becomes ESCALATED
* audit entry created

---

# ⚠️ Important Validation Rules

* Title ≥ 8 characters
* Description ≥ 20 characters
* Resolution notes required on RESOLVED
* Resolver must own incident
* Escalation level cannot exceed 2
* Illegal transitions return 409
* Unauthorized actions return 403

---

# 🧠 How This Reflects Real Systems

This architecture mirrors real enterprise platforms:

* IT Helpdesk systems
* SRE incident managers
* Customer support escalation systems
* Production outage trackers

Key production patterns demonstrated:

* Server-side state machine
* Time-based automation
* Role-based authorization
* Immutable audit trail
* Background workers

---

# 🚧 Known Demo Limitations

(These are acceptable for MVP/interview)

* Uses threading instead of Celery
* No pagination
* Header auth instead of JWT
* No notification system

---

# 🚀 Future Production Improvements

* Redis + Celery scheduler
* JWT authentication
* Email/Slack notifications
* Pagination & filtering
* Alembic migrations
* Dockerization
* Multi-admin routing

---

# 👨‍💻 Author Notes

This project is built to demonstrate **senior-level backend thinking**:

* deterministic workflows
* SLA enforcement
* defensive backend validation
* audit compliance
* time-driven automation

If you can explain this system clearly in an interview, you are already above most entry-level candidates.

---

**Happy building 🚀**
