"""Shared in-memory data store for FSMS firefighters (US2) and incidents (US1)."""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Optional

from models import Incident

_INITIAL_FIREFIGHTERS: list[dict[str, Any]] = [
    {
        "id": "FF-001",
        "name": "Capt. David Mwangi",
        "rank": "Captain",
        "station": "Central Fire Station",
        "location": "Central Fire Station",
        "shift": "Day",
        "status": "available",
        "assigned_incident_id": None,
    },
    {
        "id": "FF-002",
        "name": "Lt. Grace Wanjiku",
        "rank": "Lieutenant",
        "station": "Central Fire Station",
        "location": "Central Fire Station",
        "shift": "Day",
        "status": "deployed",
        "assigned_incident_id": "INC-101",
    },
    {
        "id": "FF-003",
        "name": "Sgt. Peter Otieno",
        "rank": "Sergeant",
        "station": "Industrial Area Station",
        "location": "Industrial Area Station",
        "shift": "Day",
        "status": "on-call",
        "assigned_incident_id": None,
    },
    {
        "id": "FF-004",
        "name": "FF. Amina Hassan",
        "rank": "Firefighter",
        "station": "Westlands Station",
        "location": "Westlands Station",
        "shift": "Night",
        "status": "available",
        "assigned_incident_id": None,
    },
    {
        "id": "FF-005",
        "name": "FF. Kevin Mutua",
        "rank": "Firefighter",
        "station": "Industrial Area Station",
        "location": "Industrial Area Station",
        "shift": "Night",
        "status": "available",
        "assigned_incident_id": None,
    },
]

_FIREFIGHTERS: list[dict[str, Any]] = deepcopy(_INITIAL_FIREFIGHTERS)
incidents: dict[str, Incident] = {}


def reset_store() -> None:
    """Reset firefighters and incidents to initial seed state (useful for tests)."""
    _FIREFIGHTERS.clear()
    _FIREFIGHTERS.extend(deepcopy(_INITIAL_FIREFIGHTERS))
    incidents.clear()


def get_all_firefighters() -> list[dict[str, Any]]:
    """Return all firefighter records."""
    return list(_FIREFIGHTERS)


def get_firefighter_by_id(firefighter_id: str) -> Optional[dict[str, Any]]:
    """Find a firefighter by ID (case-insensitive) or return None."""
    target = str(firefighter_id).strip().lower()
    for ff in _FIREFIGHTERS:
        if ff["id"].lower() == target:
            return ff
    return None


def save_firefighter(updated_ff: dict[str, Any]) -> dict[str, Any]:
    """Persist updates to an existing firefighter record."""
    for idx, ff in enumerate(_FIREFIGHTERS):
        if ff["id"] == updated_ff["id"]:
            _FIREFIGHTERS[idx] = updated_ff
            return updated_ff
    _FIREFIGHTERS.append(updated_ff)
    return updated_ff


def get_all_incidents() -> list[Incident]:
    """Return all logged incidents in insertion order."""
    return list(incidents.values())


def get_incident_by_id(incident_id: str) -> Optional[Incident]:
    """Find an incident by ID (case-insensitive) or return None."""
    if incident_id in incidents:
        return incidents[incident_id]
    target = str(incident_id).strip().lower()
    for inc_id, inc in incidents.items():
        if inc_id.lower() == target:
            return inc
    return None


def save_incident(incident: Incident) -> Incident:
    """Persist an incident record in the shared store."""
    incidents[incident.id] = incident
    return incident
