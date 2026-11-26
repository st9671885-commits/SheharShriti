# SheharShriti

**AI-powered civic intelligence and public infrastructure accountability platform.**

SheharShriti lets citizens report civic problems (potholes, garbage, water leaks, broken street lights and more). The platform analyses each report, routes it to the right city department, tracks the repair through a field team, verifies the work with photo evidence, and gives citizens a way to dispute work that was not done properly. A central oversight dashboard shows every incident, alert and dispute in one place.

---

## Features

- **Citizen reporting** - submit an issue with category, title, description, location and severity.
- **Incident intelligence** - classifies the category with whole-word keyword scoring, raises severity for danger words (accident, hazard, blocked...), and detects related existing reports using text, location and category similarity.
- **Automatic department routing** - every report goes to one of 8 departments: Roads, Waste, Water, Electrical & Street Lighting, Drainage, Public Transport, EV & Mobility, General Services.
- **Department dashboard** - statistics, incident list and a field-team assignment control.
- **Field team workflow** - Accept Job, Start Work, Complete Work, with a progress history.
- **Evidence verification** - field teams upload photo proof, and officers verify or reject it.
- **Citizen feedback and disputes** - citizens rate completed work and can dispute it. Officers review the dispute and can reopen the job.
- **Oversight dashboard** - city-wide counts, alerts, pending disputes and oversight actions such as requesting an inspection.
- **MongoDB storage** - data survives restarts and can be inspected in MongoDB Compass.

---

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, Uvicorn, Pydantic |
| Database | MongoDB (PyMongo) |
| Frontend | React, Vite |
| Tools | MongoDB Compass, Swagger UI (built into FastAPI) |

---

## Project structure

```
SHEHARSHRITI/
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI app, CORS, startup
│   │   ├── database.py                # MongoDB connection and helpers
│   │   ├── routes/
│   │   │   ├── reports.py             # citizen reports
│   │   │   ├── departments.py         # department dashboard
│   │   │   ├── field_teams.py         # assignment and work updates
│   │   │   ├── evidence.py            # photo evidence and verification
│   │   │   ├── feedback.py            # citizen feedback and disputes
│   │   │   └── oversight.py           # city-wide oversight
│   │   └── services/
│   │       ├── incident_intelligence.py   # classification, severity, related reports
│   │       └── routing.py                 # department routing rules
│   ├── uploads/                       # evidence photos (not committed)
│   ├── requirements.txt
│   ├── reset_db.py                    # clears all data in MongoDB
│   └── test_api.py                    # checks every endpoint on a running server
├── frontend/                          # React + Vite application
├── docs/
├── scripts/
└── storage/
```

---

## Getting started

### Prerequisites

- Python 3.10 or newer
- Node.js 18 or newer
- MongoDB Community Server (running on the default port) and, optionally, MongoDB Compass

### 1. Start MongoDB

Make sure MongoDB is running. In MongoDB Compass, connecting to `mongodb://localhost:27017` should succeed. The database `sheharshriti` and its collections are created automatically when the backend starts.

### 2. Run the backend

```powershell
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The terminal should print `MongoDB connected`. The API runs at `http://127.0.0.1:8000` and the interactive documentation is at `http://127.0.0.1:8000/docs`.

Run `uvicorn` from the `backend` folder, otherwise Python cannot find the `app` package.

### 3. Run the frontend

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the address that Vite prints, usually `http://localhost:5173`.

### Configuration

| Setting | Default | Purpose |
|---|---|---|
| `MONGODB_URI` | `mongodb://localhost:27017` | MongoDB connection string (for example a MongoDB Atlas URI) |
| `MONGODB_DB` | `sheharshriti` | Database name |
| `VITE_API_URL` | `http://127.0.0.1:8000` | Backend address used by the frontend |

Set a backend variable in PowerShell before starting the server:

```powershell
$env:MONGODB_URI = "mongodb://localhost:27017"
```

Never commit passwords or connection strings with credentials to the repository.

---

## Using the application

| Page | Address | Purpose |
|---|---|---|
| Citizen dashboard | `/citizen` | View submitted reports |
| Report an issue | `/citizen/report` | Submit a new report |
| Department dashboard | `/department` | Review incidents and assign a field team |
| Field team dashboard | `/field-team` | Accept, start and complete jobs |
| Oversight dashboard | `/oversight` | City-wide statistics, alerts and disputes |

Typical flow: a citizen reports an issue, the department assigns a field team, the team completes the work and uploads evidence, an officer verifies it, and the citizen confirms or disputes the result.

---

## API overview

Full interactive documentation is available at `/docs` while the backend runs.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Server and database status |
| POST | `/api/reports/` | Submit a report (analysed and routed automatically) |
| GET | `/api/reports/` | List all reports |
| GET | `/api/reports/{incident_id}` | Get one incident |
| GET | `/api/departments/{code}/dashboard` | Department statistics and incidents |
| GET | `/api/field-teams/` | List field teams |
| POST | `/api/field-teams/assign` | Assign a team to an incident |
| GET | `/api/field-teams/{team_code}/dashboard` | A team's jobs and statistics |
| PATCH | `/api/field-teams/jobs/{incident_id}/status` | Update job status and progress |
| POST | `/api/evidence/{incident_id}/upload` | Upload photo evidence |
| GET | `/api/evidence/{incident_id}` | List evidence for an incident |
| PATCH | `/api/evidence/{incident_id}/{evidence_id}/verify` | Verify or reject evidence |
| POST | `/api/feedback/{incident_id}` | Submit citizen feedback or a dispute |
| GET | `/api/feedback/{incident_id}` | List feedback for an incident |
| PATCH | `/api/feedback/{incident_id}/{feedback_id}/review` | Reopen or dismiss a dispute |
| GET | `/api/oversight/dashboard` | City-wide statistics and alerts |
| GET | `/api/oversight/incidents` | Filterable incident list |
| GET | `/api/oversight/incidents/{incident_id}` | Full incident detail |
| POST | `/api/oversight/incidents/{incident_id}/actions` | Record an oversight action |

Department codes: `ROAD`, `WASTE`, `WATER`, `ELEC`, `DRAIN`, `TRANSIT`, `EV`, `GENERAL`.

---

## Testing and demo preparation

With the backend running, check every endpoint:

```powershell
cd backend
python test_api.py
```

The script prints PASS or FAIL for each endpoint and adds one test incident to the database.

Clear all stored data before a demo so the next report becomes `SHR-2026-000001`:

```powershell
cd backend
python reset_db.py
```

The script asks you to type `YES` before it deletes anything.

---

## Notes

- Evidence photos are saved in `backend/uploads/` and are excluded from Git.
- Incident IDs come from a counter stored in MongoDB.
- The citizen feedback and evidence upload features are available through the API (`/docs`); the React pages currently cover reporting, department, field team and oversight views.

---

## Future improvements

- React screens for evidence upload and citizen feedback
- User login and role-based access
- Map view of incidents
- Notifications for status changes
- Deployment to a cloud host with MongoDB Atlas
