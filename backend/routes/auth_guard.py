from functools import wraps

from flask import jsonify
from flask_jwt_extended import get_jwt, get_jwt_identity, verify_jwt_in_request

from services.auth_service import AuthError, fetch_user_profile


def roles_required(*allowed_roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()

            claims = get_jwt()
            role = claims.get("role")

            if role is None:
                user_id = get_jwt_identity()
                try:
                    user = fetch_user_profile(int(user_id))
                except (AuthError, TypeError, ValueError):
                    return jsonify({
                        "status": "error",
                        "message": "Unauthorized."
                    }), 401

                role = user.get("role") if isinstance(user, dict) else getattr(user, "role", None)

            if role not in allowed_roles:
                return jsonify({
                    "status": "error",
                    "message": "Forbidden: owner or admin access required."
                }), 403

            return fn(*args, **kwargs)
        return wrapper
    return decorator
