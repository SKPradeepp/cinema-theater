from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import (
    jwt_required,
    get_jwt_identity,
    create_access_token
)

from services.auth_service import (
    AuthError,
    register_user,
    login_user,
    fetch_user_profile
)


auth_bp = Blueprint(
    "auth",
    __name__,
    url_prefix="/api/auth"
)


# Register a new customer
@auth_bp.route("/register", methods=["POST"])
def register():
    try:
        data = request.get_json(silent=True)
        user = register_user(data)

        return jsonify({
            "status": "success",
            "message": "User registered successfully.",
            "data": user
        }), 201

    except AuthError as error:
        return jsonify({
            "status": "error",
            "message": error.message
        }), error.status_code

    except Exception:
        current_app.logger.exception("Registration failed")

        return jsonify({
            "status": "error",
            "message": "Registration failed."
        }), 500


# Login
@auth_bp.route("/login", methods=["POST"])
def login():
    try:
        data = request.get_json(silent=True)
        result = login_user(data)

        return jsonify({
            "status": "success",
            "message": "Login successful.",
            "data": result
        }), 200

    except AuthError as error:
        return jsonify({
            "status": "error",
            "message": error.message
        }), error.status_code

    except Exception:
        current_app.logger.exception("Login failed")

        return jsonify({
            "status": "error",
            "message": "Login failed."
        }), 500


# Get authenticated user profile
@auth_bp.route("/profile", methods=["GET"])
@jwt_required()
def profile():
    try:
        user_id = int(get_jwt_identity())
        user = fetch_user_profile(user_id)

        return jsonify({
            "status": "success",
            "message": "Profile retrieved successfully.",
            "data": user
        }), 200

    except AuthError as error:
        return jsonify({
            "status": "error",
            "message": error.message
        }), error.status_code

    except Exception:
        current_app.logger.exception("Profile retrieval failed")

        return jsonify({
            "status": "error",
            "message": "Profile retrieval failed."
        }), 500


# Generate a new access token
@auth_bp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    try:
        user_id = get_jwt_identity()

        user = fetch_user_profile(int(user_id))
        role = user.get("role") if isinstance(user, dict) else getattr(user, "role", None)
        additional_claims = {"role": role} if role else {}

        access_token = create_access_token(
            identity=user_id,
            additional_claims=additional_claims
        )

        return jsonify({
            "status": "success",
            "message": "Access token refreshed successfully.",
            "data": {
                "access_token": access_token
            }
        }), 200

    except AuthError as error:
        return jsonify({
            "status": "error",
            "message": error.message
        }), error.status_code

    except Exception:
        current_app.logger.exception("Token refresh failed")

        return jsonify({
            "status": "error",
            "message": "Token refresh failed."
        }), 500