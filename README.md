# FlameGuard Systems — Fire Station Management System (FSMS)

**Course:** SWE4040A — Software Construction and Development (Fall 2026)  
**Institution:** United States International University – Africa (USIU-Africa)  
**Team:** FlameGuard Systems

A modular Python/Flask web application implementing **Emergency Incident Dispatch (US1)** and **Real-Time Firefighter Roster Management (US2)** over a shared in-memory data store, verified with unit, integration, and **Hill-Climbing SBSE (Search-Based Software Engineering)** regression tests.

---

## Architecture & Modules

- **Shared Foundation:**
  - `models.py` — Shared enums (`FirefighterStatus`, `IncidentSeverity`, `IncidentStatus`) and dataclasses (`Firefighter`, `Incident` with `dispatch_duration_seconds` 60-second SLA calculation).
  - `store.py` — Shared in-memory store for firefighters and incidents, seeded with 5 responders across `Central Fire Station`, `Industrial Area Station`, and `Westlands Station`.
  - `contract.md` — Shared REST API contract connecting Subgroup A (US1) and Subgroup B (US2).
- **Subgroup A — US1: Emergency Incident Dispatch:**
  - `services/dispatch_service.py` & `routes/incidents.py` — `POST /api/incidents`, `GET /api/incidents`, `GET /api/incidents/<incident_id>` with thread-safe nearest-crew selection, `available`-before-`on-call` prioritization, partial-crew flags, double-deployment prevention, and 60-second SLA telemetry.
  - `templates/dispatch.html`, `static/css/dispatch.css`, `static/js/dispatch.js` — Dispatcher Console UI at `/` and `/dispatch`.
- **Subgroup B — US2: Real-Time Firefighter Roster:**
  - `routes/roster.py` — `GET /api/roster` (with `?station=`, `?shift=`, `?status=` filters) and `PATCH /api/roster/<firefighter_id>/status` (with `409 Conflict` double-deployment prevention).
  - `templates/roster.html` — Live Fire Chief Dashboard UI at `/chief/dashboard/roster`.
- **Verification & SBSE Testing:**
  - `tests/test_app.py` — Frontend route & asset checks (2 tests).
  - `tests/test_dispatch.py` — US1 unit, validation, concurrency, SLA, and US1+US2 integration tests (16 tests).
  - `tests/test_sam_unit_tests.py` — US2 roster API, UI contract alignment, US1 validation, and model/store tests (24 tests).
  - `tests/test_sbse_hill_climbing.py` — Steepest-ascent Hill-Climbing SBSE regression test suite (2 tests).

---

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Run the full test suite (44 tests)
pytest -v

# 3. Start the Flask application
python app.py
```

### Live URLs
- **Dispatcher Console (US1):** `http://127.0.0.1:5000/` or `http://127.0.0.1:5000/dispatch`
- **Fire Chief Roster Dashboard (US2):** `http://127.0.0.1:5000/chief/dashboard/roster`
- **Incidents REST API (US1):** `POST / GET http://127.0.0.1:5000/api/incidents`
- **Roster REST API (US2):** `GET http://127.0.0.1:5000/api/roster`, `PATCH http://127.0.0.1:5000/api/roster/<id>/status`

---

## Team & Governance Artifacts
- **Subgroup A (US1):** Collins Ndung'u (Architecture & Submission Lead), Audry Imbukwa (US1 Frontend & UI Capture), Naomi Sanaipei (US1 QA & Peer Review Lead).
- **Subgroup B (US2):** Jones Kisilu (Subgroup B & Report Lead), Brinner Wainaina (US2 Frontend & SBSE Support), Samuel Njuguna (SBSE & Testing Lead).
- **Governance:** Verbatim AI prompts are archived in `prompts/`; peer-review checklists and the Milestone 5 report draft are in `docs/`.
