from flask import Blueprint, jsonify, request
from routes.auth_guard import roles_required
from services.theatre_service import (
    ServiceError,
    add_theatre,
    edit_theatre,
    fetch_theatre,
    list_theatres,
    remove_theatre,
)

theatre_bp = Blueprint("theatre_bp", __name__, url_prefix="/api/theatres")


def _parse_include_inactive():
    raw = request.args.get("include_inactive", "false").strip().lower()
    return raw in {"1", "true", "yes"}


@theatre_bp.get("")
def get_theatres_route():
    try:
        include_inactive = _parse_include_inactive()
        theatres = list_theatres(include_inactive=include_inactive)
        return jsonify(
            {
                "status": "success",
                "message": "Theatres retrieved successfully.",
                "data": theatres,
            }
        ), 200
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to retrieve theatres due to a server error.",
            }
        ), 500


@theatre_bp.get("/<int:theatre_id>")
def get_theatre_route(theatre_id):
    try:
        theatre = fetch_theatre(theatre_id)
        return jsonify(
            {
                "status": "success",
                "message": "Theatre retrieved successfully.",
                "data": theatre,
            }
        ), 200
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to retrieve theatre due to a server error.",
            }
        ), 500


@theatre_bp.post("")
@roles_required("owner", "admin")
def create_theatre_route():
    try:
        payload = request.get_json(silent=True)
        theatre = add_theatre(payload)
        return jsonify(
            {
                "status": "success",
                "message": "Theatre created successfully.",
                "data": theatre,
            }
        ), 201
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to create theatre due to a server error.",
            }
        ), 500


@theatre_bp.put("/<int:theatre_id>")
@roles_required("owner", "admin")
def update_theatre_route(theatre_id):
    try:
        payload = request.get_json(silent=True)
        theatre = edit_theatre(theatre_id, payload)
        return jsonify(
            {
                "status": "success",
                "message": "Theatre updated successfully.",
                "data": theatre,
            }
        ), 200
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to update theatre due to a server error.",
            }
        ), 500


@theatre_bp.delete("/<int:theatre_id>")
@roles_required("owner", "admin")
def delete_theatre_route(theatre_id):
    try:
        theatre = remove_theatre(theatre_id)
        return jsonify(
            {
                "status": "success",
                "message": "Theatre deactivated successfully.",
                "data": theatre,
            }
        ), 200
    except ServiceError as exc:
        return jsonify({"status": "error", "message": exc.message}), exc.status_code
    except RuntimeError:
        return jsonify(
            {
                "status": "error",
                "message": "Failed to deactivate theatre due to a server error.",
            }
        ), 500
