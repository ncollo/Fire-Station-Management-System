"""Shared domain models and enums for the Fire Station Management System (FSMS)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional


def utc_now_iso() -> str:
    """Return the current UTC timestamp formatted as an ISO-8601 string."""
    return datetime.now(timezone.utc).isoformat()


class FirefighterStatus(str, Enum):
    """Operational availability states for a firefighter."""

    AVAILABLE = "available"
    ON_CALL = "on-call"
    DEPLOYED = "deployed"


class IncidentSeverity(str, Enum):
    """Severity levels for incoming emergency incidents."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentStatus(str, Enum):
    """Lifecycle states for an emergency incident."""

    OPEN = "open"
    DISPATCHED = "dispatched"
    RESOLVED = "resolved"


@dataclass
class Firefighter:
    """Represents a fire station responder tracked in the shared store."""

    id: str
    name: str
    rank: str
    station: str
    shift: str
    location: str = ""
    status: FirefighterStatus = FirefighterStatus.AVAILABLE
    assigned_incident_id: Optional[str] = None

    def __post_init__(self) -> None:
        if isinstance(self.status, str):
            self.status = FirefighterStatus(self.status.strip().lower())
        if not self.location:
            self.location = self.station

    def to_dict(self) -> dict[str, Any]:
        """Serialize the firefighter to a JSON-compatible dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "rank": self.rank,
            "role": self.rank,
            "station": self.station,
            "station_id": self.station,
            "shift": self.shift,
            "location": self.location,
            "status": self.status.value,
            "assigned_incident_id": self.assigned_incident_id,
        }


@dataclass
class Incident:
    """Represents an emergency incident and its dispatch SLA telemetry."""

    id: str
    location: str
    incident_type: str
    severity: IncidentSeverity
    status: IncidentStatus = IncidentStatus.OPEN
    details: str = ""
    assigned_crew_ids: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=utc_now_iso)
    dispatched_at: Optional[str] = None

    def __post_init__(self) -> None:
        if isinstance(self.severity, str):
            self.severity = IncidentSeverity(self.severity.strip().lower())
        if isinstance(self.status, str):
            self.status = IncidentStatus(self.status.strip().lower())

    @property
    def dispatch_duration_seconds(self) -> Optional[float]:
        """Return seconds elapsed between call creation and crew dispatch."""
        if self.dispatched_at is None:
            return None
        created = datetime.fromisoformat(self.created_at)
        dispatched = datetime.fromisoformat(self.dispatched_at)
        return round(max(0.0, (dispatched - created).total_seconds()), 4)

    def to_dict(self) -> dict[str, Any]:
        """Serialize the incident and computed SLA duration to a dictionary."""
        return {
            "id": self.id,
            "location": self.location,
            "incident_type": self.incident_type,
            "severity": self.severity.value,
            "status": self.status.value,
            "details": self.details,
            "assigned_crew_ids": list(self.assigned_crew_ids),
            "created_at": self.created_at,
            "dispatched_at": self.dispatched_at,
            "dispatch_duration_seconds": self.dispatch_duration_seconds,
        }
