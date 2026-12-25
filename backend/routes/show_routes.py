from flask import Blueprint, jsonify, request
from routes.auth_guard import roles_required

from services.show_service import (
    cancel_existing_show,
    fetch_show,
    list_shows,
    reschedule_show,
    schedule_show,
)
from services.theatre_service import ServiceError

show_bp = Blueprint("show_bp", __name__, url_prefix="/api/shows")


def _parse_bool_arg(name, default=False):
    raw = request.args.get(name)
    if raw is None:
        return default
    val = raw.strip().lower()
    if val in ("1", "true", "yes", "on"):
        return True
    if val in ("0", "false", "no", "off"):
        return False
    raise ServiceError(f"Invalid {name}: expected true or false.", 400)


@show_bp.get("")
def get_shows_route():
    try:
        movie_id = request.args.get("movie_id")
        screen_id = request.args.get("screen_id")
        show_date = request.args.get("show_date")
        status = request.args.get("status")
        include_past = _parse_bool_arg("include_past", default=False)

        shows = list_shows(
            movie_id=movie_id,
            screen_id=screen_id,
            show_date=show_date,
            status=status,
            include_past=include_past,
        )
        return jsonify(
            {
                "status": "success",
                "message": "Shows retrieved successfully.",
                "data": shows,
            }
        ), 200
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to retrieve shows due to a server error.",
            }
        ), 500


@show_bp.get("/<int:show_id>")
def get_show_route(show_id):
    try:
        show = fetch_show(show_id)
        return jsonify(
            {
                "status": "success",
                "message": "Show retrieved successfully.",
                "data": show,
            }
        ), 200
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to retrieve show due to a server error.",
            }
        ), 500


@show_bp.post("")
@roles_required("owner", "admin")
def create_show_route():
    try:
        payload = request.get_json(silent=True)
        show = schedule_show(payload)
        return jsonify(
            {
                "status": "success",
                "message": "Show scheduled successfully.",
                "data": show,
            }
        ), 201
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to schedule show due to a server error.",
            }
        ), 500


@show_bp.put("/<int:show_id>")
@roles_required("owner", "admin")
def update_show_route(show_id):
    try:
        payload = request.get_json(silent=True)
        show = reschedule_show(show_id, payload)
        return jsonify(
            {
                "status": "success",
                "message": "Show updated successfully.",
                "data": show,
            }
        ), 200
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to update show due to a server error.",
            }
        ), 500


@show_bp.delete("/<int:show_id>")
@roles_required("owner", "admin")
def delete_show_route(show_id):
    try:
        show = cancel_existing_show(show_id)
        return jsonify(
            {
                "status": "success",
                "message": "Show cancelled successfully.",
                "data": show,
            }
        ), 200
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to cancel show due to a server error.",
            }
        ), 500
