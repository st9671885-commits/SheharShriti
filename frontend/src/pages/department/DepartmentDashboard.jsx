import { useCallback, useEffect, useState } from "react";

const API = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";
const API_BASE = `${API}/api/departments`;

const DEPARTMENTS = [
  { code: "ROAD", name: "Roads & Infrastructure Department" },
  { code: "WASTE", name: "Waste Management Department" },
  { code: "WATER", name: "Water Supply Department" },
  { code: "ELEC", name: "Electrical & Street Lighting Department" },
  { code: "DRAIN", name: "Drainage & Sewerage Department" },
  { code: "TRANSIT", name: "Public Transport Department" },
  { code: "EV", name: "EV & Urban Mobility Infrastructure Department" },
  { code: "GENERAL", name: "Civic Infrastructure & General Services Department" },
];

function asText(value, keys = []) {
  if (value === null || value === undefined || value === "") return "—";
  if (typeof value === "object") {
    for (const key of keys) {
      if (value[key] !== undefined && value[key] !== null) return asText(value[key], keys);
    }
    return "—";
  }
  return String(value);
}

// Reads FastAPI errors in any of their shapes and returns readable text.
async function readError(response, fallback) {
  try {
    const result = await response.json();
    if (typeof result.detail === "string") return result.detail;
    if (result.detail?.message) return result.detail.message;
    if (Array.isArray(result.detail)) return result.detail.map((item) => item.msg).join("; ");
  } catch {
    /* response was not JSON */
  }
  return fallback;
}

function DepartmentDashboard() {
  const [departmentCode, setDepartmentCode] = useState("ROAD");
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [teams, setTeams] = useState([]);
  const [chosenTeams, setChosenTeams] = useState({});
  const [assigningId, setAssigningId] = useState("");
  const [message, setMessage] = useState("");

  const selectedDepartment = DEPARTMENTS.find((item) => item.code === departmentCode) || DEPARTMENTS[0];

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const response = await fetch(`${API_BASE}/${encodeURIComponent(departmentCode)}/dashboard`);
      if (!response.ok) throw new Error(`Server returned ${response.status}`);
      const data = await response.json();
      setDashboard(data);
    } catch (err) {
      console.error("Department dashboard loading failed:", err);
      setDashboard(null);
      setError("Unable to load this department's dashboard. Check that the backend is running, then try Refresh.");
    } finally {
      setLoading(false);
    }
  }, [departmentCode]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  // Load the field-team list once, for the assignment drop-down.
  useEffect(() => {
    let cancelled = false;
    async function loadTeams() {
      try {
        const response = await fetch(`${API}/api/field-teams/`);
        if (!response.ok) return;
        const data = await response.json();
        if (!cancelled) setTeams(Array.isArray(data.field_teams) ? data.field_teams : []);
      } catch {
        /* the dashboard still works without the team list */
      }
    }
    loadTeams();
    return () => { cancelled = true; };
  }, []);

  async function assignTeam(incidentId, teamCode) {
    setAssigningId(incidentId);
    setMessage("");
    setError("");
    try {
      const response = await fetch(`${API}/api/field-teams/assign`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ incident_id: incidentId, field_team_code: teamCode }),
      });
      if (!response.ok) throw new Error(await readError(response, "Could not assign the field team."));
      setMessage(`${incidentId} assigned to ${teamCode}.`);
      await loadDashboard();
    } catch (err) {
      setError(err.message || "Could not assign the field team.");
    } finally {
      setAssigningId("");
    }
  }

  const stats = dashboard?.statistics || {};
  const incidents = Array.isArray(dashboard?.incidents) ? dashboard.incidents : [];
  const departmentTeams = teams.filter((team) => team.department_code === departmentCode);

  return (
    <main className="department-dashboard-page">
      <header className="department-dashboard-header">
        <div>
          <p className="dashboard-label">SHEHARSHRITI CIVICOS</p>
          <h1>Department Dashboard</h1>
          <p>{selectedDepartment.name}</p>
        </div>
        <label className="department-switcher-label">
          <span className="sr-only">Select department</span>
          <select
            className="department-code-badge department-selector"
            value={departmentCode}
            onChange={(event) => setDepartmentCode(event.target.value)}
            aria-label="Select department"
          >
            {DEPARTMENTS.map((department) => (
              <option key={department.code} value={department.code}>
                {department.code}
              </option>
            ))}
          </select>
        </label>
      </header>

      {error && (
        <div role="alert" className="department-error">
          <p>{error}</p>
          <button type="button" className="department-action-button" onClick={loadDashboard}>Try Again</button>
        </div>
      )}

      {message && (
        <div role="status" className="department-error" style={{ borderColor: "#0a9f70" }}>
          <p>{message}</p>
        </div>
      )}

      <section className="department-stat-grid" aria-label="Department statistics">
        {[
          ["Total Incidents", stats.total_incidents],
          ["High Priority", stats.high_priority],
          ["New Reports", stats.new_incidents],
          ["Active", stats.active_incidents],
          ["Resolved", stats.resolved_incidents],
        ].map(([label, value]) => (
          <div className="department-stat-card" key={label}>
            <span>{label}</span>
            <strong>{loading ? "…" : (value ?? 0)}</strong>
          </div>
        ))}
      </section>

      <section className="department-incidents-section">
        <div className="section-heading">
          <div>
            <h2>Assigned Incidents</h2>
            <p>Incidents routed to {selectedDepartment.name}</p>
          </div>
          <button type="button" className="department-action-button" onClick={loadDashboard} disabled={loading}>
            {loading ? "Loading…" : "↻ Refresh"}
          </button>
        </div>

        {loading ? (
          <div className="empty-incidents"><p>Loading department incidents…</p></div>
        ) : !error && incidents.length === 0 ? (
          <div className="empty-incidents">
            <h3>No incidents assigned</h3>
            <p>New incidents routed to this department will appear here.</p>
          </div>
        ) : (
          <div className="incident-list">
            {incidents.map((incident, index) => {
              const severity = asText(incident.severity, ["level", "severity", "label", "name", "value"]).toLowerCase();
              const routing = incident.routing || incident.ai_analysis || {};
              const incidentId = incident.incident_id;
              const workStatus = String(incident.work_status || incident.status || "").toLowerCase();
              const canAssign = !incident.field_team_code || workStatus === "reopened";
              const selectedTeam = chosenTeams[incidentId] || departmentTeams[0]?.code || "";

              return (
                <article className="department-incident-card" key={incidentId || index}>
                  <div className="incident-card-top">
                    <div>
                      <span className="incident-id">{asText(incidentId)}</span>
                      <h3>{asText(incident.title, ["title", "name", "value"])}</h3>
                    </div>
                    <span className={`severity-badge ${severity}`}>{severity === "—" ? "Unspecified" : severity}</span>
                  </div>
                  <p className="incident-description">{asText(incident.description, ["description", "text", "value"])}</p>
                  <div className="incident-meta">
                    <span>📍 {asText(incident.location, ["address", "name", "value"])}</span>
                    <span>🏷️ Category: {asText(incident.category, ["category", "name", "value"])}</span>
                    <span>📌 Status: {asText(incident.status, ["status", "label", "name", "value"])}</span>
                  </div>
                  <div className="incident-routing">
                    <strong>AI Routing</strong>
                    <span>{asText(routing.reason, ["reason", "message", "value"]) === "—" ? "Routing information available" : asText(routing.reason, ["reason", "message", "value"])}</span>
                  </div>

                  <div className="incident-routing" style={{ marginTop: 12 }}>
                    <strong>Field Team</strong>
                    {incident.field_team_code && !canAssign && (
                      <span>Assigned to {incident.field_team_name} ({incident.field_team_code})</span>
                    )}
                    {canAssign && departmentTeams.length === 0 && (
                      <span>No field team is registered for this department.</span>
                    )}
                    {canAssign && departmentTeams.length > 0 && (
                      <span style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
                        <select
                          className="department-code-badge department-selector"
                          value={selectedTeam}
                          onChange={(event) => setChosenTeams((previous) => ({ ...previous, [incidentId]: event.target.value }))}
                          aria-label={`Field team for ${incidentId}`}
                        >
                          {departmentTeams.map((team) => (
                            <option key={team.code} value={team.code}>{team.name}</option>
                          ))}
                        </select>
                        <button
                          type="button"
                          className="department-action-button"
                          disabled={assigningId === incidentId || !selectedTeam}
                          onClick={() => assignTeam(incidentId, selectedTeam)}
                        >
                          {assigningId === incidentId ? "Assigning…" : workStatus === "reopened" ? "Reassign Team" : "Assign Team"}
                        </button>
                      </span>
                    )}
                  </div>
                </article>
              );
            })}
          </div>
        )}
      </section>
    </main>
  );
}

export default DepartmentDashboard;
