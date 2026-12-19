from decimal import Decimal
import uuid

from models.booking import (
    cancel_booking_transaction,
    create_booking_transaction,
    get_booking_by_id,
    get_booking_seats,
    get_show_pricing_info,
    get_show_seat_map,
    user_exists,
)
from services.theatre_service import ServiceError, _parse_positive_int

SEAT_PRICE_MULTIPLIERS = {
    "standard": Decimal("1.00"),
    "premium": Decimal("1.25"),
    "recliner": Decimal("1.60"),
}


def _serialize_booking_bundle(bundle):
    if not bundle:
        return bundle
    booking = dict(bundle["booking"])
    for key in ("created_at",):
        if booking.get(key) is not None and not isinstance(booking[key], str):
            booking[key] = str(booking[key])
    if booking.get("total_amount") is not None:
        booking["total_amount"] = str(booking["total_amount"])

    seats = []
    for seat in bundle["seats"]:
        item = dict(seat)
        if item.get("price") is not None:
            item["price"] = str(item["price"])
        seats.append(item)

    return {"booking": booking, "seats": seats}


def get_seat_availability(show_id):
    sid = _parse_positive_int(show_id, "show_id")
    show = get_show_pricing_info(sid)
    if not show:
        raise ServiceError("Show not found.", 404)

    base_price = Decimal(str(show["ticket_price"]))
    seat_map = get_show_seat_map(sid)

    formatted_seats = []
    summary = {"available": 0, "booked": 0, "unavailable": 0}
    for row in seat_map:
        seat_type = row["seat_type"]
        multiplier = SEAT_PRICE_MULTIPLIERS.get(seat_type, Decimal("1.00"))
        seat_price = (base_price * multiplier).quantize(Decimal("0.01"))
        status = row["availability"]
        if status in summary:
            summary[status] += 1

        formatted_seats.append(
            {
                "seat_id": row["seat_id"],
                "screen_id": row["screen_id"],
                "row_label": row["row_label"],
                "seat_number": row["seat_number"],
                "seat_type": seat_type,
                "seat_status": row["seat_status"],
                "availability": status,
                "price": str(seat_price),
            }
        )

    return {
        "show_id": sid,
        "theatre_id": show["theatre_id"],
        "screen_id": show["screen_id"],
        "show_date": str(show["show_date"]),
        "start_time": str(show["start_time"]),
        "end_time": str(show["end_time"]),
        "show_status": show["status"],
        "base_ticket_price": str(base_price.quantize(Decimal("0.01"))),
        "summary": summary,
        "seats": formatted_seats,
    }


def fetch_booking(booking_id):
    bid = _parse_positive_int(booking_id, "booking_id")
    booking = get_booking_by_id(bid)
    if not booking:
        raise ServiceError("Booking not found.", 404)
    seats = get_booking_seats(bid)
    return _serialize_booking_bundle({"booking": booking, "seats": seats})


def create_ticket_booking(payload):
    if not isinstance(payload, dict):
        raise ServiceError("Request body must be a JSON object.", 400)

    user_id = _parse_positive_int(payload.get("user_id"), "user_id")
    show_id = _parse_positive_int(payload.get("show_id"), "show_id")

    raw_seat_ids = payload.get("seat_ids")
    if not isinstance(raw_seat_ids, list) or not raw_seat_ids:
        raise ServiceError("seat_ids must be a non-empty list of seat IDs.", 400)

    seat_ids = []
    seen = set()
    for raw_id in raw_seat_ids:
        seat_pk = _parse_positive_int(raw_id, "seat_id")
        if seat_pk in seen:
            raise ServiceError(f"Duplicate seat_id {seat_pk} in booking request.", 400)
        seen.add(seat_pk)
        seat_ids.append(seat_pk)

    if not user_exists(user_id):
        raise ServiceError("User not found.", 404)

    show = get_show_pricing_info(show_id)
    if not show:
        raise ServiceError("Show not found.", 404)
    if show["status"] != "scheduled":
        raise ServiceError(
            f"Cannot book tickets for a show with status '{show['status']}'.",
            409,
        )

    seat_map = get_show_seat_map(show_id)
    seat_lookup = {row["seat_id"]: row for row in seat_map}

    base_price = Decimal(str(show["ticket_price"]))
    seat_prices = []
    for seat_pk in seat_ids:
        seat = seat_lookup.get(seat_pk)
        if not seat:
            raise ServiceError(
                f"Seat {seat_pk} does not belong to show {show_id}'s screen.",
                400,
            )
        if seat["seat_status"] != "active":
            raise ServiceError(f"Seat {seat_pk} is inactive and cannot be booked.", 409)
        if seat["availability"] != "available":
            raise ServiceError(f"Seat {seat_pk} is already booked.", 409)

        multiplier = SEAT_PRICE_MULTIPLIERS.get(seat["seat_type"], Decimal("1.00"))
        price = (base_price * multiplier).quantize(Decimal("0.01"))
        seat_prices.append((seat_pk, price))

    booking_reference = f"CB-{uuid.uuid4().hex[:10].upper()}"

    try:
        bundle = create_booking_transaction(
            booking_reference=booking_reference,
            user_id=user_id,
            show_id=show_id,
            seat_prices=seat_prices,
            booking_status="pending",
        )
    except ValueError as exc:
        raise ServiceError(str(exc), 409) from exc

    return _serialize_booking_bundle(bundle)


def cancel_ticket_booking(booking_id):
    bid = _parse_positive_int(booking_id, "booking_id")
    existing = get_booking_by_id(bid)
    if not existing:
        raise ServiceError("Booking not found.", 404)
    if existing["booking_status"] == "cancelled":
        raise ServiceError("Booking is already cancelled.", 409)

    bundle = cancel_booking_transaction(bid)
    if not bundle:
        raise ServiceError("Booking could not be cancelled.", 409)
    return _serialize_booking_bundle(bundle)
