from datetime import date, datetime, time, timedelta
from decimal import Decimal, InvalidOperation

from models.show import (
    cancel_show,
    count_show_bookings,
    create_show,
    get_all_shows,
    get_overlapping_shows,
    get_show_by_id,
    movie_exists,
    screen_exists,
    update_show,
)
from services.theatre_service import ServiceError, _parse_positive_int

VALID_SHOW_STATUSES = {"scheduled", "cancelled", "completed"}


def _parse_date(value):
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if not isinstance(value, str) or not value.strip():
        raise ServiceError("Invalid show_date: expected YYYY-MM-DD.", 400)
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError:
        raise ServiceError("Invalid show_date: expected YYYY-MM-DD.", 400)


def _parse_time(value, field_name):
    if isinstance(value, time):
        return value
    if isinstance(value, timedelta):
        total_seconds = int(value.total_seconds())
        if total_seconds < 0:
            raise ServiceError(f"Invalid {field_name}: expected HH:MM or HH:MM:SS.", 400)
        hours, remainder = divmod(total_seconds, 3600)
        minutes, seconds = divmod(remainder, 60)
        if hours >= 24:
            return time(23, 59, 59)
        return time(hours, minutes, seconds)
    if not isinstance(value, str) or not value.strip():
        raise ServiceError(f"Invalid {field_name}: expected HH:MM or HH:MM:SS.", 400)
    raw = value.strip()
    for fmt in ("%H:%M:%S", "%H:%M"):
        try:
            return datetime.strptime(raw, fmt).time()
        except ValueError:
            continue
    raise ServiceError(f"Invalid {field_name}: expected HH:MM or HH:MM:SS.", 400)


def _parse_price(value):
    if value is None or isinstance(value, bool):
        raise ServiceError("Invalid ticket_price: must be a positive number.", 400)
    try:
        price = Decimal(str(value).strip())
    except (InvalidOperation, ValueError):
        raise ServiceError("Invalid ticket_price: must be a valid number.", 400)
    if price <= 0:
        raise ServiceError("Invalid ticket_price: must be greater than 0.", 400)
    return price.quantize(Decimal("0.01"))


def _is_past_show(show_date_val, end_time_val):
    now = datetime.now()
    if show_date_val < now.date():
        return True
    if show_date_val == now.date() and end_time_val is not None and end_time_val <= now.time():
        return True
    return False


def _serialize_show(show):
    if not show:
        return show
    item = dict(show)
    show_date_val = _parse_date(item["show_date"]) if item.get("show_date") is not None else None
    end_time_val = (
        _parse_time(item["end_time"], "end_time") if item.get("end_time") is not None else None
    )
    item["is_past"] = (
        _is_past_show(show_date_val, end_time_val)
        if show_date_val is not None
        else False
    )

    for key in ("show_date", "start_time", "end_time", "created_at"):
        if item.get(key) is not None and not isinstance(item[key], str):
            item[key] = str(item[key])
    if item.get("ticket_price") is not None:
        item["ticket_price"] = str(item["ticket_price"])
    return item


def list_shows(
    movie_id=None,
    screen_id=None,
    show_date=None,
    status=None,
    include_past=False,
):
    parsed_movie_id = _parse_positive_int(movie_id, "movie_id") if movie_id is not None else None
    parsed_screen_id = _parse_positive_int(screen_id, "screen_id") if screen_id is not None else None
    parsed_date = _parse_date(show_date).isoformat() if show_date is not None else None
    parsed_status = None
    if status is not None:
        if status not in VALID_SHOW_STATUSES:
            raise ServiceError(
                "Invalid status: must be scheduled, cancelled, or completed.",
                400,
            )
        parsed_status = status

    rows = get_all_shows(
        movie_id=parsed_movie_id,
        screen_id=parsed_screen_id,
        show_date=parsed_date,
        status=parsed_status,
    )
    serialized = [_serialize_show(r) for r in rows]
    if include_past:
        return serialized
    return [row for row in serialized if not row["is_past"]]


def fetch_show(show_id):
    sid = _parse_positive_int(show_id, "show_id")
    show = get_show_by_id(sid)
    if not show:
        raise ServiceError("Show not found.", 404)
    return _serialize_show(show)


def schedule_show(payload):
    if not isinstance(payload, dict):
        raise ServiceError("Request body must be a JSON object.", 400)

    movie_id = _parse_positive_int(payload.get("movie_id"), "movie_id")
    screen_id = _parse_positive_int(payload.get("screen_id"), "screen_id")
    show_date_val = _parse_date(payload.get("show_date"))
    start_time_val = _parse_time(payload.get("start_time"), "start_time")
    end_time_val = _parse_time(payload.get("end_time"), "end_time")
    ticket_price = _parse_price(payload.get("ticket_price"))

    if end_time_val <= start_time_val:
        raise ServiceError("end_time must be later than start_time.", 400)

    status = payload.get("status", "scheduled")
    if status not in VALID_SHOW_STATUSES:
        raise ServiceError(
            "Invalid status: must be scheduled, cancelled, or completed.",
            400,
        )

    if not movie_exists(movie_id):
        raise ServiceError("Referenced movie not found.", 404)
    if not screen_exists(screen_id):
        raise ServiceError("Referenced screen not found.", 404)

    start_str = start_time_val.strftime("%H:%M:%S")
    end_str = end_time_val.strftime("%H:%M:%S")
    date_str = show_date_val.isoformat()

    if status != "cancelled":
        overlaps = get_overlapping_shows(screen_id, date_str, start_str, end_str)
        if overlaps:
            raise ServiceError(
                "Show time overlaps with an existing scheduled show on this screen.",
                409,
            )

    created = create_show(
        {
            "movie_id": movie_id,
            "screen_id": screen_id,
            "show_date": date_str,
            "start_time": start_str,
            "end_time": end_str,
            "ticket_price": ticket_price,
            "status": status,
        }
    )
    return _serialize_show(created)


def reschedule_show(show_id, payload):
    sid = _parse_positive_int(show_id, "show_id")
    if not isinstance(payload, dict) or not payload:
        raise ServiceError("Request body must be a non-empty JSON object.", 400)

    existing = get_show_by_id(sid)
    if not existing:
        raise ServiceError("Show not found.", 404)

    updates = {}

    if "movie_id" in payload:
        movie_id = _parse_positive_int(payload["movie_id"], "movie_id")
        if not movie_exists(movie_id):
            raise ServiceError("Referenced movie not found.", 404)
        updates["movie_id"] = movie_id

    screen_id_val = existing["screen_id"]
    if "screen_id" in payload:
        screen_id_val = _parse_positive_int(payload["screen_id"], "screen_id")
        if not screen_exists(screen_id_val):
            raise ServiceError("Referenced screen not found.", 404)
        updates["screen_id"] = screen_id_val

    show_date_val = (
        _parse_date(payload["show_date"])
        if "show_date" in payload
        else _parse_date(existing["show_date"])
    )
    start_time_val = (
        _parse_time(payload["start_time"], "start_time")
        if "start_time" in payload
        else _parse_time(existing["start_time"], "start_time")
    )
    end_time_val = (
        _parse_time(payload["end_time"], "end_time")
        if "end_time" in payload
        else _parse_time(existing["end_time"], "end_time")
    )

    schedule_changed = any(k in payload for k in ("screen_id", "show_date", "start_time", "end_time"))
    if schedule_changed:
        if end_time_val <= start_time_val:
            raise ServiceError("end_time must be later than start_time.", 400)
        if "show_date" in payload:
            updates["show_date"] = show_date_val.isoformat()
        if "start_time" in payload:
            updates["start_time"] = start_time_val.strftime("%H:%M:%S")
        if "end_time" in payload:
            updates["end_time"] = end_time_val.strftime("%H:%M:%S")

    if "ticket_price" in payload:
        updates["ticket_price"] = _parse_price(payload["ticket_price"])

    next_status = existing["status"]
    if "status" in payload:
        status = payload["status"]
        if status not in VALID_SHOW_STATUSES:
            raise ServiceError(
                "Invalid status: must be scheduled, cancelled, or completed.",
                400,
            )
        updates["status"] = status
        next_status = status

    if not updates:
        raise ServiceError("No valid fields provided for update.", 400)

    if next_status == "scheduled" and (schedule_changed or existing["status"] != "scheduled"):
        overlaps = get_overlapping_shows(
            screen_id_val,
            show_date_val.isoformat(),
            start_time_val.strftime("%H:%M:%S"),
            end_time_val.strftime("%H:%M:%S"),
            exclude_show_id=sid,
        )
        if overlaps:
            raise ServiceError(
                "Updated show time overlaps with another show on this screen.",
                409,
            )

    updated = update_show(sid, updates)
    if not updated:
        raise ServiceError("Show not found.", 404)
    return _serialize_show(updated)


def cancel_existing_show(show_id):
    sid = _parse_positive_int(show_id, "show_id")
    existing = get_show_by_id(sid)
    if not existing:
        raise ServiceError("Show not found.", 404)

    booking_count = count_show_bookings(sid)
    if booking_count > 0:
        raise ServiceError(
            f"Cannot cancel show with {booking_count} existing booking(s).",
            409,
        )

    cancelled = cancel_show(sid)
    return _serialize_show(cancelled)
