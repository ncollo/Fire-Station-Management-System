# FlameGuard Systems — FSMS Shared REST API Contract

**Base URL:** `http://localhost:5000/api`  
**Content-Type:** `application/json`

This document defines the shared JSON schemas, error conventions, and HTTP endpoints connecting **Subgroup A (US1 — Emergency Incident Dispatch)** and **Subgroup B (US2 — Firefighter Roster)** on top of `models.py` and `store.py`.

---

## 1. Shared Conventions & Data Models

### Error Response Format
Error responses (`400`, `404`, `409`) return a JSON object containing `"error"` (and US1 endpoints also include `"message"` with the same string for UI display compatibility):

```json
{
  "error": "Human-readable explanation of the error.",
  "message": "Human-readable explanation of the error."
}
```

### Enums (`models.py`)
- `FirefighterStatus`: `"available"` | `"on-call"` | `"deployed"`
- `IncidentSeverity`: `"low"` | `"medium"` | `"high"` | `"critical"`
- `IncidentStatus`: `"open"` | `"dispatched"` | `"resolved"`

### `Firefighter` Schema (`store.py` / `models.py`)
```json
{
  "id": "FF-001",
  "name": "Capt. David Mwangi",
  "rank": "Captain",
  "station": "Central Fire Station",
  "location": "Central Fire Station",
  "shift": "Day",
  "status": "available",
  "assigned_incident_id": null
}
```

### `Incident` Schema (`models.py` / US1 Responses)
```json
{
  "id": "INC-A1B2C3D4",
  "location": "14 Riverside Drive, Nairobi",
  "incident_type": "fire",
  "severity": "high",
  "status": "dispatched",
  "details": "Smoke reported on second floor",
  "assigned_crew_ids": ["FF-004", "FF-001"],
  "recommended_crew": "FF. Amina Hassan (FF-004), Capt. David Mwangi (FF-001)",
  "assigned_crew": "FF. Amina Hassan (FF-004), Capt. David Mwangi (FF-001)",
  "assigned_station": "Westlands Station, Central Fire Station",
  "deployment_status": "dispatched",
  "assigned_crew_details": [
    {
      "id": "FF-004",
      "name": "FF. Amina Hassan",
      "rank": "Firefighter",
      "station": "Westlands Station",
      "location": "Westlands Station",
      "shift": "Night",
      "status": "deployed",
      "assigned_incident_id": "INC-A1B2C3D4"
    }
  ],
  "created_at": "2026-12-01T11:30:00+00:00",
  "dispatched_at": "2026-12-01T11:30:00.001200+00:00",
  "dispatch_duration_seconds": 0.0012
}
```

### Flask Blueprint Integration (`app.py`)
- Subgroup A registers `incidents_bp` (`url_prefix="/api/incidents"`) from `routes/incidents.py`.
- Subgroup B registers `roster_bp` (`url_prefix="/api/roster"`) from `routes/roster.py`.
- Both blueprints operate on the shared in-memory data store in `store.py` so dispatching an incident immediately updates firefighter status (`deployed`) and `assigned_incident_id` in `/api/roster`.

---

## 2. Subgroup A (US1 — Emergency Incident Dispatch)

### `POST /api/incidents`
Log a new emergency call, select the nearest non-deployed crew from `store.py`, transition assigned crew members to `"deployed"` (setting `assigned_incident_id`), record `dispatched_at`, and compute `dispatch_duration_seconds` against the 60-second SLA.

- **Request Body (`application/json`)**
  ```json
  {
    "location": "14 Riverside Drive, Nairobi",
    "incident_type": "fire",
    "severity": "high",
    "details": "Optional caller notes"
  }
  ```
  - `location` (`string`, required, non-empty)
  - `incident_type` (`string`, required, non-empty)
  - `severity` (`string`, required: `"low"`, `"medium"`, `"high"`, or `"critical"`)
  - `details` (`string`, optional)

- **Responses**
  - `201 Created`: Returns the created `Incident` JSON object (including `assigned_crew_ids`, `assigned_crew`, `assigned_station`, and `dispatch_duration_seconds`).
  - `400 Bad Request`: Missing/empty required fields, invalid JSON object, or unsupported `severity` value.
  - `409 Conflict`: All firefighters in `store.py` currently have status `"deployed"`.

### `GET /api/incidents`
Return all logged incidents.

- **Responses**
  - `200 OK`: JSON array of `Incident` objects (`[]` when none are logged).

### `GET /api/incidents/<incident_id>`
Retrieve a single incident by its ID.

- **Responses**
  - `200 OK`: Returns the matching `Incident` JSON object.
  - `404 Not Found`: Returned when `incident_id` does not exist.

---

## 3. Subgroup B (US2 — Firefighter Roster)

### `GET /api/roster`
List firefighters from `store.py`, with optional case-insensitive query filters.

- **Query Parameters (all optional)**
  - `station`: Filter by station name (e.g., `Central Fire Station`).
  - `shift`: Filter by shift (`Day`, `Night`).
  - `status`: Filter by `FirefighterStatus` (`available`, `on-call`, `deployed`).

- **Example Request**
  `GET /api/roster?station=Central%20Fire%20Station&shift=Day&status=available`

- **Responses**
  - `200 OK`:
    ```json
    {
      "count": 1,
      "roster": [
        {
          "id": "FF-001",
          "name": "Capt. David Mwangi",
          "rank": "Captain",
          "station": "Central Fire Station",
          "location": "Central Fire Station",
          "shift": "Day",
          "status": "available",
          "assigned_incident_id": null
        }
      ]
    }
    ```
  - `400 Bad Request`: Returned when `?status=` is supplied with a value outside `available`, `on-call`, `deployed`.

### `PATCH /api/roster/<firefighter_id>/status`
Update a firefighter's live operational status while preventing double-deployment of already deployed personnel.

- **Request Body (`application/json`)**
  ```json
  {
    "status": "available",
    "incident_id": null
  }
  ```
  - `status` (`string`, required: `"available"`, `"on-call"`, or `"deployed"`)
  - `incident_id` (`string | null`, optional; recorded when setting status to `"deployed"`)

- **Responses**
  - `200 OK`:
    ```json
    {
      "message": "Firefighter status updated successfully.",
      "firefighter": {
        "id": "FF-002",
        "name": "Lt. Grace Wanjiku",
        "rank": "Lieutenant",
        "station": "Central Fire Station",
        "location": "Central Fire Station",
        "shift": "Day",
        "status": "available",
        "assigned_incident_id": null
      }
    }
    ```
  - `400 Bad Request`: Missing or invalid `status` value.
  - `404 Not Found`: Returned when `firefighter_id` does not exist.
  - `409 Conflict`: Returned when attempting to set an already `"deployed"` firefighter to `"deployed"` (double-deployment prevention).
