from flask import Blueprint, jsonify, request
from store import get_all_firefighters, get_firefighter_by_id, save_firefighter

roster_bp = Blueprint("roster", __name__, url_prefix="/api/roster")

VALID_STATUSES = {"available", "on-call", "deployed"}


def _serialize_firefighter(ff):
    """Convert a Firefighter model instance or dict into a JSON-serializable dict."""
    if isinstance(ff, dict):
        return ff
    if hasattr(ff, "to_dict"):
        return ff.to_dict()
    return {
        "id": ff.id,
        "name": ff.name,
        "rank": getattr(ff, "rank", None),
        "station": ff.station,
        "shift": ff.shift,
        "status": ff.status,
        "assigned_incident_id": getattr(ff, "assigned_incident_id", None),
    }


@roster_bp.route("", methods=["GET"])
def get_roster():
    """
    Retrieve on-duty firefighters with optional filtering by station, shift, and status.
    Query params: ?station=...&shift=...&status=...
    """
    station_filter = request.args.get("station", "").strip().lower()
    shift_filter = request.args.get("shift", "").strip().lower()
    status_filter = request.args.get("status", "").strip().lower()

    if status_filter and status_filter not in VALID_STATUSES:
        return jsonify({
            "error": f"Invalid status filter '{status_filter}'. Allowed values: {sorted(VALID_STATUSES)}"
        }), 400

    firefighters = [_serialize_firefighter(ff) for ff in get_all_firefighters()]

    if station_filter:
        firefighters = [
            ff for ff in firefighters
            if str(ff.get("station", "")).strip().lower() == station_filter
        ]

    if shift_filter:
        firefighters = [
            ff for ff in firefighters
            if str(ff.get("shift", "")).strip().lower() == shift_filter
        ]

    if status_filter:
        firefighters = [
            ff for ff in firefighters
            if str(ff.get("status", "")).strip().lower() == status_filter
        ]

    return jsonify({
        "count": len(firefighters),
        "roster": firefighters
    }), 200


@roster_bp.route("/<firefighter_id>/status", methods=["PATCH"])
def update_firefighter_status(firefighter_id):
    """
    Update a firefighter's live status while enforcing valid states
    and preventing double-deployment of already deployed personnel.
    """
    payload = request.get_json(silent=True) or {}
    new_status = str(payload.get("status", "")).strip().lower()
    incident_id = payload.get("incident_id")

    if not new_status or new_status not in VALID_STATUSES:
        return jsonify({
            "error": f"Invalid or missing status. Allowed values: {sorted(VALID_STATUSES)}"
        }), 400

    firefighter = get_firefighter_by_id(firefighter_id)
    if firefighter is None:
        return jsonify({"error": f"Firefighter '{firefighter_id}' not found."}), 404

    ff_data = _serialize_firefighter(firefighter)
    current_status = str(ff_data.get("status", "")).strip().lower()

    # Prevent double-deployment of an already deployed firefighter
    if current_status == "deployed" and new_status == "deployed":
        return jsonify({
            "error": (
                f"Conflict: Firefighter '{firefighter_id}' is already deployed "
                f"(incident: {ff_data.get('assigned_incident_id')}) and cannot be double-assigned."
            )
        }), 409

    # Apply status update
    if isinstance(firefighter, dict):
        firefighter["status"] = new_status
        if new_status == "deployed":
            firefighter["assigned_incident_id"] = incident_id
        else:
            firefighter["assigned_incident_id"] = None
    else:
        firefighter.status = new_status
        if hasattr(firefighter, "assigned_incident_id"):
            firefighter.assigned_incident_id = incident_id if new_status == "deployed" else None

    save_firefighter(firefighter)

    return jsonify({
        "message": "Firefighter status updated successfully.",
        "firefighter": _serialize_firefighter(firefighter)
    }), 200
