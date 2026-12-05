"""Unit and US1+US2 integration tests for Emergency Incident Dispatch (US1)."""

from __future__ import annotations

import pytest

from app import create_app
from store import get_all_firefighters, get_all_incidents, get_firefighter_by_id, reset_store


@pytest.fixture(autouse=True)
def clean_store():
    """Reset the shared in-memory store before each test."""
    reset_store()


@pytest.fixture
def client():
    """Provide a Flask test client backed by the application factory."""
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def test_successful_dispatch_updates_crew_status_and_meets_sla(client):
    """POST /api/incidents dispatches nearest crew, sets deployed status, and meets 60s SLA."""
    response = client.post(
        "/api/incidents",
        json={
            "location": "14 Riverside Drive, Nairobi",
            "incident_type": "fire",
            "severity": "high",
            "details": "Smoke reported on second floor",
        },
    )

    assert response.status_code == 201
    data = response.get_json()
    assert data["id"].startswith("INC-")
    assert data["location"] == "14 Riverside Drive, Nairobi"
    assert data["incident_type"] == "fire"
    assert data["severity"] == "high"
    assert data["status"] == "dispatched"
    assert data["details"] == "Smoke reported on second floor"
    assert data["created_at"] is not None
    assert data["dispatched_at"] is not None
    assert 0 <= data["dispatch_duration_seconds"] <= 60

    # UI-compatible summary fields for Audry's static/js/dispatch.js
    assert isinstance(data["assigned_crew"], str) and "FF-004" in data["assigned_crew"]
    assert isinstance(data["recommended_crew"], str) and data["recommended_crew"]
    assert "Westlands Station" in data["assigned_station"]

    # Nearest available to Riverside is FF-004 (Westlands), followed by FF-001 (Central)
    assert data["assigned_crew_ids"] == ["FF-004", "FF-001"]

    for ff_id in data["assigned_crew_ids"]:
        ff = get_firefighter_by_id(ff_id)
        assert ff is not None
        assert ff["status"] == "deployed"
        assert ff["assigned_incident_id"] == data["id"]


def test_nearest_crew_selected_by_station_proximity(client):
    """Incident in Industrial Area selects available responder FF-005 before on-call FF-003."""
    response = client.post(
        "/api/incidents",
        json={
            "location": "Industrial Area, Nairobi",
            "incident_type": "hazardous_material",
            "severity": "low",
        },
    )

    assert response.status_code == 201
    data = response.get_json()
    assert data["assigned_crew_ids"] == ["FF-005"]
    assert get_firefighter_by_id("FF-005")["status"] == "deployed"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"location": "", "incident_type": "fire", "severity": "low"},
        {"location": "Central Fire Station", "severity": "low"},
        {"location": "Central Fire Station", "incident_type": "fire"},
        {"location": "Central Fire Station", "incident_type": "fire", "severity": "extreme"},
    ],
)
def test_validation_rejection_returns_400(client, payload):
    """POST /api/incidents rejects missing or invalid fields with 400 Bad Request."""
    response = client.post("/api/incidents", json=payload)

    assert response.status_code == 400
    body = response.get_json()
    assert "error" in body and "message" in body
    assert len(get_all_incidents()) == 0


def test_invalid_json_body_returns_400(client):
    """POST /api/incidents rejects non-JSON bodies with 400 Bad Request."""
    response = client.post(
        "/api/incidents",
        data="not json",
        content_type="text/plain",
    )

    assert response.status_code == 400
    body = response.get_json()
    assert "error" in body and "message" in body


def test_double_deployment_prevention(client):
    """Already deployed firefighters (FF-002 or newly dispatched) are never reassigned."""
    first = client.post(
        "/api/incidents",
        json={
            "location": "Central Fire Station",
            "incident_type": "fire",
            "severity": "medium",
        },
    )
    assert first.status_code == 201
    first_ids = set(first.get_json()["assigned_crew_ids"])
    # FF-002 starts deployed at Central Fire Station, so only FF-001 is assigned.
    assert first_ids == {"FF-001"}
    assert "FF-002" not in first_ids

    second = client.post(
        "/api/incidents",
        json={
            "location": "Central Fire Station",
            "incident_type": "rescue",
            "severity": "critical",
        },
    )
    assert second.status_code == 201
    second_ids = set(second.get_json()["assigned_crew_ids"])
    assert "FF-002" not in second_ids
    assert first_ids.isdisjoint(second_ids)


def test_conflict_409_when_all_firefighters_unavailable(client):
    """POST /api/incidents returns 409 Conflict when every firefighter is deployed."""
    for ff in get_all_firefighters():
        ff["status"] = "deployed"

    response = client.post(
        "/api/incidents",
        json={
            "location": "CBD Nairobi",
            "incident_type": "fire",
            "severity": "medium",
        },
    )

    assert response.status_code == 409
    body = response.get_json()
    assert "error" in body and "message" in body
    assert len(get_all_incidents()) == 0


def test_get_incidents_and_single_incident_endpoints(client):
    """GET /api/incidents and GET /api/incidents/<id> return logged incidents or 404."""
    empty_res = client.get("/api/incidents")
    assert empty_res.status_code == 200
    assert empty_res.get_json() == []

    created = client.post(
        "/api/incidents",
        json={
            "location": "Westlands",
            "incident_type": "medical_emergency",
            "severity": "low",
        },
    ).get_json()

    list_res = client.get("/api/incidents")
    assert list_res.status_code == 200
    items = list_res.get_json()
    assert len(items) == 1
    assert items[0]["id"] == created["id"]

    detail_res = client.get(f"/api/incidents/{created['id']}")
    assert detail_res.status_code == 200
    assert detail_res.get_json()["id"] == created["id"]

    missing_res = client.get("/api/incidents/INC-MISSING")
    assert missing_res.status_code == 404
    assert "error" in missing_res.get_json()


def test_us1_and_us2_shared_store_integration(client):
    """US1 dispatch updates US2 /api/roster and enforces cross-module double-deployment checks."""
    dispatch_res = client.post(
        "/api/incidents",
        json={
            "location": "Westlands",
            "incident_type": "fire",
            "severity": "low",
        },
    )
    assert dispatch_res.status_code == 201
    incident = dispatch_res.get_json()
    assert incident["assigned_crew_ids"] == ["FF-004"]

    # US2 roster immediately reflects FF-004 as deployed to the new incident
    roster_res = client.get("/api/roster?status=deployed&station=Westlands%20Station")
    assert roster_res.status_code == 200
    roster_data = roster_res.get_json()
    assert roster_data["count"] == 1
    assert roster_data["roster"][0]["id"] == "FF-004"
    assert roster_data["roster"][0]["assigned_incident_id"] == incident["id"]

    # US2 blocks double-deployment via PATCH
    conflict_res = client.patch(
        "/api/roster/FF-004/status",
        json={"status": "deployed", "incident_id": "INC-OTHER"},
    )
    assert conflict_res.status_code == 409

    # Releasing FF-004 via US2 PATCH makes them available for US1 dispatch again
    release_res = client.patch(
        "/api/roster/FF-004/status",
        json={"status": "available"},
    )
    assert release_res.status_code == 200
    assert release_res.get_json()["firefighter"]["assigned_incident_id"] is None

    redispatch_res = client.post(
        "/api/incidents",
        json={
            "location": "Westlands",
            "incident_type": "rescue",
            "severity": "low",
        },
    )
    assert redispatch_res.status_code == 201
    assert redispatch_res.get_json()["assigned_crew_ids"] == ["FF-004"]


def test_not_found_404_message_has_no_extra_quotes(client):
    """Naomi review fix #1: 404 message does not include KeyError repr quotes."""
    res = client.get("/api/incidents/INC-MISSING")
    assert res.status_code == 404
    assert res.get_json()["error"] == "Incident 'INC-MISSING' not found."


def test_short_location_does_not_match_every_station():
    """Naomi review fix #2: short strings like 'st' do not falsely match distance 0."""
    from services.dispatch_service import _location_distance

    for ff in get_all_firefighters():
        assert _location_distance("st", ff) == float("inf")


def test_available_outranks_on_call_and_partial_dispatch_flagged(client):
    """Naomi review fix #4: available responders beat on-call and partial dispatch is flagged."""
    # Deploy FF-005 (Industrial Area, available) so only FF-003 (Industrial Area, on-call)
    # remains there, while FF-001 (Central, available) and FF-004 (Westlands, available) are available.
    get_firefighter_by_id("FF-005")["status"] = "deployed"

    res = client.post(
        "/api/incidents",
        json={
            "location": "Industrial Area",
            "incident_type": "fire",
            "severity": "low",
        },
    )
    assert res.status_code == 201
    data = res.get_json()
    # Available responder FF-001 (Central) outranks on-call FF-003 (Industrial Area)
    assert data["assigned_crew_ids"] == ["FF-001"]
    assert data["requested_crew_size"] == 1
    assert data["partial_dispatch"] is False

    # Now deploy FF-004 so only 1 responder (FF-003 on-call) remains for a critical call (needs 3)
    get_firefighter_by_id("FF-004")["status"] = "deployed"
    partial_res = client.post(
        "/api/incidents",
        json={
            "location": "Industrial Area",
            "incident_type": "fire",
            "severity": "critical",
        },
    )
    assert partial_res.status_code == 201
    partial_data = partial_res.get_json()
    assert partial_data["assigned_crew_ids"] == ["FF-003"]
    assert partial_data["requested_crew_size"] == 3
    assert partial_data["partial_dispatch"] is True


def test_concurrent_dispatches_never_double_assign():
    """Naomi review fix #3: threading lock prevents concurrent calls picking the same crew."""
    from concurrent.futures import ThreadPoolExecutor

    from services.dispatch_service import NoAvailableCrewError, create_and_dispatch_incident

    def attempt_dispatch(idx: int):
        try:
            return create_and_dispatch_incident(
                location="Central Fire Station",
                incident_type="fire",
                severity="low",
                details=f"Concurrent call {idx}",
            )
        except NoAvailableCrewError:
            return None

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(attempt_dispatch, range(6)))

    dispatched = [inc for inc in results if inc is not None]
    # Seed store has 4 non-deployed firefighters (FF-001, FF-003, FF-004, FF-005)
    assert len(dispatched) == 4
    all_assigned = [cid for inc in dispatched for cid in inc.assigned_crew_ids]
    assert len(all_assigned) == len(set(all_assigned))
    assert "FF-002" not in all_assigned
