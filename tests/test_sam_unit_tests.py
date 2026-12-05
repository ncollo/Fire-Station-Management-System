"""Sam's Unit & Validation Test Suite for FlameGuard FSMS (US1 + US2).

Covers:
    - US2 Roster listing & query filtering (GET /api/roster)
    - US2 Firefighter status updates & double-deployment prevention (PATCH /api/roster/<id>/status)
    - US2 Fire Chief Dashboard UI & contract alignment (/chief/dashboard/roster)
    - US1 Incident dispatch input validation & roster sync (POST /api/incidents)
    - Domain models (models.py) and shared in-memory store (store.py)

Run directly for simple terminal PASS/FAIL output:
    python tests/test_sam_unit_tests.py

Or run with pytest:
    pytest -s tests/test_sam_unit_tests.py
"""

from __future__ import annotations

import inspect
import sys
from pathlib import Path

# Ensure project root is importable when running this file directly via `python tests/...`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pytest

from app import create_app
from models import Firefighter, FirefighterStatus, Incident, IncidentSeverity
from store import get_all_firefighters, get_firefighter_by_id, reset_store


def _make_client():
    """Reset the shared in-memory store and return a fresh Flask test client."""
    reset_store()
    application = create_app()
    application.config["TESTING"] = True
    return application.test_client()


class TestRosterGetEndpoint:
    """Unit tests for GET /api/roster (US2 listing and query filtering)."""

    def test_get_all_firefighters_returns_seeded_roster(self):
        """TC-ROSTER-01: Verify GET /api/roster returns all seeded firefighters.

        Input: GET /api/roster with no query parameters.
        Expected: HTTP 200 with count == 5 and 5 firefighter records in roster.
        """
        client = _make_client()
        response = client.get("/api/roster")
        data = response.get_json()

        assert response.status_code == 200
        assert data["count"] == 5
        assert len(data["roster"]) == 5

    def test_filter_by_station_is_case_insensitive(self):
        """TC-ROSTER-02: Verify station filtering works regardless of letter casing.

        Input: GET /api/roster?station=central fire station (lowercase).
        Expected: HTTP 200 with count == 2, all belonging to 'Central Fire Station'.
        """
        client = _make_client()
        response = client.get("/api/roster?station=central fire station")
        data = response.get_json()

        assert response.status_code == 200
        assert data["count"] == 2
        assert all(ff["station"] == "Central Fire Station" for ff in data["roster"])

    def test_filter_by_shift(self):
        """TC-ROSTER-03: Verify shift filtering isolates firefighters on a given shift.

        Input: GET /api/roster?shift=Night.
        Expected: HTTP 200 with count == 2, all having shift == 'Night'.
        """
        client = _make_client()
        response = client.get("/api/roster?shift=Night")
        data = response.get_json()

        assert response.status_code == 200
        assert data["count"] == 2
        assert all(ff["shift"] == "Night" for ff in data["roster"])

    def test_filter_by_valid_status(self):
        """TC-ROSTER-04: Verify status filtering returns only matching availability states.

        Input: GET /api/roster?status=available.
        Expected: HTTP 200 with count == 3, all having status == 'available'.
        """
        client = _make_client()
        response = client.get("/api/roster?status=available")
        data = response.get_json()

        assert response.status_code == 200
        assert data["count"] == 3
        assert all(ff["status"] == "available" for ff in data["roster"])

    def test_combined_filters_return_exact_match(self):
        """TC-ROSTER-05: Verify station, shift, and status filters combine with AND logic.

        Input: GET /api/roster?station=Central Fire Station&shift=Day&status=available.
        Expected: HTTP 200 with count == 1 matching only firefighter FF-001.
        """
        client = _make_client()
        response = client.get("/api/roster?station=Central Fire Station&shift=Day&status=available")
        data = response.get_json()

        assert response.status_code == 200
        assert data["count"] == 1
        assert data["roster"][0]["id"] == "FF-001"

    def test_unknown_station_returns_empty_list(self):
        """TC-ROSTER-06: Verify filtering by a non-existent station returns an empty list safely.

        Input: GET /api/roster?station=Station 1.
        Expected: HTTP 200 with count == 0 and roster == [].
        """
        client = _make_client()
        response = client.get("/api/roster?station=Station 1")
        data = response.get_json()

        assert response.status_code == 200
        assert data["count"] == 0
        assert data["roster"] == []

    def test_invalid_status_filter_returns_400(self):
        """TC-ROSTER-07: Verify an unsupported status query parameter is rejected.

        Input: GET /api/roster?status=vacation.
        Expected: HTTP 400 Bad Request with an 'error' message in the JSON body.
        """
        client = _make_client()
        response = client.get("/api/roster?status=vacation")
        data = response.get_json()

        assert response.status_code == 400
        assert "error" in data


class TestRosterStatusPatchValidation:
    """Unit tests for PATCH /api/roster/<firefighter_id>/status validation & state transitions."""

    def test_patch_available_to_deployed_with_incident_id(self):
        """TC-PATCH-01: Verify deploying an available firefighter records status and incident ID.

        Input: PATCH /api/roster/FF-001/status with {"status": "deployed", "incident_id": "INC-202"}.
        Expected: HTTP 200, status updated to 'deployed', assigned_incident_id == 'INC-202',
        and change persisted in store.py.
        """
        client = _make_client()
        response = client.patch(
            "/api/roster/FF-001/status",
            json={"status": "deployed", "incident_id": "INC-202"},
        )
        data = response.get_json()

        assert response.status_code == 200
        assert data["firefighter"]["status"] == "deployed"
        assert data["firefighter"]["assigned_incident_id"] == "INC-202"
        assert get_firefighter_by_id("FF-001")["status"] == "deployed"

    def test_patch_ui_format_without_incident_id(self):
        """TC-PATCH-02: Verify UI payload format (without incident_id) works for deploy and release.

        Input: PATCH /api/roster/FF-004/status with {"status": "deployed"}, then {"status": "available"}.
        Expected: Both return HTTP 200; final status is 'available' with assigned_incident_id == None.
        """
        client = _make_client()
        deploy_res = client.patch("/api/roster/FF-004/status", json={"status": "deployed"})
        assert deploy_res.status_code == 200
        assert deploy_res.get_json()["firefighter"]["status"] == "deployed"

        release_res = client.patch("/api/roster/FF-004/status", json={"status": "available"})
        assert release_res.status_code == 200
        assert release_res.get_json()["firefighter"]["status"] == "available"
        assert release_res.get_json()["firefighter"]["assigned_incident_id"] is None

    def test_patch_deployed_to_available_clears_assigned_incident_id(self):
        """TC-PATCH-03: Verify releasing a deployed firefighter clears their assigned incident ID.

        Input: PATCH /api/roster/FF-002/status (starts deployed to INC-101) with {"status": "available"}.
        Expected: HTTP 200, status == 'available', and assigned_incident_id reset to None.
        """
        client = _make_client()
        # FF-002 starts deployed to INC-101
        response = client.patch("/api/roster/FF-002/status", json={"status": "available"})
        data = response.get_json()

        assert response.status_code == 200
        assert data["firefighter"]["status"] == "available"
        assert data["firefighter"]["assigned_incident_id"] is None

    def test_patch_already_deployed_returns_409_conflict(self):
        """TC-PATCH-04: Verify double-deployment of an already-deployed firefighter is blocked.

        Input: PATCH /api/roster/FF-002/status (already deployed) with {"status": "deployed", "incident_id": "INC-999"}.
        Expected: HTTP 409 Conflict with an 'error' message in the JSON body.
        """
        client = _make_client()
        response = client.patch(
            "/api/roster/FF-002/status",
            json={"status": "deployed", "incident_id": "INC-999"},
        )
        data = response.get_json()

        assert response.status_code == 409
        assert "error" in data

    def test_patch_unknown_firefighter_returns_404(self):
        """TC-PATCH-05: Verify updating a non-existent firefighter ID returns 404 Not Found.

        Input: PATCH /api/roster/FF-999/status with {"status": "available"}.
        Expected: HTTP 404 Not Found with an 'error' message in the JSON body.
        """
        client = _make_client()
        response = client.patch("/api/roster/FF-999/status", json={"status": "available"})
        data = response.get_json()

        assert response.status_code == 404
        assert "error" in data

    def test_patch_missing_or_invalid_status_returns_400(self):
        """TC-PATCH-06: Verify missing, invalid, or non-JSON status payloads are rejected.

        Input: PATCH /api/roster/FF-001/status with {}, {"status": "Off Duty"}, and plain text body.
        Expected: HTTP 400 Bad Request for all three malformed requests.
        """
        client = _make_client()
        missing = client.patch("/api/roster/FF-001/status", json={})
        invalid = client.patch("/api/roster/FF-001/status", json={"status": "Off Duty"})
        non_json = client.patch(
            "/api/roster/FF-001/status",
            data="not-json",
            content_type="text/plain",
        )

        assert missing.status_code == 400
        assert invalid.status_code == 400
        assert non_json.status_code == 400

    def test_patch_firefighter_id_is_case_insensitive(self):
        """TC-PATCH-07: Verify firefighter ID lookup in the URL is case-insensitive.

        Input: PATCH /api/roster/ff-001/status (lowercase ID) with {"status": "on-call"}.
        Expected: HTTP 200 with FF-001 updated to status == 'on-call'.
        """
        client = _make_client()
        response = client.patch("/api/roster/ff-001/status", json={"status": "on-call"})

        assert response.status_code == 200
        assert response.get_json()["firefighter"]["status"] == "on-call"


class TestRosterUiAndContractAlignment:
    """Regression tests for the US2 dashboard route and frontend-to-backend contract alignment."""

    def test_chief_dashboard_roster_page_loads(self):
        """TC-UI-01: Verify the Fire Chief Roster dashboard route renders successfully.

        Input: GET /chief/dashboard/roster.
        Expected: HTTP 200 with 'Fire Chief Dashboard' present in the HTML response.
        """
        client = _make_client()
        response = client.get("/chief/dashboard/roster")

        assert response.status_code == 200
        assert b"Fire Chief Dashboard" in response.data

    def test_roster_ui_calls_live_api_instead_of_mock_data(self):
        """TC-UI-02: Verify templates/roster.html integrates with the live /api/roster endpoint.

        Input: Contents of templates/roster.html.
        Expected: Template uses fetch(...) targeting '/api/roster' rather than hardcoded mock data.
        """
        html = (PROJECT_ROOT / "templates" / "roster.html").read_text(encoding="utf-8")
        assert "fetch(" in html and "/api/roster" in html, (
            "templates/roster.html still uses hardcoded mock data instead of fetch('/api/roster')"
        )

    def test_roster_ui_uses_backend_station_names_and_statuses(self):
        """TC-UI-03: Verify templates/roster.html dropdowns match backend station and status values.

        Input: Contents of templates/roster.html.
        Expected: Dropdown options include 'Central Fire Station' and lowercase statuses
        ('available', 'on-call', 'deployed') matching store.py and routes/roster.py.
        """
        html = (PROJECT_ROOT / "templates" / "roster.html").read_text(encoding="utf-8")
        assert "Central Fire Station" in html, (
            "templates/roster.html station dropdown does not match store.py ('Central Fire Station')"
        )
        assert 'value="deployed"' in html and 'value="on-call"' in html, (
            "templates/roster.html status dropdown does not use backend values ('available', 'on-call', 'deployed')"
        )


class TestIncidentInputValidation:
    """Unit tests for US1 POST/GET /api/incidents input validation and US2 roster synchronization."""

    def test_missing_required_fields_return_400(self):
        """TC-INC-01: Verify POST /api/incidents rejects missing, blank, or invalid required fields.

        Input: Empty object, whitespace location, empty incident_type, and unsupported severity.
        Expected: HTTP 400 Bad Request for every invalid payload.
        """
        client = _make_client()
        bad_payloads = [
            {},
            {"location": "   ", "incident_type": "fire", "severity": "low"},
            {"location": "Westlands", "incident_type": "", "severity": "low"},
            {"location": "Westlands", "incident_type": "fire", "severity": "super_high"},
        ]
        for payload in bad_payloads:
            res = client.post("/api/incidents", json=payload)
            assert res.status_code == 400, f"Expected 400 for payload {payload}, got {res.status_code}"

    def test_valid_incident_dispatches_and_updates_roster(self):
        """TC-INC-02: Verify dispatching a valid incident deploys the nearest crew in US2 roster.

        Input: POST /api/incidents for low-severity fire in 'Westlands'.
        Expected: HTTP 201 assigning FF-004, and GET /api/roster?station=Westlands Station&status=deployed
        immediately reflects count == 1.
        """
        client = _make_client()
        res = client.post(
            "/api/incidents",
            json={
                "location": "Westlands",
                "incident_type": "fire",
                "severity": "low",
                "details": "Test alarm",
            },
        )
        assert res.status_code == 201
        data = res.get_json()
        assert data["assigned_crew_ids"] == ["FF-004"]

        roster_res = client.get("/api/roster?station=Westlands Station&status=deployed")
        assert roster_res.status_code == 200
        assert roster_res.get_json()["count"] == 1

    def test_all_firefighters_deployed_returns_409(self):
        """TC-INC-03: Verify POST /api/incidents returns 409 when no non-deployed crew remain.

        Input: All firefighters set to 'deployed', followed by POST /api/incidents.
        Expected: HTTP 409 Conflict.
        """
        client = _make_client()
        for ff in get_all_firefighters():
            ff["status"] = "deployed"

        res = client.post(
            "/api/incidents",
            json={"location": "CBD", "incident_type": "rescue", "severity": "medium"},
        )
        assert res.status_code == 409


class TestModelsAndStoreValidation:
    """Unit tests for domain models (models.py) and shared in-memory store (store.py)."""

    def test_firefighter_model_rejects_invalid_status(self):
        """TC-MODEL-01: Verify Firefighter dataclass raises ValueError for invalid status strings.

        Input: Firefighter(..., status='sleeping').
        Expected: Raises ValueError during __post_init__ enum conversion.
        """
        with pytest.raises(ValueError):
            Firefighter(
                id="FF-100",
                name="Test User",
                rank="Firefighter",
                station="Central Fire Station",
                shift="Day",
                status="sleeping",
            )

    def test_incident_model_rejects_invalid_severity(self):
        """TC-MODEL-02: Verify Incident dataclass raises ValueError for invalid severity strings.

        Input: Incident(..., severity='catastrophic').
        Expected: Raises ValueError during __post_init__ enum conversion.
        """
        with pytest.raises(ValueError):
            Incident(
                id="INC-100",
                location="Westlands",
                incident_type="fire",
                severity="catastrophic",
            )

    def test_firefighter_model_normalizes_valid_status(self):
        """TC-MODEL-03: Verify Firefighter normalizes uppercase status strings and defaults location.

        Input: Firefighter(..., station='Westlands Station', status='AVAILABLE') with no location.
        Expected: status == FirefighterStatus.AVAILABLE and location defaults to 'Westlands Station'.
        """
        ff = Firefighter(
            id="FF-101",
            name="Test Responder",
            rank="Captain",
            station="Westlands Station",
            shift="Night",
            status="AVAILABLE",
        )
        assert ff.status == FirefighterStatus.AVAILABLE
        assert ff.location == "Westlands Station"

    def test_reset_store_restores_initial_five_firefighters(self):
        """TC-MODEL-04: Verify reset_store() restores seeded firefighter states and record count.

        Input: Mutate FF-001 status to 'deployed', then call reset_store().
        Expected: FF-001 returns to 'available' and total firefighter count is 5.
        """
        reset_store()
        ff = get_firefighter_by_id("FF-001")
        ff["status"] = "deployed"
        reset_store()
        assert get_firefighter_by_id("FF-001")["status"] == "available"
        assert len(get_all_firefighters()) == 5


def run_with_terminal_report() -> int:
    """Run every test class and print simple PASS/FAIL lines to the terminal."""
    test_classes = [
        TestRosterGetEndpoint,
        TestRosterStatusPatchValidation,
        TestRosterUiAndContractAlignment,
        TestIncidentInputValidation,
        TestModelsAndStoreValidation,
    ]

    passed = 0
    failed = 0

    print("=== SAM'S UNIT & VALIDATION TEST SUITE ===")
    for cls in test_classes:
        print(f"\n[{cls.__name__}]")
        instance = cls()
        for name, method in inspect.getmembers(instance, predicate=inspect.ismethod):
            if not name.startswith("test_"):
                continue
            try:
                method()
                passed += 1
                print(f"  [PASS] {name}")
            except AssertionError as exc:
                failed += 1
                reason = str(exc) or "Assertion failed"
                print(f"  [FAIL] {name} -> {reason}")
            except Exception as exc:  # pragma: no cover - defensive runner output
                failed += 1
                print(f"  [FAIL] {name} -> {type(exc).__name__}: {exc}")

    print(f"\nSUMMARY: {passed} passed, {failed} failed (total {passed + failed})")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(run_with_terminal_report())
