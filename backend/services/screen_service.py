from models.screen import (
    count_screen_seats,
    create_screen,
    deactivate_screen,
    get_all_screens,
    get_screen_by_id,
    get_screens_by_theatre_id,
    update_screen,
)
from models.theatre import get_theatre_by_id
from services.theatre_service import ServiceError, _parse_positive_int

VALID_SCREEN_TYPES = {"2D", "3D", "IMAX", "4DX"}
VALID_STATUSES = {"active", "inactive"}


def list_screens(include_inactive=False):
    return get_all_screens(include_inactive=bool(include_inactive))


def fetch_screen(screen_id):
    sid = _parse_positive_int(screen_id, "screen_id")
    screen = get_screen_by_id(sid)
    if not screen:
        raise ServiceError("Screen not found.", 404)
    return screen


def list_theatre_screens(theatre_id, include_inactive=False):
    tid = _parse_positive_int(theatre_id, "theatre_id")
    theatre = get_theatre_by_id(tid)
    if not theatre:
        raise ServiceError("Theatre not found.", 404)
    return get_screens_by_theatre_id(tid, include_inactive=bool(include_inactive))


def add_screen(payload):
    if not isinstance(payload, dict):
        raise ServiceError("Request body must be a JSON object.", 400)

    tid = _parse_positive_int(payload.get("theatre_id"), "theatre_id")
    theatre = get_theatre_by_id(tid)
    if not theatre:
        raise ServiceError("Referenced theatre not found.", 404)

    screen_name = payload.get("screen_name")
    if not isinstance(screen_name, str) or not screen_name.strip():
        raise ServiceError("Missing or empty required field: screen_name.", 400)

    total_seats = _parse_positive_int(payload.get("total_seats"), "total_seats")

    screen_type = payload.get("screen_type", "2D")
    if screen_type not in VALID_SCREEN_TYPES:
        raise ServiceError(
            "Invalid screen_type: must be one of 2D, 3D, IMAX, or 4DX.",
            400,
        )

    status = payload.get("status", "active")
    if status not in VALID_STATUSES:
        raise ServiceError("Invalid status: must be 'active' or 'inactive'.", 400)

    cleaned = {
        "theatre_id": tid,
        "screen_name": screen_name.strip(),
        "total_seats": total_seats,
        "screen_type": screen_type,
        "status": status,
    }
    return create_screen(cleaned)


def edit_screen(screen_id, payload):
    sid = _parse_positive_int(screen_id, "screen_id")
    if not isinstance(payload, dict) or not payload:
        raise ServiceError("Request body must be a non-empty JSON object.", 400)

    existing = get_screen_by_id(sid)
    if not existing:
        raise ServiceError("Screen not found.", 404)

    updates = {}

    if "screen_name" in payload:
        val = payload["screen_name"]
        if not isinstance(val, str) or not val.strip():
            raise ServiceError("Field 'screen_name' cannot be empty.", 400)
        updates["screen_name"] = val.strip()

    if "total_seats" in payload:
        updates["total_seats"] = _parse_positive_int(payload["total_seats"], "total_seats")

    if "screen_type" in payload:
        screen_type = payload["screen_type"]
        if screen_type not in VALID_SCREEN_TYPES:
            raise ServiceError(
                "Invalid screen_type: must be one of 2D, 3D, IMAX, or 4DX.",
                400,
            )
        updates["screen_type"] = screen_type

    if "status" in payload:
        status = payload["status"]
        if status not in VALID_STATUSES:
            raise ServiceError("Invalid status: must be 'active' or 'inactive'.", 400)
        if status == "inactive" and existing["status"] != "inactive":
            seat_count = count_screen_seats(sid)
            if seat_count > 0:
                raise ServiceError(
                    f"Cannot deactivate screen while {seat_count} seat(s) are linked.",
                    409,
                )
        updates["status"] = status

    if not updates:
        raise ServiceError("No valid fields provided for update.", 400)

    updated = update_screen(sid, updates)
    if not updated:
        raise ServiceError("Screen not found.", 404)
    return updated


def remove_screen(screen_id):
    sid = _parse_positive_int(screen_id, "screen_id")
    existing = get_screen_by_id(sid)
    if not existing:
        raise ServiceError("Screen not found.", 404)

    seat_count = count_screen_seats(sid)
    if seat_count > 0:
        raise ServiceError(
            f"Cannot deactivate screen while {seat_count} seat(s) are linked.",
            409,
        )

    return deactivate_screen(sid)
