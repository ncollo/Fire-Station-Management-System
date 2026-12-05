# Fire Station Management System (FSMS) — Final Project Report

**Course:** SWE4040A — Software Construction and Development (Fall 2026)  
**Institution:** United States International University – Africa (USIU-Africa)  
**Group Name:** FlameGuard Systems  
**Repository:** `https://github.com/ncollo/Fire-Station-Management-System`  
**Submission Package:** `FinalGroupPROJwk13`  
**Date:** 5 December 2026

> **Academic Integrity & Editing Notice:** This file is a structured Milestone 5 report draft grounded in the actual codebase, Git history, peer reviews, and test execution results of the FSMS repository. Before final PDF/DOCX submission, Jones Kisilu and Collins Ndung'u must paraphrase and cite all AI-assisted prose, insert Audry Imbukwa's live browser screenshots, attach the internal non-Turnitin plagiarism check result, and verify final page count (minimum 14 pages formatted).

---

## Section 1: Executive Summary & Project Overview

Emergency fire response operations depend on accurate, sub-minute coordination between incoming emergency calls and available station personnel. Manual dispatch logs and disconnected shift rosters create two operational risks: delayed crew deployment beyond the 60-second service-level target and accidental double-assignment of already deployed firefighters.

FlameGuard Systems designed, constructed, integrated, and verified the **Fire Station Management System (FSMS)** using Python and Flask. Following the approved SWE4040A vertical-subgroup architecture, the six-member team delivered two integrated core modules over a shared data model (`models.py`), shared in-memory data store (`store.py`), and REST API contract (`contract.md`):

- **User Story 1 (US1 — Emergency Incident Dispatch Module, Subgroup A):** Logs emergency calls (`location`, `incident_type`, `severity`, optional `details`), automatically ranks and assigns the nearest available crew, updates deployed firefighter status atomically, enforces double-deployment prevention, and computes `dispatch_duration_seconds` against the 60-second dispatch SLA.
- **User Story 2 (US2 — Real-Time Firefighter Roster Module, Subgroup B):** Provides Fire Chiefs with live visibility into on-duty personnel across stations (`Central Fire Station`, `Industrial Area Station`, `Westlands Station`) and shifts (`Day`, `Night`), supports query filtering (`station`, `shift`, `status`), and enforces live status transitions (`available`, `on-call`, `deployed`) with `409 Conflict` protection against double-assignment.

The integrated system passes **44 automated tests (`0 failed`, executed in `0.75s`)** across frontend asset checks, US1 dispatch unit/concurrency/SLA tests, US2 roster API and UI alignment tests, cross-module US1+US2 integration tests, and a **steepest-ascent Hill-Climbing SBSE regression test suite**.

---

## Section 2: Team Organization, Roles & Governance

FlameGuard Systems adopted a **vertical feature-subgroup strategy** with an intra-subgroup Backend / Frontend / QA split to maximize parallel progress while eliminating cross-team bottlenecks.

| Member | Subgroup & Role | Technical Lane | Primary Deliverables |
|---|---|---|---|
| **Collins Ndung'u** | Subgroup A Lead (Architecture & Submission Lead) | Shared Foundation & US1 Backend | `models.py`, `store.py`, `contract.md`, `services/dispatch_service.py`, `routes/incidents.py`, `app.py`, `README.md`, `tests/test_dispatch.py`, PR integration & final submission |
| **Audry Imbukwa** | Subgroup A (Requirements & UI Documentation Specialist) | US1 Frontend & UI Capture | `templates/dispatch.html`, `static/css/dispatch.css`, `static/js/dispatch.js`, `tests/test_app.py`, `docs/peer-review-checklist.md`, UI screenshots |
| **Naomi Sanaipei** | Subgroup A (Requirements Lead) | US1 QA, Peer Review & E2E Testing | Human peer reviews of US1 frontend (PR #3) and US1 backend (PR #4), defect identification, acceptance verification |
| **Jones Kisilu** | Subgroup B Lead (Planning & Report Lead) | US2 Backend & Report Coordination | `routes/roster.py`, initial `store.py`, `prompts/us2_roster_backend.txt`, final report compilation & internal plagiarism check |
| **Brinner Wainaina** | Subgroup B (Research & SBSE Co-Lead) | US2 Frontend & SBSE Support | `templates/roster.html`, `prompts/us2_roster_frontend.txt`, SBSE & literature alignment subsections |
| **Samuel Njuguna** | Subgroup B (SBSE & Testing Lead) | SBSE Automation & Integration QA | `tests/test_sam_unit_tests.py` (24 US2/US1 tests), SBSE regression test design & execution results |

### Mandatory Group Governance Rules Applied
1. **Two-Member Peer Review & Unit Testing:** Tracked via `docs/peer-review-checklist.md` (Naomi approved US1 frontend on 2 Dec 2026), `docs/us1-backend-peer-review-checklist.md` (Naomi approved with 4 technical comments on 2 Dec 2026; all 4 remediated in commit `e665ea8`; Audry sign-off tracked), and `docs/us2-peer-review-checklist.md`. No fabricated human approvals appear in any checklist.
2. **Verbatim Prompt Archiving:** Prompts archived in `prompts/` (`us1_shared_foundation_and_dispatch_collins.txt`, `us2_roster_backend.txt`, `us2_roster_frontend.txt`).
3. **Author-Tagged GitHub Commits:** Commits tagged with `[Author Name]` (e.g., `[Collins Ndung'u]`, `[Jones Kisilu]`, `[Naomi Sanaipei]`, `[Samuel Njuguna]`).

---

## Section 3: Requirements & Acceptance Criteria (US1 & US2)

### User Story 1 — Emergency Incident Dispatch
> *As a Fire Station Dispatcher, I want to log an emergency call with location, incident type, and severity so that the system immediately recommends and dispatches the nearest available crew within 60 seconds and prevents double-deployment.*

**Locked Acceptance Criteria:**
- **AC1.1 (Validation):** Missing/blank `location`, `incident_type`, or invalid `severity` (outside `low`, `medium`, `high`, `critical`) returns `400 Bad Request` and persists no incident.
- **AC1.2 (Proximity & Availability Ranking):** Excludes all `deployed` personnel, prioritizes `available` ahead of `on-call`, and selects the nearest crew by Nairobi station/district proximity.
- **AC1.3 (Atomic Deployment & Roster Sync):** Marks assigned firefighters `deployed`, records `assigned_incident_id`, and persists the incident with status `dispatched`.
- **AC1.4 (60-Second Dispatch SLA):** Records UTC ISO-8601 `created_at` and `dispatched_at` timestamps and verifies `0 <= dispatch_duration_seconds <= 60`.
- **AC1.5 (Resource Exhaustion):** Returns `409 Conflict` when all firefighters are already `deployed`, without creating orphan incidents.

### User Story 2 — Real-Time Firefighter Roster
> *As a Fire Chief, I want to view live on-duty firefighters, filter by station, shift, and availability status, and update responder statuses in real time while preventing double-deployment.*

**Locked Acceptance Criteria:**
- **AC2.1 (Live Listing & Filtering):** `GET /api/roster` returns `200 OK` with `count` and `roster`, supporting case-insensitive `station`, `shift`, and `status` filters (`400` on invalid `status`).
- **AC2.2 (Status Transitions):** `PATCH /api/roster/<id>/status` validates status (`400`), checks existence (`404`), updates status (`200`), and clears `assigned_incident_id` when released to `available` or `on-call`.
- **AC2.3 (Double-Deployment Prevention):** Attempting to set an already `deployed` firefighter to `deployed` returns `409 Conflict`.
- **AC2.4 (Live Dashboard Integration):** `/chief/dashboard/roster` (`templates/roster.html`) queries `/api/roster` and sends live `PATCH` updates matching backend stations and statuses.

---

## Section 4: System Architecture & Shared Contract Design

### Layered Modular Architecture
```text
app.py (Flask Application Factory)
├── UI Routes:  GET / & /dispatch -> templates/dispatch.html (static/css, static/js)
│               GET /chief/dashboard/roster -> templates/roster.html
├── US1 Blueprint: routes/incidents.py (/api/incidents)
│                  └── services/dispatch_service.py (Validation, Proximity, Thread Lock)
├── US2 Blueprint: routes/roster.py (/api/roster)
└── Shared Layer:  models.py (Enums & Dataclasses) + store.py (Shared In-Memory Store)
```

### Shared Data Model (`models.py`) & Store (`store.py`)
- **Enums:** `FirefighterStatus` (`available`, `on-call`, `deployed`), `IncidentSeverity` (`low`, `medium`, `high`, `critical`), and `IncidentStatus` (`open`, `dispatched`, `resolved`).
- **Seed Data (`store.py`):** Five realistic Nairobi responders across three stations (`Central Fire Station`, `Industrial Area Station`, `Westlands Station`) and two shifts (`Day`, `Night`), with initial statuses covering `available` (`FF-001`, `FF-004`, `FF-005`), `on-call` (`FF-003`), and `deployed` (`FF-002` to `INC-101`).
- **REST API Contract (`contract.md`):** Standardizes base URL (`http://localhost:5000/api`), JSON request/response payloads, error envelopes (`error` and `message`), and HTTP codes (`200`, `201`, `400`, `404`, `409`).

---

## Section 5: Implementation Details

### 5.1 US1 Backend (`services/dispatch_service.py` & `routes/incidents.py`)
- **Validation:** `_require_non_empty_str()` and `_parse_severity()` reject empty, non-string, or unsupported values with `ValidationError` → HTTP `400`.
- **Nairobi Proximity Matching:** `_location_distance()` performs strict station/location matching and 2D sector Euclidean distance calculation across Nairobi zones (`Central Fire Station`, `CBD`, `Industrial Area`, `Westlands`, `Riverside`, `Upper Hill`, `Kilimani`, `Embakasi`, etc.).
- **Crew Sizing & Prioritization:** `CREW_SIZE_BY_SEVERITY` maps `low`/`medium` → 1, `high` → 2, `critical` → 3 responders. `find_nearest_available_crew()` filters out `deployed` personnel, sorts by `(available_before_on_call, distance, station, id)`, and surfaces `requested_crew_size` and `partial_dispatch` flags when available headcount is below the target size.
- **Concurrency Safety:** `_DISPATCH_LOCK = threading.Lock()` wraps candidate selection, status mutation, and incident persistence in `create_and_dispatch_incident()`, preventing race-condition double-deployment under concurrent requests.

### 5.2 US1 Frontend (`templates/dispatch.html`, `static/css/dispatch.css`, `static/js/dispatch.js`)
- Accessible emergency registration form with client-side required-field validation, a single 60-second dispatch SLA timer (warning at 45s, overdue at 60s, preferring backend `dispatch_duration_seconds`), safe `textContent` DOM rendering (XSS-safe), crew summary panel, and live logged-incidents table.

### 5.3 US2 Backend (`routes/roster.py`) & Frontend (`templates/roster.html`)
- `routes/roster.py` implements case-insensitive multi-criteria filtering on `GET /api/roster` and strict state-transition validation with `409 Conflict` double-deployment protection on `PATCH /api/roster/<firefighter_id>/status`.
- `templates/roster.html` connects to live `GET /api/roster` and `PATCH /api/roster/<id>/status` endpoints with Bootstrap 5 styling, live status badges (`available`, `on-call`, `deployed`), assigned incident IDs, safe DOM rendering, and navigation to `/dispatch`.

---

## Section 6: Search-Based Software Engineering (SBSE) & Literature Alignment

### 6.1 Literature Alignment
Search-Based Software Engineering (Harman & Jones, 2001; McMinn, 2004) formulates software testing as a search problem guided by a domain-specific **fitness function**. Rather than relying exclusively on static hand-written inputs, metaheuristic algorithms such as **Hill Climbing** iteratively mutate candidate test inputs toward higher fitness, uncovering boundary states, exception branches, and resource-exhaustion faults automatically.

### 6.2 Hill-Climbing Formulation (`tests/test_sbse_hill_climbing.py`)
- **Candidate Representation (`DispatchScenario`):** Consists of an initial crew availability configuration (`default`, `all_available`, `mostly_deployed`, `all_deployed`) and a tuple of `DispatchCall(location, incident_type, severity)` payloads.
- **Neighborhood Operator (`generate_neighbors`):** Generates single-step mutations by changing the availability mode or mutating one call's `location`, `severity`, or `incident_type` from the domain alphabet (including edge inputs such as `""` and `"invalid_level"`).
- **Fitness Function (`evaluate_fitness`):** Executes the scenario end-to-end against Flask's `POST /api/incidents` and computes:
  $$\text{Fitness}(S) = 10 \cdot |\text{StatusCodes}| + 3 \cdot |\text{Severities}| + 2.5 \cdot |\text{Stations}| + 5 \cdot \mathbb{I}(\text{PartialDispatch})$$
- **Search Strategy (`hill_climb_optimize`):** Steepest-ascent Hill Climbing evaluates all neighbors per iteration, accepts the strictly highest-scoring neighbor, and terminates at a local optimum or iteration budget while asserting `double_deployments == 0` and `max_dispatch_seconds <= 60.0` at every step.

### 6.3 Observed SBSE Execution Results
Running `hill_climb_optimize` from a minimal baseline (`all_deployed`, 4 identical low-severity `Central Fire Station` calls):

| Metric | Baseline (Iteration 0) | Optimized Solution (Iteration 3) |
|---|---|---|
| **Fitness Score Trajectory** | `10.0` | `10.0 → 25.5 → 35.5 → 40.5` (**+305% improvement**) |
| **HTTP Status Codes Covered** | `[409]` | `[201, 400, 409]` (all 3 API outcomes covered) |
| **Availability Mode Selected** | `all_deployed` | `mostly_deployed` |
| **Partial-Crew Edge Case Triggered** | `False` | `True` (`high` severity with 1 responder left at `Westlands Station`) |
| **Max Dispatch Duration (SLA <= 60s)** | `0.0s` | `< 0.001s` (Pass) |
| **Double Deployments Observed** | `0` | `0` (Invariant preserved) |

---

## Section 7: Testing, Peer Review & Defect Remediation

### 7.1 Automated Test Suite Summary
Executed via `python -m pytest -v` on 5 December 2026:

| Test File | Scope | Passed | Failed |
|---|---|---:|---:|
| `tests/test_app.py` | US1 frontend route & static asset checks | 2 | 0 |
| `tests/test_dispatch.py` | US1 SLA, proximity, validation, concurrency, Naomi review fixes, US1+US2 integration | 16 | 0 |
| `tests/test_sam_unit_tests.py` | US2 roster GET/PATCH, double-deployment, UI alignment, US1 validation, models/store | 24 | 0 |
| `tests/test_sbse_hill_climbing.py` | Steepest-ascent Hill-Climbing SBSE regression tests | 2 | 0 |
| **Total** | **Full Integrated System** | **44** | **0** |

*Total execution time: `0.75s` on Python 3.13.5 / pytest 9.1.1.*

### 7.2 Peer-Review Defect Remediation Evidence
Peer review directly caught and eliminated five concrete defects prior to final packaging:

1. **PR #4 (Naomi Sanaipei) — `KeyError` extra quotes on `404`:** Fixed by inheriting `IncidentNotFoundError` from `LookupError` (`e665ea8`).
2. **PR #4 (Naomi Sanaipei) — Short location `"st"` matching every station:** Fixed by removing reverse substring matching in `_location_distance()` (`e665ea8`).
3. **PR #4 (Naomi Sanaipei) — Race condition under concurrent dispatch:** Fixed by guarding dispatch mutations with `threading.Lock()` and verified with a 6-thread `ThreadPoolExecutor` test (`e665ea8`).
4. **PR #4 (Naomi Sanaipei) — Silent partial dispatch & `on-call` outranking `available`:** Fixed by prioritizing `available` ahead of `on-call` and exposing `requested_crew_size` + `partial_dispatch` (`e665ea8`).
5. **PR #5 (Samuel Njuguna) — Mock data in `templates/roster.html` (`TC-UI-02`, `TC-UI-03`):** Fixed by wiring `templates/roster.html` to live `GET /api/roster` and `PATCH /api/roster/<id>/status` (`e665ea8`).

---

## Section 8: Verbatim AI Prompt Archive

Per Mandatory Group Governance Rule #2, all archived verbatim prompts stored in `prompts/` are reproduced below in full:

### 8.1 Subgroup A — Shared Foundation, US1 Backend, Integration & SBSE (`prompts/us1_shared_foundation_and_dispatch_collins.txt`)

```text
=== Verbatim AI Prompts — Collins Ndung'u (Subgroup A Lead: Shared Foundation & US1 Backend) ===

--- Prompt 1 (2026-11-26): Shared Foundation & US1 Emergency Incident Dispatch Module ---
You are helping build the Fire Station Management System (FSMS) for FlameGuard Systems using Python and Flask. We are working in the `FlameGuardSystems/fsms` repository.

Build the shared foundation and Subgroup A's Emergency Incident Dispatch Module (US1) so that Subgroup B (US2: Firefighter Roster Module) can later plug in without integration conflicts. Keep the code clean, modular, well-typed, and minimalist.

Create the following files:
1. `models.py` (Shared Data Model) — FirefighterStatus, IncidentSeverity, IncidentStatus, Firefighter, Incident with dispatch_duration_seconds and to_dict().
2. `store.py` (Shared In-Memory Data Store) — shared firefighters and incidents collections with realistic seed data.
3. `contract.md` (Shared Flask REST API Contract) — base URL http://localhost:5000/api, schemas and status codes (200, 201, 400, 404, 409) for US1 and US2.
4. `services/dispatch_service.py` & `routes/incidents.py` (Subgroup A — US1 Implementation) — POST /api/incidents, GET /api/incidents, GET /api/incidents/<incident_id>.
5. `app.py` & `templates/dispatch.html` (Flask App Entrypoint & Minimalist Dispatcher UI).
6. `tests/test_dispatch.py` (Unit Tests using pytest).
7. `prompts/.gitkeep` & `requirements.txt`.

After creating the files, run `pytest` to confirm all tests pass.
https://github.com/ncollo/Fire-Station-Management-System.git there's the link to the repo

--- Prompt 2 (2026-12-01): Git Pull & US1 + US2 Integration ---
I want us to carefully perform all my tasks and first before we begin, let us git pull from github and if there's any .clarifications you need let me know
[Attached: Member Task Allocation Plan: Milestones 4 & 5 PDF]

--- Prompt 3 (2026-12-01): Two-Member Peer Review Governance Check ---
Every AI-generated function must be reviewed and unit-tested by at least two subgroup members before merging.
have you addressed the above part?

--- Prompt 4 (2026-12-01): Create Peer-Review Checklist & Feature Branch ---
yes

--- Prompt 5 (2026-12-05): PR #5 Review, Live Roster UI Integration, Naomi Review Fixes & SBSE Hill-Climbing Suite ---
@[Fire-Station-Management-System#5:Add unit tests for Roster & Dispatch + Hill Climbing check (For Review)]
let us review this pr and provide the next steps

--- Prompt 6 (2026-12-05): Complete Remaining Repo Polish & Milestone 5 Report Draft ---
now let's do everything that is remaining even milestone 5
```

### 8.2 Subgroup B — US2 Roster Backend (`prompts/us2_roster_backend.txt`)

```text
Act as a senior Python/Flask engineer. Implement the backend REST API endpoints for User Story 2 (US2: Real-Time Firefighter Roster Module) for our Fire Station Management System (FSMS).

Context & Shared Contract:
- Integrate with existing shared data structures in `models.py` and in-memory/persistent store in `store.py`.
- Each firefighter record includes `id`, `name`, `rank`, `station`, `shift`, `status`, and `assigned_incident_id` (optional/nullable).
- Valid statuses are strictly: "available", "on-call", and "deployed".

Requirements:
1. `GET /api/roster`:
   - Return HTTP 200 with a JSON list of all on-duty firefighters matching optional query parameters: `station`, `shift`, and `status` (case-insensitive matching).
   - If an invalid `status` filter is passed, return HTTP 400 with a clear JSON error message.
2. `PATCH /api/roster/<firefighter_id>/status`:
   - Accept a JSON payload containing `status` (and optional `incident_id`).
   - Return HTTP 404 if `firefighter_id` does not exist.
   - Return HTTP 400 if `status` is missing or not in {"available", "on-call", "deployed"}.
   - Double-Deployment Prevention: If the firefighter's current status is already "deployed" and the request attempts to set status to "deployed" (or assign them to a new incident without releasing them first), reject the request with HTTP 409 Conflict and an explanatory error message.
   - When transitioning away from "deployed" (to "available" or "on-call"), clear `assigned_incident_id`.
   - Return HTTP 200 with the updated firefighter JSON object.

Write clean, modular Flask Blueprint code with docstrings and inline comments ready for two-member peer review and pytest unit testing.
```

### 8.3 Subgroup B — US2 Roster Frontend (`prompts/us2_roster_frontend.txt`)

```text
Create a Fire Chief Dashboard UI for managing the firefighter roster.

Requirements:
1. Create a file named templates/roster.html.
2. Include a table displaying: Firefighter Name, Station, Shift, and Current Status.
3. Add dropdown filters above the table for:
   - Station
   - Shift (Day, Night)
   - Availability (Available, On Duty, Off Duty)
4. The "Current Status" should be visually distinct using badge colors (e.g., Green for Available, Blue for On Duty, Red for Off Duty).
5. Next to each firefighter, add a dropdown selector to update their live status. When changed, it should trigger a PATCH request to the backend API endpoint.
6. Use Bootstrap 5 for styling and vanilla JavaScript for the filtering and API calls.

Please write the HTML/JS code for templates/roster.html and provide the necessary route in app.py to serve this page.
```

*(Pending teammate additions: Audry Imbukwa's US1 frontend prompts and Samuel Njuguna's US2 test prompts, if AI-assisted.)*

---

## Section 9: Running System UI Screenshots

*(Audry Imbukwa: capture from the running integrated Flask server at `http://127.0.0.1:5000/dispatch` and `http://127.0.0.1:5000/chief/dashboard/roster`, following `docs/screenshot-index.md`.)*

1. `[INSERT SCREENSHOT: dispatcher-console-overview.png]` — Dispatcher Console overview (`/dispatch`).
2. `[INSERT SCREENSHOT: incident-registration.png]` — Emergency incident registration form.
3. `[INSERT SCREENSHOT: dispatch-confirmed.png]` — Confirmed crew dispatch, assigned station, and sub-60s timer.
4. `[INSERT SCREENSHOT: incident-validation-error.png]` — HTTP `400` / client validation feedback.
5. `[INSERT SCREENSHOT: incident-no-crew.png]` — HTTP `409 Conflict` no-available-crew feedback.
6. `[INSERT SCREENSHOT: roster-integration.png]` — Live Fire Chief Dashboard (`/chief/dashboard/roster`) reflecting the newly deployed firefighter and `assigned_incident_id` from US1.

---

## Section 10: Challenges, Lessons Learned & Reflections

- **Contract Reconciliation Across Parallel Subgroups:** Early parallel work produced slight schema mismatches (e.g., `templates/roster.html` using mock station names `"Station 1"`/`"Station 2"` and statuses `"On Duty"`/`"Off Duty"` while `routes/roster.py` used Nairobi station names and `"available"`/`"on-call"`/`"deployed"`). Enforcing a single reconciled `contract.md` and automated contract-alignment tests (`test_sam_unit_tests.py`) resolved these cleanly.
- **Value of Human Peer Review on AI-Generated Code:** Automated unit tests passed before PR #4, yet Naomi's human code review still caught four subtle defects (`KeyError` quote wrapping, `"st"` substring false positives, missing thread lock, and partial-crew transparency), proving that peer review and automated tests are complementary rather than interchangeable.
- **SBSE Scope Clarity:** Clarifying that Hill Climbing belongs in the SBSE regression test generator (`tests/test_sbse_hill_climbing.py`) rather than replacing deterministic nearest-station dispatch kept production dispatch predictable while delivering measurable metaheuristic test-case optimization.

---

## Section 11: Conclusion & Future Work

FlameGuard Systems successfully delivered an integrated, well-tested Fire Station Management System uniting Emergency Incident Dispatch (US1) and Real-Time Firefighter Roster Management (US2) over a shared Flask architecture, achieving **44/44 passing tests**, sub-second dispatch latency well inside the 60-second SLA, thread-safe double-deployment prevention, and verified Hill-Climbing SBSE test optimization.

**Recommended Future Enhancements:**
1. Persist firefighters and incidents in SQLite/PostgreSQL via SQLAlchemy instead of an in-memory store.
2. Integrate GPS/GIS routing APIs for real-time road-network travel time estimation.
3. Add role-based authentication (Dispatcher vs. Fire Chief) and WebSocket push updates between `/dispatch` and `/chief/dashboard/roster`.

---

### Appendix: Pre-Submission Sign-Off Checklist (Milestone 5)
- [x] Integrated US1 + US2 code and `44/44` passing `pytest` suite pushed to `main`
- [x] Hill-Climbing SBSE regression test suite executed with documented metrics
- [x] `README.md`, `contract.md`, and peer-review checklists updated in repository
- [ ] Audry Imbukwa: Capture and insert live UI screenshots in Section 9 + sign off `docs/us1-backend-peer-review-checklist.md`
- [ ] Subgroup B (Brinner & Samuel): Record human sign-offs in `docs/us2-peer-review-checklist.md`
- [ ] Jones Kisilu & Collins Ndung'u: Paraphrase/cite AI-assisted text, run internal non-Turnitin plagiarism check, export final 14+ page PDF/DOCX
- [ ] Collins Ndung'u: Upload final report and working FSMS package to Blackboard (`FinalGroupPROJwk13`)
