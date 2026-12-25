from functools import wraps

from flask import Blueprint, jsonify, request, current_app
from flask_jwt_extended import get_jwt, get_jwt_identity, verify_jwt_in_request
from mysql.connector import Error

from services.movie_service import (
    ServiceError,
    list_movies,
    fetch_movie,
    create_movie,
    edit_movie,
    remove_movie,
)

movie_bp = Blueprint(
    "movie_bp",
    __name__,
    url_prefix="/api/movies"
)


def roles_required(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()

            claims = get_jwt()
            role = claims.get("role")

            # Fallback if your JWT only stores `sub` (user_id) and not `role`
            if role is None:
                user_id = get_jwt_identity()
                # Replace with your actual user/auth lookup if needed, e.g. fetch_user_by_id(user_id)
                _ = user_id

            if role not in allowed_roles:
                return jsonify({
                    "status": "error",
                    "message": "Forbidden: owner or admin access required."
                }), 403

            return fn(*args, **kwargs)
        return wrapper
    return decorator


# Retrieve all movies (public)
@movie_bp.get("")
def get_movies_route():
    try:
        movies = list_movies()

        return jsonify({
            "status": "success",
            "message": "Movies retrieved successfully.",
            "data": movies
        }), 200

    except (RuntimeError, Error):
        current_app.logger.exception("Failed to retrieve movies")

        return jsonify({
            "status": "error",
            "message": "Failed to retrieve movies due to a server error."
        }), 500


# Retrieve a movie by ID (public)
@movie_bp.get("/<int:movie_id>")
def get_movie_route(movie_id):
    try:
        movie = fetch_movie(movie_id)

        return jsonify({
            "status": "success",
            "message": "Movie retrieved successfully.",
            "data": movie
        }), 200

    except ServiceError as exc:
        return jsonify({
            "status": "error",
            "message": exc.message
        }), exc.status_code

    except (RuntimeError, Error):
        current_app.logger.exception("Failed to retrieve movie")

        return jsonify({
            "status": "error",
            "message": "Failed to retrieve movie due to a server error."
        }), 500


# Create a new movie (owner/admin only)
@movie_bp.post("")
@roles_required("owner", "admin")
def create_movie_route():
    try:
        payload = request.get_json(silent=True)

        movie = create_movie(payload)

        return jsonify({
            "status": "success",
            "message": "Movie created successfully.",
            "data": movie
        }), 201

    except ServiceError as exc:
        return jsonify({
            "status": "error",
            "message": exc.message
        }), exc.status_code

    except (RuntimeError, Error):
        current_app.logger.exception("Failed to create movie")

        return jsonify({
            "status": "error",
            "message": "Failed to create movie due to a server error."
        }), 500


# Update an existing movie (owner/admin only)
@movie_bp.put("/<int:movie_id>")
@roles_required("owner", "admin")
def update_movie_route(movie_id):
    try:
        payload = request.get_json(silent=True)

        movie = edit_movie(movie_id, payload)

        return jsonify({
            "status": "success",
            "message": "Movie updated successfully.",
            "data": movie
        }), 200

    except ServiceError as exc:
        return jsonify({
            "status": "error",
            "message": exc.message
        }), exc.status_code

    except (RuntimeError, Error):
        current_app.logger.exception("Failed to update movie")

        return jsonify({
            "status": "error",
            "message": "Failed to update movie due to a server error."
        }), 500


# Permanently delete a movie (owner/admin only)
@movie_bp.delete("/<int:movie_id>")
@roles_required("owner", "admin")
def delete_movie_route(movie_id):
    try:
        movie = remove_movie(movie_id)

        return jsonify({
            "status": "success",
            "message": "Movie deleted successfully.",
            "data": movie
        }), 200

    except ServiceError as exc:
        return jsonify({
            "status": "error",
            "message": exc.message
        }), exc.status_code

    except (RuntimeError, Error):
        current_app.logger.exception("Failed to delete movie")

        return jsonify({
            "status": "error",
            "message": "Failed to delete movie due to a server error."
        }), 500