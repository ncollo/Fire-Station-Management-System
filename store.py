"""Shared in-memory data store for FSMS firefighters and incidents."""

from copy import deepcopy

_INITIAL_FIREFIGHTERS = [
    {
        "id": "FF-001",
        "name": "Capt. David Mwangi",
        "rank": "Captain",
        "station": "Central Fire Station",
        "shift": "Day",
        "status": "available",
        "assigned_incident_id": None,
    },
    {
        "id": "FF-002",
        "name": "Lt. Grace Wanjiku",
        "rank": "Lieutenant",
        "station": "Central Fire Station",
        "shift": "Day",
        "status": "deployed",
        "assigned_incident_id": "INC-101",
    },
    {
        "id": "FF-003",
        "name": "Sgt. Peter Otieno",
        "rank": "Sergeant",
        "station": "Industrial Area Station",
        "shift": "Day",
        "status": "on-call",
        "assigned_incident_id": None,
    },
    {
        "id": "FF-004",
        "name": "FF. Amina Hassan",
        "rank": "Firefighter",
        "station": "Westlands Station",
        "shift": "Night",
        "status": "available",
        "assigned_incident_id": None,
    },
    {
        "id": "FF-005",
        "name": "FF. Kevin Mutua",
        "rank": "Firefighter",
        "station": "Industrial Area Station",
        "shift": "Night",
        "status": "available",
        "assigned_incident_id": None,
    },
]

_FIREFIGHTERS = deepcopy(_INITIAL_FIREFIGHTERS)


def reset_store():
    """Reset the in-memory store to initial seed state (useful for unit tests)."""
    global _FIREFIGHTERS
    _FIREFIGHTERS = deepcopy(_INITIAL_FIREFIGHTERS)


def get_all_firefighters():
    """Return all firefighter records."""
    return list(_FIREFIGHTERS)


def get_firefighter_by_id(firefighter_id: str):
    """Find a firefighter by ID (case-insensitive) or return None."""
    target = str(firefighter_id).strip().lower()
    for ff in _FIREFIGHTERS:
        if ff["id"].lower() == target:
            return ff
    return None


def save_firefighter(updated_ff: dict):
    """Persist updates to an existing firefighter record."""
    for idx, ff in enumerate(_FIREFIGHTERS):
        if ff["id"] == updated_ff["id"]:
            _FIREFIGHTERS[idx] = updated_ff
            return updated_ff
    _FIREFIGHTERS.append(updated_ff)
    return updated_ff
