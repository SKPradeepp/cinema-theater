from flask import Blueprint, jsonify, request

from services.booking_service import (
    cancel_ticket_booking,
    create_ticket_booking,
    fetch_booking,
    get_seat_availability,
)
from services.theatre_service import ServiceError

booking_bp = Blueprint("booking_bp", __name__)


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
def create_booking_route():
    try:
        payload = request.get_json(silent=True)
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
def get_booking_route(booking_id):
    try:
        booking = fetch_booking(booking_id)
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
def cancel_booking_route(booking_id):
    try:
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
