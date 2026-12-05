# Collins Ndung'u — US1 Backend & Shared Foundation Peer-Review Checklist

Per Mandatory Group Governance Rule #1, every AI-generated function must be reviewed and unit-tested by at least **two Subgroup A members** before merging into `main`.

| File / Function | Review Focus | Unit Test Evidence (`tests/test_dispatch.py`) | Reviewer 1 (Naomi Sanaipei) | Reviewer 2 (Audry Imbukwa) | Merge Status |
|---|---|---|---|---|---|
| `models.py` / `utc_now_iso` | UTC ISO-8601 timestamp formatting | `test_successful_dispatch_updates_crew_status_and_meets_sla` | Approved (Naomi Sanaipei, 2 Dec 2026) | Pending | Pending |
| `models.py` / `Firefighter.to_dict` | JSON serialization compatibility with US1 & US2 | `test_us1_and_us2_shared_store_integration` | Approved (Naomi Sanaipei, 2 Dec 2026) | Pending | Pending |
| `models.py` / `Incident.dispatch_duration_seconds` & `to_dict` | Non-negative SLA duration calculation (`<= 60s`) and serialization | `test_successful_dispatch_updates_crew_status_and_meets_sla` | Approved (Naomi Sanaipei, 2 Dec 2026) | Pending | Pending |
| `store.py` / `reset_store`, `get_all_incidents`, `get_incident_by_id`, `save_incident` | Shared store compatibility with US2 `routes/roster.py` and in-place reset | `test_get_incidents_and_single_incident_endpoints`, `test_us1_and_us2_shared_store_integration` | Approved (Naomi Sanaipei, 2 Dec 2026) | Pending | Pending |
| `services/dispatch_service.py` / `_resolve_coordinates`, `_location_distance` | Deterministic Nairobi station/district proximity matching | `test_successful_dispatch_updates_crew_status_and_meets_sla`, `test_nearest_crew_selected_by_station_proximity` | Approved with comments (Naomi Sanaipei, 2 Dec 2026). A short location like 'st' matches every station, so distance is 0 for all. | Pending | Pending |
| `services/dispatch_service.py` / `_require_non_empty_str`, `_parse_severity` | Required field and severity enum validation (`400`) | `test_validation_rejection_returns_400`, `test_invalid_json_body_returns_400` | Approved (Naomi Sanaipei, 2 Dec 2026) | Pending | Pending |
| `services/dispatch_service.py` / `find_nearest_available_crew` | Excludes `deployed` personnel, prioritizes nearest + `available`, raises `409` when empty | `test_double_deployment_prevention`, `test_conflict_409_when_all_firefighters_unavailable` | Approved with comments (Naomi Sanaipei, 2 Dec 2026). Fewer crew than needed is dispatched silently, and on-call can outrank available. | Pending | Pending |
| `services/dispatch_service.py` / `create_and_dispatch_incident` | Atomic crew assignment, `deployed` + `assigned_incident_id` update, SLA timestamps | `test_successful_dispatch_updates_crew_status_and_meets_sla`, `test_us1_and_us2_shared_store_integration` | Approved with comments (Naomi Sanaipei, 2 Dec 2026). No lock, so two calls at once could pick the same crew. | Pending | Pending |
| `services/dispatch_service.py` / `list_incidents`, `get_incident`, `serialize_incident` | Incident retrieval, `404` handling, and Audry UI summary fields (`assigned_crew`, `assigned_station`) | `test_get_incidents_and_single_incident_endpoints`, `test_successful_dispatch_updates_crew_status_and_meets_sla` | Approved (Naomi Sanaipei, 2 Dec 2026) | Pending | Pending |
| `routes/incidents.py` / `log_and_dispatch_incident`, `get_all_incidents_route`, `get_single_incident` | HTTP status mapping (`201`, `200`, `400`, `404`, `409`) and `error`/`message` envelope | All tests in `tests/test_dispatch.py` | Approved with comments (Naomi Sanaipei, 2 Dec 2026). The 404 message gets extra quotes from KeyError. | Pending | Pending |
| `app.py` / `create_app` | Blueprint registration for both `incidents_bp` (US1) and `roster_bp` (US2) | `tests/test_app.py` (2 passed), `tests/test_dispatch.py` (12 passed) | Approved (Naomi Sanaipei, 2 Dec 2026) | Pending | Pending |

## Automated Test Summary & Review Remediation
- Naomi Sanaipei's 4 review findings from PR #4 were remediated in commit `e665ea8` (LookupError 404 message, strict station/location matching, `threading.Lock()` concurrency guard, and `available`-before-`on-call` + `partial_dispatch` metadata) with regression tests added to `tests/test_dispatch.py`.
- Command: `python -m pytest -v`
- Result: **44 passed, 0 failed** (`tests/test_app.py`: 2, `tests/test_dispatch.py`: 16, `tests/test_sam_unit_tests.py`: 24, `tests/test_sbse_hill_climbing.py`: 2).

> This checklist intentionally contains no fabricated approvals or reviewer signatures. Naomi Sanaipei's sign-off is recorded above; Audry Imbukwa's second-member sign-off remains pending human completion.
