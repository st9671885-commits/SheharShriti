"""
SHEHARSHRITI live API check.

Run this AFTER the backend is started. Data is now stored in MongoDB and
survives restarts, so each run adds one more test incident. To start from
an empty database (next report = SHR-2026-000001) run `python reset_db.py`:

    cd backend
    python test_api.py

It uses only Python's built-in libraries - nothing to install.
"""
import json
import sys
import urllib.error
import urllib.request
import uuid

BASE = "http://127.0.0.1:8000"
results = []


def call(method, path, body=None, expect=200):
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(
        BASE + path, data=data, method=method,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            status, text = response.status, response.read().decode()
    except urllib.error.HTTPError as error:
        status, text = error.code, error.read().decode()
    except Exception as error:
        status, text = 0, str(error)
    try:
        payload = json.loads(text)
    except Exception:
        payload = text
    ok = status == expect
    results.append(ok)
    print(("PASS" if ok else "FAIL"), f"{method:6} {path}  -> {status} (expected {expect})")
    if not ok:
        print("       ", str(payload)[:300])
    return payload


def upload_evidence(incident_id, team_code):
    boundary = uuid.uuid4().hex
    png = bytes.fromhex(
        "89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c489"
        "0000000d49444154789c6360000002000001e221bc330000000049454e44ae426082"
    )
    parts = []
    for name, value in [("evidence_type", "after"), ("field_team_code", team_code), ("note", "test photo")]:
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
        )
    parts.append(
        (f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="proof.png"\r\n'
         "Content-Type: image/png\r\n\r\n").encode() + png + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode())
    request = urllib.request.Request(
        f"{BASE}/api/evidence/{incident_id}/upload", data=b"".join(parts), method="POST",
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            status, text = response.status, response.read().decode()
    except urllib.error.HTTPError as error:
        status, text = error.code, error.read().decode()
    ok = status == 200
    results.append(ok)
    print(("PASS" if ok else "FAIL"), f"POST   /api/evidence/{incident_id}/upload  -> {status}")
    if not ok:
        print("       ", text[:300])
    return json.loads(text) if ok else {}


print("=== SHEHARSHRITI API CHECK ===\n")
call("GET", "/")
call("GET", "/api/health")
call("GET", "/api/field-teams/")

report = call("POST", "/api/reports/", {
    "category": "road", "title": "Large pothole on main road",
    "description": "Dangerous pothole causing accidents near the school gate",
    "location": "Sector 14 Main Road", "severity": "Medium",
})
incident = report.get("incident", {}) if isinstance(report, dict) else {}
incident_id = incident.get("incident_id", "")
if not incident_id:
    print("\nCould not create the test report - stopping.")
    sys.exit(1)

print(f"\n   category={incident.get('category')!r} severity={incident.get('severity')!r} "
      f"department={incident.get('department_code')!r}")
if not isinstance(incident.get("category"), str):
    print("   !! category is not plain text - backend files were not replaced correctly")

call("GET", "/api/reports/")
call("GET", f"/api/reports/{incident_id}")
call("GET", f"/api/reports/DOES-NOT-EXIST", expect=404)
call("GET", "/api/departments/ROAD/dashboard")

call("POST", "/api/field-teams/assign", {"incident_id": incident_id, "field_team_code": "WATER-TEAM-01"}, expect=400)
call("POST", "/api/field-teams/assign", {"incident_id": incident_id, "field_team_code": "ROAD-TEAM-01"})
call("GET", "/api/field-teams/ROAD-TEAM-01/dashboard")

call("PATCH", f"/api/field-teams/jobs/{incident_id}/status", {"status": "Accepted", "progress": 0, "note": "On our way"})
call("PATCH", f"/api/field-teams/jobs/{incident_id}/status", {"status": "In Progress", "progress": 40, "note": "Repair started"})
call("PATCH", f"/api/field-teams/jobs/{incident_id}/status", {"status": "bad value"}, expect=400)
call("PATCH", f"/api/field-teams/jobs/{incident_id}/status", {"progress": 10}, expect=422)

call("POST", f"/api/feedback/{incident_id}", {"outcome": "Disputed", "rating": 2, "comment": "Not fixed properly", "reporter_reference": "Citizen-1"}, expect=409)

evidence = upload_evidence(incident_id, "ROAD-TEAM-01")
evidence_id = evidence.get("evidence", {}).get("evidence_id", "")
call("GET", f"/api/evidence/{incident_id}")
if evidence_id:
    call("PATCH", f"/api/evidence/{incident_id}/{evidence_id}/verify",
         {"decision": "Verified", "reviewer": "Officer Rao", "note": "Photo matches the site"})

call("PATCH", f"/api/field-teams/jobs/{incident_id}/status", {"status": "Completed", "progress": 100, "note": "Pothole filled"})

fb = call("POST", f"/api/feedback/{incident_id}", {"outcome": "Disputed", "rating": 2, "comment": "Still uneven", "reporter_reference": "Citizen-1"})
feedback_id = fb.get("feedback", {}).get("feedback_id", "") if isinstance(fb, dict) else ""
if isinstance(fb, dict) and fb.get("feedback", {}).get("status") != "Awaiting Department Review":
    results.append(False)
    print("FAIL   dispute status should be 'Awaiting Department Review'")
call("POST", f"/api/feedback/{incident_id}", {"outcome": "Disputed", "rating": 2, "comment": "Again", "reporter_reference": "Citizen-1"}, expect=409)
call("GET", f"/api/feedback/{incident_id}")

call("GET", "/api/oversight/dashboard")
call("GET", "/api/oversight/incidents?alerts_only=true")
call("GET", f"/api/oversight/incidents/{incident_id}")
call("POST", f"/api/oversight/incidents/{incident_id}/actions",
     {"action_type": "Request Inspection", "actor": "Central Officer", "note": "Please inspect the repair"})

if feedback_id:
    call("PATCH", f"/api/feedback/{incident_id}/{feedback_id}/review",
         {"decision": "Reopen", "reviewer": "Officer Rao", "note": "Needs rework"})

call("GET", "/api/departments/ROAD/dashboard")

passed = sum(results)
print(f"\n=== {passed}/{len(results)} checks passed ===")
sys.exit(0 if passed == len(results) else 1)
