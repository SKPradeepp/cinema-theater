from models.theatre import (
    count_theatre_screens,
    create_theatre,
    deactivate_theatre,
    get_all_theatres,
    get_theatre_by_id,
    update_theatre,
)

VALID_STATUSES = {"active", "inactive"}
REQUIRED_FIELDS = ("theatre_name", "address", "city", "state")


class ServiceError(Exception):
    """Domain error with an HTTP status code for route handlers."""

    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _parse_positive_int(value, field_name="id"):
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        raise ServiceError(f"Invalid {field_name}: must be a positive integer.", 400)
    if parsed <= 0:
        raise ServiceError(f"Invalid {field_name}: must be greater than 0.", 400)
    return parsed


def _clean_optional_str(value):
    if value is None:
        return None
    cleaned = str(value).strip()
    return cleaned if cleaned else None


def list_theatres(include_inactive=False):
    theatres = get_all_theatres(include_inactive=bool(include_inactive))
    return theatres


def fetch_theatre(theatre_id):
    tid = _parse_positive_int(theatre_id, "theatre_id")
    theatre = get_theatre_by_id(tid)
    if not theatre:
        raise ServiceError("Theatre not found.", 404)
    return theatre


def add_theatre(payload):
    if not isinstance(payload, dict):
        raise ServiceError("Request body must be a JSON object.", 400)

    cleaned = {}
    for field in REQUIRED_FIELDS:
        val = payload.get(field)
        if not isinstance(val, str) or not val.strip():
            raise ServiceError(f"Missing or empty required field: {field}.", 400)
        cleaned[field] = val.strip()

    cleaned["pincode"] = _clean_optional_str(payload.get("pincode"))
    cleaned["contact_number"] = _clean_optional_str(payload.get("contact_number"))
    cleaned["email"] = _clean_optional_str(payload.get("email"))

    status = payload.get("status", "active")
    if status not in VALID_STATUSES:
        raise ServiceError("Invalid status: must be 'active' or 'inactive'.", 400)
    cleaned["status"] = status

    return create_theatre(cleaned)


def edit_theatre(theatre_id, payload):
    tid = _parse_positive_int(theatre_id, "theatre_id")
    if not isinstance(payload, dict) or not payload:
        raise ServiceError("Request body must be a non-empty JSON object.", 400)

    existing = get_theatre_by_id(tid)
    if not existing:
        raise ServiceError("Theatre not found.", 404)

    updates = {}
    for field in REQUIRED_FIELDS:
        if field in payload:
            val = payload[field]
            if not isinstance(val, str) or not val.strip():
                raise ServiceError(f"Field '{field}' cannot be empty.", 400)
            updates[field] = val.strip()

    for opt_field in ("pincode", "contact_number", "email"):
        if opt_field in payload:
            updates[opt_field] = _clean_optional_str(payload[opt_field])

    if "status" in payload:
        status = payload["status"]
        if status not in VALID_STATUSES:
            raise ServiceError("Invalid status: must be 'active' or 'inactive'.", 400)
        if status == "inactive" and existing["status"] != "inactive":
            screen_count = count_theatre_screens(tid)
            if screen_count > 0:
                raise ServiceError(
                    f"Cannot deactivate theatre while {screen_count} screen(s) are linked.",
                    409,
                )
        updates["status"] = status

    if not updates:
        raise ServiceError("No valid fields provided for update.", 400)

    updated = update_theatre(tid, updates)
    if not updated:
        raise ServiceError("Theatre not found.", 404)
    return updated


def remove_theatre(theatre_id):
    tid = _parse_positive_int(theatre_id, "theatre_id")
    existing = get_theatre_by_id(tid)
    if not existing:
        raise ServiceError("Theatre not found.", 404)

    screen_count = count_theatre_screens(tid)
    if screen_count > 0:
        raise ServiceError(
            f"Cannot deactivate theatre while {screen_count} screen(s) are linked.",
            409,
        )

    return deactivate_theatre(tid)
