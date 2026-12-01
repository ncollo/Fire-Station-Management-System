"""HTTP endpoints for Subgroup A's Emergency Incident Dispatch Module (US1)."""

from __future__ import annotations

from flask import Blueprint, jsonify, request

from services.dispatch_service import (
    IncidentNotFoundError,
    NoAvailableCrewError,
    ValidationError,
    create_and_dispatch_incident,
    get_incident,
    list_incidents,
    serialize_incident,
)

incidents_bp = Blueprint("incidents", __name__, url_prefix="/api/incidents")


def _error_response(message: str, status_code: int):
    """Return a consistent error payload compatible with contract.md and UI."""
    return jsonify({"error": message, "message": message}), status_code


@incidents_bp.post("")
def log_and_dispatch_incident():
    """Log an emergency incident and immediately dispatch the nearest crew."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return _error_response("Request body must be a valid JSON object.", 400)

    try:
        incident = create_and_dispatch_incident(
            location=payload.get("location"),
            incident_type=payload.get("incident_type"),
            severity=payload.get("severity"),
            details=payload.get("details", ""),
        )
    except ValidationError as exc:
        return _error_response(str(exc), 400)
    except NoAvailableCrewError as exc:
        return _error_response(str(exc), 409)

    return jsonify(serialize_incident(incident)), 201


@incidents_bp.get("")
def get_all_incidents_route():
    """Return all logged incidents."""
    return jsonify([serialize_incident(inc) for inc in list_incidents()]), 200


@incidents_bp.get("/<string:incident_id>")
def get_single_incident(incident_id: str):
    """Return a single incident by ID or 404 if it does not exist."""
    try:
        incident = get_incident(incident_id)
    except IncidentNotFoundError as exc:
        return _error_response(str(exc), 404)

    return jsonify(serialize_incident(incident)), 200
