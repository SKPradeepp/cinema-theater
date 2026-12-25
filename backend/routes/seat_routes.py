from flask import Blueprint, jsonify, request
from routes.auth_guard import roles_required

from services.seat_service import (
    edit_seat,
    fetch_seat,
    generate_screen_seats,
    list_screen_seats,
    remove_seat,
)
from services.theatre_service import ServiceError

seat_bp = Blueprint("seat_bp", __name__)


def _parse_include_inactive():
    raw = request.args.get("include_inactive", "false").strip().lower()
    return raw in {"1", "true", "yes"}


@seat_bp.get("/api/screens/<int:screen_id>/seats")
def get_screen_seats_route(screen_id):
    try:
        include_inactive = _parse_include_inactive()
        seats = list_screen_seats(screen_id, include_inactive=include_inactive)
        return jsonify(
            {
                "status": "success",
                "message": "Seats retrieved successfully.",
                "data": seats,
            }
        ), 200
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to retrieve seats due to a server error.",
            }
        ), 500


@seat_bp.post("/api/screens/<int:screen_id>/seats/generate")
@roles_required("owner", "admin")
def generate_screen_seats_route(screen_id):
    try:
        payload = request.get_json(silent=True)
        result = generate_screen_seats(screen_id, payload)
        return jsonify(
            {
                "status": "success",
                "message": "Seats generated successfully.",
                "data": result,
            }
        ), 201
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to generate seats due to a server error.",
            }
        ), 500


@seat_bp.get("/api/seats/<int:seat_id>")
def get_seat_route(seat_id):
    try:
        seat = fetch_seat(seat_id)
        return jsonify(
            {
                "status": "success",
                "message": "Seat retrieved successfully.",
                "data": seat,
            }
        ), 200
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to retrieve seat due to a server error.",
            }
        ), 500


@seat_bp.put("/api/seats/<int:seat_id>")
@roles_required("owner", "admin")
def update_seat_route(seat_id):
    try:
        payload = request.get_json(silent=True)
        seat = edit_seat(seat_id, payload)
        return jsonify(
            {
                "status": "success",
                "message": "Seat updated successfully.",
                "data": seat,
            }
        ), 200
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to update seat due to a server error.",
            }
        ), 500


@seat_bp.delete("/api/seats/<int:seat_id>")
@roles_required("owner", "admin")
def delete_seat_route(seat_id):
    try:
        seat = remove_seat(seat_id)
        return jsonify(
            {
                "status": "success",
                "message": "Seat deactivated successfully.",
                "data": seat,
            }
        ), 200
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to deactivate seat due to a server error.",
            }
        ), 500
