from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from services.auth_service import AuthError, fetch_user_profile
from services.booking_service import (
    cancel_ticket_booking,
    create_ticket_booking,
    fetch_booking,
    get_seat_availability,
)
from services.theatre_service import ServiceError

booking_bp = Blueprint("booking_bp", __name__)


def _get_current_user_and_role():
    user_id = int(get_jwt_identity())
    try:
        user = fetch_user_profile(user_id)
    except (AuthError, TypeError, ValueError):
        return user_id, None
    role = user.get("role") if isinstance(user, dict) else getattr(user, "role", None)
    return user_id, role


def _booking_owner_id(booking):
    if not isinstance(booking, dict):
        return None
    if booking.get("user_id") is not None:
        return int(booking["user_id"])
    nested = booking.get("booking")
    if isinstance(nested, dict) and nested.get("user_id") is not None:
        return int(nested["user_id"])
    return None


@booking_bp.get("/api/shows/<int:show_id>/seats")
def get_show_seats_route(show_id):
    try:
        availability = get_seat_availability(show_id)
        return jsonify(
            {
                "status": "success",
                "message": "Seat availability retrieved successfully.",
                "data": availability,
            }
        ), 200
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to retrieve seat availability due to a server error.",
            }
        ), 500


@booking_bp.post("/api/bookings")
@jwt_required()
def create_booking_route():
    try:
        payload = request.get_json(silent=True) or {}
        if isinstance(payload, dict):
            payload = dict(payload)
            payload["user_id"] = int(get_jwt_identity())
        booking = create_ticket_booking(payload)
        return jsonify(
            {
                "status": "success",
                "message": "Booking created successfully.",
                "data": booking,
            }
        ), 201
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to create booking due to a server error.",
            }
        ), 500


@booking_bp.get("/api/bookings/<int:booking_id>")
@jwt_required()
def get_booking_route(booking_id):
    try:
        current_user_id, role = _get_current_user_and_role()
        booking = fetch_booking(booking_id)
        owner_id = _booking_owner_id(booking)
        if owner_id is not None and owner_id != current_user_id and role not in ("owner", "admin"):
            return jsonify({"status": "error", "message": "Forbidden: not your booking."}), 403

        return jsonify(
            {
                "status": "success",
                "message": "Booking retrieved successfully.",
                "data": booking,
            }
        ), 200
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to retrieve booking due to a server error.",
            }
        ), 500


@booking_bp.delete("/api/bookings/<int:booking_id>")
@jwt_required()
def cancel_booking_route(booking_id):
    try:
        current_user_id, role = _get_current_user_and_role()
        existing = fetch_booking(booking_id)
        owner_id = _booking_owner_id(existing)
        if owner_id is not None and owner_id != current_user_id and role not in ("owner", "admin"):
            return jsonify({"status": "error", "message": "Forbidden: not your booking."}), 403

        booking = cancel_ticket_booking(booking_id)
        return jsonify(
            {
                "status": "success",
                "message": "Booking cancelled successfully.",
                "data": booking,
            }
        ), 200
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to cancel booking due to a server error.",
            }
        ), 500
