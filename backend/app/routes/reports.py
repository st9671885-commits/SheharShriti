from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.database import (
    NO_ID,
    get_all_incidents,
    get_incident,
    insert_doc,
    next_sequence,
    reports_col,
)
from app.services.incident_intelligence import analyze_report
from app.services.routing import route_incident


router = APIRouter(
    prefix="/api/reports",
    tags=["Citizen Reports"]
)


# ---------------------------------------------------------
# Request model
# ---------------------------------------------------------

class ReportCreate(BaseModel):

    category: str = Field(..., min_length=2, max_length=100)

    title: str = Field(..., min_length=3, max_length=200)

    description: str = Field(..., min_length=5, max_length=3000)

    location: str = Field(..., min_length=2, max_length=300)

    severity: str = Field(default="Medium")


# ---------------------------------------------------------
# Create report
# ---------------------------------------------------------
# Both "/api/reports" and "/api/reports/" work.

@router.post("/")
@router.post("", include_in_schema=False)
def create_report(report: ReportCreate):

    incident_number = next_sequence("incident")
    incident_id = f"SHR-2026-{incident_number:06d}"

    new_report = {
        "incident_id": incident_id,
        "category": report.category.strip(),
        "title": report.title.strip(),
        "description": report.description.strip(),
        "location": report.location.strip(),
        "severity": report.severity,
        "status": "Reported",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }

    # -----------------------------------------------------
    # Incident Intelligence (compares with the 500 newest reports)
    # -----------------------------------------------------

    recent_reports = list(
        reports_col.find({}, NO_ID).sort("created_at", -1).limit(500)
    )

    ai_result = analyze_report(
        report=new_report,
        existing_reports=recent_reports
    )

    new_report["category"] = ai_result["category_name"]
    new_report["severity"] = ai_result["severity_name"]

    new_report["ai_status"] = "Analysis Complete"
    new_report["ai_analysis"] = ai_result

    # -----------------------------------------------------
    # Department Routing
    # -----------------------------------------------------

    routing_result = route_incident(new_report)

    new_report["routing"] = routing_result
    new_report["department"] = routing_result["department"]
    new_report["department_code"] = routing_result["department_code"]
    new_report["routing_status"] = routing_result["routing_status"]

    insert_doc(reports_col, new_report)

    return {
        "success": True,
        "message": "Report submitted, analyzed and routed successfully.",
        "incident": new_report
    }


# ---------------------------------------------------------
# Get all reports
# ---------------------------------------------------------

@router.get("/")
@router.get("", include_in_schema=False)
def get_reports():

    reports = get_all_incidents()

    return {
        "success": True,
        "count": len(reports),
        "reports": reports
    }


# ---------------------------------------------------------
# Get single incident
# ---------------------------------------------------------

@router.get("/{incident_id}")
def get_report(incident_id: str):

    report = get_incident(incident_id)

    if report is None:
        raise HTTPException(
            status_code=404,
            detail="Incident not found"
        )

    return {
        "success": True,
        "incident": report
    }
