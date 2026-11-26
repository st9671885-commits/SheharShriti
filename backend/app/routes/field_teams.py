from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.database import NO_ID, get_incident, reports_col, save_incident

router = APIRouter(
    prefix="/api/field-teams",
    tags=["Field Teams"],
)

# FIX: teams now exist for EVERY department the routing engine can
# choose. Before, incidents routed to DRAIN, TRANSIT, EV or GENERAL
# could never be assigned because no team existed for them.
FIELD_TEAMS = {
    "ROAD-TEAM-01": {
        "code": "ROAD-TEAM-01",
        "name": "Road Repair Team 01",
        "department_code": "ROAD",
        "department": "Roads & Infrastructure Department",
    },
    "ROAD-TEAM-02": {
        "code": "ROAD-TEAM-02",
        "name": "Road Repair Team 02",
        "department_code": "ROAD",
        "department": "Roads & Infrastructure Department",
    },
    "WASTE-TEAM-01": {
        "code": "WASTE-TEAM-01",
        "name": "Waste Response Team 01",
        "department_code": "WASTE",
        "department": "Waste Management Department",
    },
    "WATER-TEAM-01": {
        "code": "WATER-TEAM-01",
        "name": "Water Maintenance Team 01",
        "department_code": "WATER",
        "department": "Water Supply Department",
    },
    "ELEC-TEAM-01": {
        "code": "ELEC-TEAM-01",
        "name": "Street Lighting Maintenance Team 01",
        "department_code": "ELEC",
        "department": "Electrical & Street Lighting Department",
    },
    "DRAIN-TEAM-01": {
        "code": "DRAIN-TEAM-01",
        "name": "Drainage Maintenance Team 01",
        "department_code": "DRAIN",
        "department": "Drainage & Sewerage Department",
    },
    "TRANSIT-TEAM-01": {
        "code": "TRANSIT-TEAM-01",
        "name": "Public Transport Response Team 01",
        "department_code": "TRANSIT",
        "department": "Public Transport Department",
    },
    "EV-TEAM-01": {
        "code": "EV-TEAM-01",
        "name": "EV Infrastructure Team 01",
        "department_code": "EV",
        "department": "EV & Urban Mobility Infrastructure Department",
    },
    "GENERAL-TEAM-01": {
        "code": "GENERAL-TEAM-01",
        "name": "General Services Team 01",
        "department_code": "GENERAL",
        "department": "Civic Infrastructure & General Services Department",
    },
}

CATEGORY_CODES = {
    "road": "ROAD",
    "streetlight": "ELEC",
    "waste": "WASTE",
    "drainage": "DRAIN",
    "water": "WATER",
    "public-transport": "TRANSIT",
    "ev-charging": "EV",
}

# Words accepted for the status field (case/spacing/underscore tolerant).
STATUS_ALIASES = {
    "accepted": "Accepted",
    "accept": "Accepted",
    "in progress": "In Progress",
    "inprogress": "In Progress",
    "started": "In Progress",
    "working": "In Progress",
    "completed": "Completed",
    "complete": "Completed",
    "done": "Completed",
}


def now():
    return datetime.now(timezone.utc).isoformat()


def find_incident(incident_id):
    report = get_incident(incident_id)

    if report is not None:
        return report

    raise HTTPException(
        status_code=404,
        detail="Incident not found. Create a new report and use its returned incident ID.",
    )


class Assignment(BaseModel):
    incident_id: str
    field_team_code: str


class WorkUpdate(BaseModel):
    # FIX: this model used to reject (HTTP 422) any progress outside
    # 0-100, any decimal progress, or a note over 1000 characters.
    # Now the values are accepted and cleaned up instead.
    status: str
    progress: Optional[float] = 0
    note: Optional[str] = ""


@router.get("/")
@router.get("", include_in_schema=False)
def list_teams():
    return {
        "success": True,
        "field_teams": list(FIELD_TEAMS.values()),
    }


@router.post("/assign")
def assign_team(data: Assignment):
    incident = find_incident(data.incident_id.strip())
    team = FIELD_TEAMS.get(data.field_team_code.strip().upper())

    if not team:
        raise HTTPException(
            status_code=404,
            detail="Field team not found.",
        )

    routing = incident.get("routing") or {}

    incident_department_code = str(
        incident.get("department_code")
        or routing.get("department_code")
        or ""
    ).strip().upper()

    if not incident_department_code:
        category = incident.get("category", "")

        if isinstance(category, dict):
            category = category.get("category", "")

        category = str(category).strip().lower()
        incident_department_code = CATEGORY_CODES.get(category, "GENERAL")

    if incident_department_code != team["department_code"]:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "The selected team does not match the incident department.",
                "incident_department_code": incident_department_code,
                "team_department_code": team["department_code"],
                "hint": "Create a correctly routed report or choose a team for its department.",
            },
        )

    # A finished job must go through the citizen-dispute review
    # (Reopen) before it can be given to a team again.
    if str(incident.get("work_status", "")).lower() == "completed":
        raise HTTPException(
            status_code=409,
            detail="This incident is already completed and cannot be reassigned.",
        )

    incident.update({
        "department": team["department"],
        "department_code": team["department_code"],
        "field_team_code": team["code"],
        "field_team_name": team["name"],
        "assignment_status": "Assigned",
        "work_status": "Assigned",
        "status": "Assigned",
        "assigned_at": now(),
        "progress": 0,
    })

    incident.setdefault("work_updates", []).append({
        "status": "Assigned",
        "progress": 0,
        "note": f"Job assigned to {team['name']}.",
        "timestamp": now(),
    })

    save_incident(incident)

    return {
        "success": True,
        "message": "Field team assigned successfully.",
        "incident": incident,
    }


@router.get("/{team_code}/dashboard")
def team_dashboard(team_code: str):
    team = FIELD_TEAMS.get(team_code.strip().upper())

    if not team:
        raise HTTPException(status_code=404, detail="Field team not found.")

    jobs = list(
        reports_col.find({"field_team_code": team["code"]}, NO_ID).sort("created_at", 1)
    )

    return {
        "success": True,
        "team": team,
        "statistics": {
            "total_jobs": len(jobs),
            "assigned_jobs": sum(
                job.get("work_status") == "Assigned" for job in jobs
            ),
            "accepted_jobs": sum(
                job.get("work_status") == "Accepted" for job in jobs
            ),
            "active_jobs": sum(
                job.get("work_status") == "In Progress" for job in jobs
            ),
            "completed_jobs": sum(
                job.get("work_status") == "Completed" for job in jobs
            ),
            "reopened_jobs": sum(
                job.get("work_status") == "Reopened" for job in jobs
            ),
        },
        "jobs": jobs,
    }


@router.patch("/jobs/{incident_id}/status")
def update_job(incident_id: str, data: WorkUpdate):
    incident = find_incident(incident_id)

    if not incident.get("field_team_code"):
        raise HTTPException(
            status_code=400,
            detail="Assign a field team before updating work status.",
        )

    requested = (
        data.status.strip().lower().replace("_", " ").replace("-", " ")
    )
    status = STATUS_ALIASES.get(requested)

    if not status:
        raise HTTPException(
            status_code=400,
            detail="Status must be Accepted, In Progress, or Completed.",
        )

    if str(incident.get("work_status", "")).lower() == "completed":
        raise HTTPException(
            status_code=409,
            detail=(
                "This job is already completed. A citizen dispute must be "
                "reopened by the department before more work can be logged."
            ),
        )

    try:
        requested_progress = int(round(float(data.progress or 0)))
    except (TypeError, ValueError):
        requested_progress = 0

    requested_progress = max(0, min(100, requested_progress))
    note = (data.note or "").strip()[:1000]

    if status == "Accepted":
        progress = 0
        incident["accepted_at"] = now()
    elif status == "In Progress":
        progress = min(requested_progress, 99)
        incident["started_at"] = incident.get("started_at") or now()
    else:
        progress = 100
        incident["completed_at"] = now()

    incident["work_status"] = status
    incident["assignment_status"] = (
        "Completed" if status == "Completed"
        else "Working" if status == "In Progress"
        else "Accepted"
    )
    incident["status"] = (
        "Work Completed" if status == "Completed"
        else "In Progress" if status == "In Progress"
        else "Assigned"
    )
    incident["progress"] = progress

    incident.setdefault("work_updates", []).append({
        "status": status,
        "progress": progress,
        "note": note or f"Field team updated job to {status}.",
        "timestamp": now(),
    })

    save_incident(incident)

    return {
        "success": True,
        "message": f"Work status updated to {status}.",
        "incident": incident,
    }
