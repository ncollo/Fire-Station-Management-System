"""Business logic for emergency incident validation and nearest-crew dispatch (US1)."""

from __future__ import annotations

import math
import threading
import uuid
from typing import Any, Optional

from models import (
    FirefighterStatus,
    Incident,
    IncidentSeverity,
    IncidentStatus,
    utc_now_iso,
)
from store import (
    get_all_firefighters,
    get_all_incidents,
    get_firefighter_by_id,
    get_incident_by_id,
    save_firefighter,
    save_incident,
)


class ValidationError(ValueError):
    """Raised when incoming incident payload fields are missing or invalid."""


class NoAvailableCrewError(RuntimeError):
    """Raised when no non-deployed firefighters are available for dispatch."""


class IncidentNotFoundError(LookupError):
    """Raised when an incident ID does not exist in the shared store."""


_DISPATCH_LOCK = threading.Lock()


CREW_SIZE_BY_SEVERITY: dict[IncidentSeverity, int] = {
    IncidentSeverity.LOW: 1,
    IncidentSeverity.MEDIUM: 1,
    IncidentSeverity.HIGH: 2,
    IncidentSeverity.CRITICAL: 3,
}

# Approximate 2D sector grid for Nairobi stations and districts.
ZONE_COORDINATES: dict[str, tuple[float, float]] = {
    "central fire station": (0.0, 0.0),
    "central": (0.0, 0.0),
    "cbd": (0.0, 0.0),
    "downtown": (0.0, 0.0),
    "upper hill": (-0.8, -0.7),
    "ngara": (0.4, 1.0),
    "kilimani": (-2.2, -0.5),
    "industrial area station": (4.0, -2.5),
    "industrial area": (4.0, -2.5),
    "south b": (3.2, -2.8),
    "south c": (2.5, -3.5),
    "mombasa road": (4.5, -3.2),
    "embakasi": (6.5, -2.5),
    "makadara": (3.5, -1.5),
    "westlands station": (-3.5, 3.0),
    "westlands": (-3.5, 3.0),
    "riverside": (-2.8, 2.2),
    "parklands": (-1.8, 2.5),
    "lavington": (-4.2, 1.2),
    "kileleshwa": (-3.0, 1.0),
    "gigiri": (-2.5, 5.0),
}


def _resolve_coordinates(text: str) -> Optional[tuple[float, float]]:
    """Resolve a free-text location or station label to known zone coordinates."""
    normalized = text.strip().lower()
    if normalized in ZONE_COORDINATES:
        return ZONE_COORDINATES[normalized]
    for zone_name, coords in ZONE_COORDINATES.items():
        if zone_name in normalized:
            return coords
    return None


def _location_distance(incident_location: str, firefighter: dict[str, Any]) -> float:
    """Compute proximity score between an incident location and a firefighter."""
    inc_norm = incident_location.strip().lower()
    ff_station = str(firefighter.get("station", "")).strip().lower()
    ff_loc = str(firefighter.get("location") or ff_station).strip().lower()

    if (ff_loc and ff_loc in inc_norm) or (ff_station and ff_station in inc_norm):
        return 0.0

    inc_coords = _resolve_coordinates(inc_norm)
    ff_coords = _resolve_coordinates(ff_loc) or _resolve_coordinates(ff_station)
    if inc_coords is not None and ff_coords is not None:
        return math.hypot(inc_coords[0] - ff_coords[0], inc_coords[1] - ff_coords[1])

    return float("inf")


def _require_non_empty_str(value: Any, field_name: str) -> str:
    """Validate that a field is a non-empty string and return it stripped."""
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(f"Field '{field_name}' must be a non-empty string.")
    return value.strip()


def _parse_severity(value: Any) -> IncidentSeverity:
    """Validate and convert an incident severity string to IncidentSeverity."""
    raw = _require_non_empty_str(value, "severity").lower()
    try:
        return IncidentSeverity(raw)
    except ValueError as exc:
        allowed = ", ".join(s.value for s in IncidentSeverity)
        raise ValidationError(f"Field 'severity' must be one of: {allowed}.") from exc


def find_nearest_available_crew(
    incident_location: str, severity: IncidentSeverity
) -> list[dict[str, Any]]:
    """Select the nearest non-deployed crew sized for the incident severity."""
    candidates = [
        ff
        for ff in get_all_firefighters()
        if str(ff.get("status", "")).strip().lower() != FirefighterStatus.DEPLOYED.value
    ]
    if not candidates:
        raise NoAvailableCrewError("No available or on-call firefighters for dispatch.")

    ranked = sorted(
        candidates,
        key=lambda ff: (
            0 if str(ff.get("status", "")).strip().lower() == FirefighterStatus.AVAILABLE.value else 1,
            _location_distance(incident_location, ff),
            str(ff.get("station", "")),
            str(ff.get("id", "")),
        ),
    )
    target_size = min(CREW_SIZE_BY_SEVERITY[severity], len(ranked))
    return ranked[:target_size]


def create_and_dispatch_incident(
    location: Any,
    incident_type: Any,
    severity: Any,
    details: Any = "",
) -> Incident:
    """Validate an emergency call, assign nearest crew, and persist the incident."""
    clean_location = _require_non_empty_str(location, "location")
    clean_type = _require_non_empty_str(incident_type, "incident_type")
    parsed_severity = _parse_severity(severity)
    clean_details = details.strip() if isinstance(details, str) else ""

    created_at = utc_now_iso()
    with _DISPATCH_LOCK:
        crew = find_nearest_available_crew(clean_location, parsed_severity)
        incident_id = f"INC-{uuid.uuid4().hex[:8].upper()}"

        for member in crew:
            member["status"] = FirefighterStatus.DEPLOYED.value
            member["assigned_incident_id"] = incident_id
            save_firefighter(member)

        dispatched_at = utc_now_iso()
        incident = Incident(
            id=incident_id,
            location=clean_location,
            incident_type=clean_type,
            severity=parsed_severity,
            status=IncidentStatus.DISPATCHED,
            details=clean_details,
            assigned_crew_ids=[member["id"] for member in crew],
            created_at=created_at,
            dispatched_at=dispatched_at,
        )
        return save_incident(incident)


def list_incidents() -> list[Incident]:
    """Return all logged incidents in insertion order."""
    return get_all_incidents()


def get_incident(incident_id: str) -> Incident:
    """Retrieve a single incident by ID or raise IncidentNotFoundError."""
    incident = get_incident_by_id(incident_id)
    if incident is None:
        raise IncidentNotFoundError(f"Incident '{incident_id}' not found.")
    return incident


def serialize_incident(incident: Incident) -> dict[str, Any]:
    """Serialize an incident with both structured IDs and UI-ready crew summaries."""
    payload = incident.to_dict()
    crew_records = [
        ff
        for cid in incident.assigned_crew_ids
        if (ff := get_firefighter_by_id(cid)) is not None
    ]
    crew_summary = ", ".join(f"{ff['name']} ({ff['id']})" for ff in crew_records)
    stations = list(dict.fromkeys(ff["station"] for ff in crew_records if ff.get("station")))

    requested_crew_size = CREW_SIZE_BY_SEVERITY[incident.severity]
    payload["recommended_crew"] = crew_summary
    payload["assigned_crew"] = crew_summary
    payload["assigned_station"] = ", ".join(stations)
    payload["deployment_status"] = incident.status.value
    payload["requested_crew_size"] = requested_crew_size
    payload["partial_dispatch"] = len(incident.assigned_crew_ids) < requested_crew_size
    payload["assigned_crew_details"] = crew_records
    return payload
