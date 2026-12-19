
from datetime import date
from decimal import Decimal, InvalidOperation

from mysql.connector import IntegrityError

from models.movie import (
    get_all_movies,
    get_movie_by_id,
    add_movie,
    update_movie,
    delete_movie,
    has_related_shows,
)


VALID_STATUSES = {"coming_soon", "now_showing", "ended"}

REQUIRED_FIELDS = ("title", "language", "duration")

STRING_FIELDS = {
    "title": 150,
    "language": 50,
    "description": 65535,
    "genre": 100,
    "certificate": 10,
    "poster_url": 500,
    "trailer_url": 500,
}

VALID_FIELDS = set(STRING_FIELDS) | {
    "duration", "release_date", "rating", "status"
}


class ServiceError(Exception):
    """Domain error with an HTTP status code."""

    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _parse_positive_int(value, field_name="id"):
    if isinstance(value, bool):
        raise ServiceError(f"Invalid {field_name}.", 400)

    if not isinstance(value, (int, str)):
        raise ServiceError(
            f"{field_name} must be a positive integer.", 400
        )

    try:
        parsed = int(value)
    except (TypeError, ValueError):
        raise ServiceError(
            f"{field_name} must be a positive integer.", 400
        )

    if parsed <= 0 or parsed > 2147483647:
        raise ServiceError(f"Invalid {field_name}.", 400)

    return parsed


def _validate_movie(payload):
    if not isinstance(payload, dict):
        raise ServiceError(
            "Request body must be a JSON object.", 400
        )

    cleaned = {}

    # Validate required fields
    for field in REQUIRED_FIELDS:
        if field not in payload or payload[field] is None:
            raise ServiceError(
                f"Missing required field: {field}.", 400
            )

    # Validate text fields
    for field, max_length in STRING_FIELDS.items():
        value = payload.get(field)

        if value is not None:
            if not isinstance(value, str):
                raise ServiceError(
                    f"{field} must be a string.", 400
                )

            value = value.strip() or None

        if field in REQUIRED_FIELDS and not value:
            raise ServiceError(
                f"{field} cannot be empty.", 400
            )

        if value is not None and len(value) > max_length:
            raise ServiceError(
                f"{field} exceeds maximum length.", 400
            )

        cleaned[field] = value

    # Validate duration
    cleaned["duration"] = _parse_positive_int(
        payload["duration"], "duration"
    )

    # Validate release date
    release_date = payload.get("release_date")

    if release_date is not None:
        try:
            if not isinstance(release_date, date):
                release_date = date.fromisoformat(release_date)
        except (TypeError, ValueError):
            raise ServiceError(
                "Invalid release_date. Use YYYY-MM-DD.", 400
            )

    cleaned["release_date"] = release_date

    # Validate rating
    rating = payload.get("rating")

    if rating is not None:
        try:
            rating = Decimal(str(rating))

            if not rating.is_finite() or not 0 <= rating <= 10:
                raise ValueError

            if rating != rating.quantize(Decimal("0.1")):
                raise ValueError

        except (InvalidOperation, ValueError):
            raise ServiceError(
                "Rating must be between 0 and 10 "
                "with at most one decimal place.", 400
            )

    cleaned["rating"] = rating

    # Validate status
    status = payload.get("status", "coming_soon")

    if not isinstance(status, str) or status not in VALID_STATUSES:
        raise ServiceError(
            "Invalid status. Use coming_soon, "
            "now_showing or ended.",
            400,
        )

    cleaned["status"] = status

    return cleaned


# Retrieve all movies
def list_movies():
    return get_all_movies()


# Retrieve a specific movie
def fetch_movie(movie_id):
    mid = _parse_positive_int(movie_id, "movie_id")

    movie = get_movie_by_id(mid)

    if not movie:
        raise ServiceError("Movie not found.", 404)

    return movie


# Create a new movie
def create_movie(payload):
    cleaned = _validate_movie(payload)

    movie_id = add_movie(cleaned)

    return fetch_movie(movie_id)


# Update an existing movie
def edit_movie(movie_id, payload):
    mid = _parse_positive_int(movie_id, "movie_id")

    if not isinstance(payload, dict) or not payload:
        raise ServiceError(
            "Request body must be a non-empty JSON object.",
            400,
        )

    existing = fetch_movie(mid)

    updates = {
        field: value
        for field, value in payload.items()
        if field in VALID_FIELDS
    }

    if not updates:
        raise ServiceError(
            "No valid fields provided for update.", 400
        )

    merged = {
        field: existing.get(field)
        for field in VALID_FIELDS
    }

    merged.update(updates)

    cleaned = _validate_movie(merged)

    update_movie(mid, cleaned)

    return fetch_movie(mid)


# Permanently delete a movie
def remove_movie(movie_id):
    mid = _parse_positive_int(movie_id, "movie_id")

    movie = fetch_movie(mid)

    if has_related_shows(mid):
        raise ServiceError(
            "Cannot delete movie while shows are linked.",
            409,
        )

    try:
        deleted = delete_movie(mid)

    except IntegrityError as exc:
        if exc.errno == 1451:
            raise ServiceError(
                "Cannot delete movie because related records exist.",
                409,
            ) from exc
        raise

    if not deleted:
        raise ServiceError("Movie not found.", 404)

    return movie
