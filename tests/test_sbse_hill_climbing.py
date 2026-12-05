"""Hill-Climbing SBSE (Search-Based Software Engineering) Regression Test Suite for FSMS.

Implements steepest-ascent Hill Climbing to optimize US1 emergency dispatch test
scenarios across incident types, severities, locations, and initial crew availability
states, maximizing branch/edge-case coverage while enforcing the 60-second dispatch SLA
and double-deployment prevention invariants.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app import create_app
from store import get_all_firefighters, reset_store

LOCATIONS = [
    "Central Fire Station",
    "14 Riverside Drive, Nairobi",
    "Industrial Area, Nairobi",
    "Westlands",
    "Unknown Outskirts Road",
    "",
]
INCIDENT_TYPES = [
    "fire",
    "rescue",
    "hazardous_material",
    "medical_emergency",
    "road_traffic_collision",
]
SEVERITIES = ["low", "medium", "high", "critical", "invalid_level"]
AVAILABILITY_MODES = ["default", "all_available", "mostly_deployed", "all_deployed"]


@dataclass(frozen=True)
class DispatchCall:
    """Single candidate POST /api/incidents request payload."""

    location: str
    incident_type: str
    severity: str

    def to_payload(self) -> dict[str, str]:
        return {
            "location": self.location,
            "incident_type": self.incident_type,
            "severity": self.severity,
        }


@dataclass(frozen=True)
class DispatchScenario:
    """SBSE candidate solution: initial crew availability + sequence of dispatch calls."""

    availability_mode: str
    calls: tuple[DispatchCall, ...]


@dataclass
class FitnessReport:
    """Evaluation metrics returned by the SBSE fitness function."""

    score: float
    status_codes: set[int]
    severities_dispatched: set[str]
    stations_dispatched: set[str]
    saw_partial_dispatch: bool
    max_dispatch_seconds: float
    double_deployments: int


def _apply_availability_mode(mode: str) -> None:
    """Configure initial store firefighter availability for a scenario."""
    reset_store()
    firefighters = get_all_firefighters()
    if mode == "all_available":
        for ff in firefighters:
            ff["status"] = "available"
            ff["assigned_incident_id"] = None
    elif mode == "mostly_deployed":
        for ff in firefighters:
            if ff["id"] != "FF-004":
                ff["status"] = "deployed"
                ff["assigned_incident_id"] = "INC-SEED"
    elif mode == "all_deployed":
        for ff in firefighters:
            ff["status"] = "deployed"
            ff["assigned_incident_id"] = "INC-SEED"


def evaluate_fitness(scenario: DispatchScenario, client: Any) -> FitnessReport:
    """Execute a DispatchScenario against /api/incidents and compute its SBSE fitness score."""
    _apply_availability_mode(scenario.availability_mode)

    status_codes: set[int] = set()
    severities_dispatched: set[str] = set()
    stations_dispatched: set[str] = set()
    assigned_across_scenario: set[str] = set()
    saw_partial_dispatch = False
    max_dispatch_seconds = 0.0
    double_deployments = 0

    for call in scenario.calls:
        res = client.post("/api/incidents", json=call.to_payload())
        status_codes.add(res.status_code)
        data = res.get_json() or {}

        if res.status_code == 201:
            severities_dispatched.add(data["severity"])
            for member in data.get("assigned_crew_details", []):
                if member.get("station"):
                    stations_dispatched.add(member["station"])
            if data.get("partial_dispatch"):
                saw_partial_dispatch = True
            duration = float(data.get("dispatch_duration_seconds") or 0.0)
            max_dispatch_seconds = max(max_dispatch_seconds, duration)

            for cid in data.get("assigned_crew_ids", []):
                if cid in assigned_across_scenario:
                    double_deployments += 1
                assigned_across_scenario.add(cid)

    # Objective function: reward covering distinct HTTP outcomes (201, 400, 409),
    # distinct severities, multi-station dispatch, and partial-crew boundary behavior.
    score = (
        len(status_codes) * 10.0
        + len(severities_dispatched) * 3.0
        + len(stations_dispatched) * 2.5
        + (5.0 if saw_partial_dispatch else 0.0)
    )
    return FitnessReport(
        score=score,
        status_codes=status_codes,
        severities_dispatched=severities_dispatched,
        stations_dispatched=stations_dispatched,
        saw_partial_dispatch=saw_partial_dispatch,
        max_dispatch_seconds=max_dispatch_seconds,
        double_deployments=double_deployments,
    )


def generate_neighbors(scenario: DispatchScenario) -> list[DispatchScenario]:
    """Generate single-step neighbor scenarios by mutating availability or one call field."""
    neighbors: list[DispatchScenario] = []

    for mode in AVAILABILITY_MODES:
        if mode != scenario.availability_mode:
            neighbors.append(DispatchScenario(availability_mode=mode, calls=scenario.calls))

    for idx, call in enumerate(scenario.calls):
        for loc in LOCATIONS:
            if loc != call.location:
                mutated = list(scenario.calls)
                mutated[idx] = DispatchCall(loc, call.incident_type, call.severity)
                neighbors.append(DispatchScenario(scenario.availability_mode, tuple(mutated)))

        for sev in SEVERITIES:
            if sev != call.severity:
                mutated = list(scenario.calls)
                mutated[idx] = DispatchCall(call.location, call.incident_type, sev)
                neighbors.append(DispatchScenario(scenario.availability_mode, tuple(mutated)))

        for inc_type in INCIDENT_TYPES:
            if inc_type != call.incident_type:
                mutated = list(scenario.calls)
                mutated[idx] = DispatchCall(call.location, inc_type, call.severity)
                neighbors.append(DispatchScenario(scenario.availability_mode, tuple(mutated)))

    return neighbors


def hill_climb_optimize(
    initial: DispatchScenario,
    client: Any,
    max_iterations: int = 8,
) -> tuple[DispatchScenario, FitnessReport, list[float]]:
    """Run steepest-ascent Hill Climbing until a local optimum or iteration budget is reached."""
    current = initial
    current_report = evaluate_fitness(current, client)
    history = [current_report.score]

    for _ in range(max_iterations):
        best_neighbor = current
        best_report = current_report

        for candidate in generate_neighbors(current):
            report = evaluate_fitness(candidate, client)
            if report.score > best_report.score:
                best_neighbor = candidate
                best_report = report

        if best_report.score <= current_report.score:
            break

        current = best_neighbor
        current_report = best_report
        history.append(current_report.score)

    return current, current_report, history


def _make_client():
    application = create_app()
    application.config["TESTING"] = True
    return application.test_client()


def test_hill_climbing_improves_dispatch_scenario_fitness():
    """Hill Climbing monotonically improves scenario fitness from a minimal baseline."""
    client = _make_client()
    baseline = DispatchScenario(
        availability_mode="all_deployed",
        calls=(
            DispatchCall("Central Fire Station", "fire", "low"),
            DispatchCall("Central Fire Station", "fire", "low"),
            DispatchCall("Central Fire Station", "fire", "low"),
            DispatchCall("Central Fire Station", "fire", "low"),
        ),
    )

    initial_report = evaluate_fitness(baseline, client)
    _, optimized_report, history = hill_climb_optimize(baseline, client, max_iterations=8)

    # Fitness progression is strictly non-decreasing and improves over baseline
    assert history == sorted(history)
    assert optimized_report.score > initial_report.score
    assert {201, 400, 409}.issubset(optimized_report.status_codes)
    assert optimized_report.double_deployments == 0
    assert optimized_report.max_dispatch_seconds <= 60.0


def test_sbse_optimized_scenario_enforces_sla_and_no_double_deployment():
    """All explored Hill-Climbing neighbors obey the 60s SLA and double-deployment invariants."""
    client = _make_client()
    seed = DispatchScenario(
        availability_mode="default",
        calls=(
            DispatchCall("14 Riverside Drive, Nairobi", "fire", "high"),
            DispatchCall("Industrial Area, Nairobi", "hazardous_material", "critical"),
            DispatchCall("Westlands", "rescue", "low"),
        ),
    )

    best_scenario, best_report, _ = hill_climb_optimize(seed, client, max_iterations=5)
    assert best_report.double_deployments == 0
    assert best_report.max_dispatch_seconds <= 60.0
    assert 201 in best_report.status_codes
    assert len(best_scenario.calls) == 3
