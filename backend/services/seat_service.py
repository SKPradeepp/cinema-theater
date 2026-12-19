import string

from models.screen import get_screen_by_id
from models.seat import (
    count_seats_by_screen_id,
    create_seats_bulk,
    deactivate_seat,
    get_seat_by_id,
    get_seats_by_screen_id,
    update_seat,
)
from services.theatre_service import ServiceError, _parse_positive_int

VALID_SEAT_TYPES = {"standard", "premium", "recliner"}
VALID_STATUSES = {"active", "inactive"}


def _build_row_labels(rows_input):
    """Accept either a list of row labels (e.g. ['A', 'B']) or an integer row count (e.g. 5)."""
    if isinstance(rows_input, int) and not isinstance(rows_input, bool):
        if rows_input <= 0 or rows_input > 26:
            raise ServiceError("rows must be an integer between 1 and 26.", 400)
        return list(string.ascii_uppercase[:rows_input])

    if isinstance(rows_input, list) and rows_input:
        labels = []
        seen = set()
        for item in rows_input:
            if not isinstance(item, str) or not item.strip():
                raise ServiceError("Each row label must be a non-empty string.", 400)
            label = item.strip().upper()[:5]
            if label in seen:
                raise ServiceError(f"Duplicate row label '{label}' in request.", 400)
            seen.add(label)
            labels.append(label)
        return labels

    raise ServiceError(
        "rows must be an integer (1-26) or a non-empty list of row labels.",
        400,
    )


def list_screen_seats(screen_id, include_inactive=False):
    sid = _parse_positive_int(screen_id, "screen_id")
    screen = get_screen_by_id(sid)
    if not screen:
        raise ServiceError("Screen not found.", 404)
    return get_seats_by_screen_id(sid, include_inactive=bool(include_inactive))


def fetch_seat(seat_id):
    seat_pk = _parse_positive_int(seat_id, "seat_id")
    seat = get_seat_by_id(seat_pk)
    if not seat:
        raise ServiceError("Seat not found.", 404)
    return seat


def generate_screen_seats(screen_id, payload):
    """Bulk-generate seats for a screen from row/column layout configuration."""
    sid = _parse_positive_int(screen_id, "screen_id")
    if not isinstance(payload, dict):
        raise ServiceError("Request body must be a JSON object.", 400)

    screen = get_screen_by_id(sid)
    if not screen:
        raise ServiceError("Screen not found.", 404)

    row_labels = _build_row_labels(payload.get("rows"))
    seats_per_row = _parse_positive_int(payload.get("seats_per_row"), "seats_per_row")

    default_seat_type = payload.get("seat_type", "standard")
    if default_seat_type not in VALID_SEAT_TYPES:
        raise ServiceError(
            "Invalid seat_type: must be standard, premium, or recliner.",
            400,
        )

    row_seat_types = payload.get("row_seat_types") or {}
    if not isinstance(row_seat_types, dict):
        raise ServiceError("row_seat_types must be an object mapping row to seat_type.", 400)

    normalized_row_types = {}
    for key, val in row_seat_types.items():
        if val not in VALID_SEAT_TYPES:
            raise ServiceError(
                f"Invalid seat_type '{val}' for row '{key}'.",
                400,
            )
        normalized_row_types[str(key).strip().upper()] = val

    planned_count = len(row_labels) * seats_per_row
    existing_count = count_seats_by_screen_id(sid)
    if existing_count + planned_count > screen["total_seats"]:
        raise ServiceError(
            f"Seat count exceeds screen capacity ({existing_count + planned_count} > {screen['total_seats']}).",
            409,
        )

    existing_seats = get_seats_by_screen_id(sid, include_inactive=True)
    existing_pairs = {(s["row_label"].upper(), s["seat_number"]) for s in existing_seats}

    seat_rows = []
    for row_label in row_labels:
        row_type = normalized_row_types.get(row_label, default_seat_type)
        for seat_num in range(1, seats_per_row + 1):
            if (row_label, seat_num) in existing_pairs:
                raise ServiceError(
                    f"Seat {row_label}{seat_num} already exists for screen {sid}.",
                    409,
                )
            seat_rows.append(
                {
                    "screen_id": sid,
                    "row_label": row_label,
                    "seat_number": seat_num,
                    "seat_type": row_type,
                    "status": "active",
                }
            )

    inserted = create_seats_bulk(seat_rows)
    return {
        "screen_id": sid,
        "inserted_count": inserted,
        "seats": get_seats_by_screen_id(sid, include_inactive=True),
    }


def edit_seat(seat_id, payload):
    seat_pk = _parse_positive_int(seat_id, "seat_id")
    if not isinstance(payload, dict) or not payload:
        raise ServiceError("Request body must be a non-empty JSON object.", 400)

    existing = get_seat_by_id(seat_pk)
    if not existing:
        raise ServiceError("Seat not found.", 404)

    updates = {}
    if "seat_type" in payload:
        seat_type = payload["seat_type"]
        if seat_type not in VALID_SEAT_TYPES:
            raise ServiceError(
                "Invalid seat_type: must be standard, premium, or recliner.",
                400,
            )
        updates["seat_type"] = seat_type

    if "status" in payload:
        status = payload["status"]
        if status not in VALID_STATUSES:
            raise ServiceError("Invalid status: must be 'active' or 'inactive'.", 400)
        updates["status"] = status

    if not updates:
        raise ServiceError("No valid fields provided for update.", 400)

    updated = update_seat(seat_pk, updates)
    if not updated:
        raise ServiceError("Seat not found.", 404)
    return updated


def remove_seat(seat_id):
    seat_pk = _parse_positive_int(seat_id, "seat_id")
    existing = get_seat_by_id(seat_pk)
    if not existing:
        raise ServiceError("Seat not found.", 404)
    return deactivate_seat(seat_pk)
