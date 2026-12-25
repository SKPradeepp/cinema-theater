from flask import Blueprint, jsonify, request
from routes.auth_guard import roles_required

from services.screen_service import (
    add_screen,
    edit_screen,
    fetch_screen,
    list_screens,
    list_theatre_screens,
    remove_screen,
)
from services.theatre_service import ServiceError

screen_bp = Blueprint("screen_bp", __name__)


def _parse_include_inactive():
    raw = request.args.get("include_inactive", "false").strip().lower()
    return raw in {"1", "true", "yes"}


@screen_bp.get("/api/screens")
def get_screens_route():
    try:
        include_inactive = _parse_include_inactive()
        screens = list_screens(include_inactive=include_inactive)
        return jsonify(
            {
                "status": "success",
                "message": "Screens retrieved successfully.",
                "data": screens,
            }
        ), 200
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to retrieve screens due to a server error.",
            }
        ), 500


@screen_bp.get("/api/screens/<int:screen_id>")
def get_screen_route(screen_id):
    try:
        screen = fetch_screen(screen_id)
        return jsonify(
            {
                "status": "success",
                "message": "Screen retrieved successfully.",
                "data": screen,
            }
        ), 200
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to retrieve screen due to a server error.",
            }
        ), 500


@screen_bp.get("/api/theatres/<int:theatre_id>/screens")
def get_theatre_screens_route(theatre_id):
    try:
        include_inactive = _parse_include_inactive()
        screens = list_theatre_screens(theatre_id, include_inactive=include_inactive)
        return jsonify(
            {
                "status": "success",
                "message": "Theatre screens retrieved successfully.",
                "data": screens,
            }
        ), 200
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to retrieve theatre screens due to a server error.",
            }
        ), 500


@screen_bp.post("/api/screens")
@roles_required("owner", "admin")
def create_screen_route():
    try:
        payload = request.get_json(silent=True)
        screen = add_screen(payload)
        return jsonify(
            {
                "status": "success",
                "message": "Screen created successfully.",
                "data": screen,
            }
        ), 201
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to create screen due to a server error.",
            }
        ), 500


@screen_bp.put("/api/screens/<int:screen_id>")
@roles_required("owner", "admin")
def update_screen_route(screen_id):
    try:
        payload = request.get_json(silent=True)
        screen = edit_screen(screen_id, payload)
        return jsonify(
            {
                "status": "success",
                "message": "Screen updated successfully.",
                "data": screen,
            }
        ), 200
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to update screen due to a server error.",
            }
        ), 500


@screen_bp.delete("/api/screens/<int:screen_id>")
@roles_required("owner", "admin")
def delete_screen_route(screen_id):
    try:
        screen = remove_screen(screen_id)
        return jsonify(
            {
                "status": "success",
                "message": "Screen deactivated successfully.",
                "data": screen,
            }
        ), 200
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to deactivate screen due to a server error.",
            }
        ), 500
