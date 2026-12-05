# Subgroup B — US2 Roster & SBSE Peer-Review Checklist

Per Mandatory Group Governance Rule #1, every AI-generated function must be reviewed and unit-tested by at least **two Subgroup B members** before final sign-off.

| File / Function | Review Focus | Unit Test Evidence | Reviewer 1 (Samuel Njuguna) | Reviewer 2 (Brinner Wainaina) | Status |
|---|---|---|---|---|---|
| `routes/roster.py` / `get_roster` | Optional `station`, `shift`, `status` filtering and `400` invalid status handling | `tests/test_sam_unit_tests.py` (`TC-ROSTER-01`–`TC-ROSTER-07`) | Pending | Pending | Pending |
| `routes/roster.py` / `update_firefighter_status` | Status validation (`400`), unknown ID (`404`), double-deployment block (`409`), clearing `assigned_incident_id` | `tests/test_sam_unit_tests.py` (`TC-PATCH-01`–`TC-PATCH-07`) | Pending | Pending | Pending |
| `templates/roster.html` / `loadRoster`, `renderTable`, `updateStatus` | Live `fetch('/api/roster')` & `PATCH` integration, safe `textContent` rendering, backend station/status alignment | `tests/test_sam_unit_tests.py` (`TC-UI-01`–`TC-UI-03`) | Pending | Pending | Pending |
| `tests/test_sbse_hill_climbing.py` / `evaluate_fitness`, `generate_neighbors`, `hill_climb_optimize` | Steepest-ascent Hill-Climbing fitness monotonicity, 60s SLA, zero double-deployment | `tests/test_sbse_hill_climbing.py` (2 passed) | Pending | Pending | Pending |

## Automated Test Summary
- Command: `python -m pytest -v`
- Result: **44 passed, 0 failed** across US1, US2, and SBSE suites.

> This checklist intentionally contains no fabricated approvals or reviewer signatures. Samuel Njuguna and Brinner Wainaina must complete and record their human sign-offs.
