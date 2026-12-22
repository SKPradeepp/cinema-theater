
from werkzeug.security import generate_password_hash, check_password_hash
from email_validator import validate_email, EmailNotValidError
from flask_jwt_extended import create_access_token, create_refresh_token
from mysql.connector import IntegrityError

from models.user import (
    create_user,
    get_user_by_email,
    get_user_by_id
)


class AuthError(Exception):
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


# Validate and normalize email
def normalize_email(email):
    if not isinstance(email, str):
        raise AuthError("Invalid email address.")

    try:
        result = validate_email(
            email.strip(),
            check_deliverability=False
        )

        return result.normalized.lower()

    except EmailNotValidError:
        raise AuthError("Invalid email address.")


# Register a customer
def register_user(data):
    if not isinstance(data, dict):
        raise AuthError("Invalid request data.")

    full_name = data.get("full_name", "")
    email = data.get("email", "")
    password = data.get("password", "")
    phone = data.get("phone")

    if not isinstance(full_name, str):
        raise AuthError("Invalid full name.")

    full_name = full_name.strip()

    if not full_name or len(full_name) > 100:
        raise AuthError("Full name must contain 1 to 100 characters.")

    email = normalize_email(email)

    if len(email) > 100:
        raise AuthError("Email address is too long.")

    if not isinstance(password, str):
        raise AuthError("Invalid password.")

    if len(password) < 8 or len(password) > 128:
        raise AuthError(
            "Password must contain 8 to 128 characters."
        )

    if phone is not None:
        if not isinstance(phone, str):
            raise AuthError("Invalid phone number.")

        phone = phone.strip() or None

        if phone and len(phone) > 15:
            raise AuthError("Phone number is too long.")

    if get_user_by_email(email):
        raise AuthError("Email is already registered.", 409)

    hashed_password = generate_password_hash(
        password,
        method="pbkdf2:sha256:600000"
    )

    user_data = {
        "full_name": full_name,
        "email": email,
        "password": hashed_password,
        "phone": phone
    }

    try:
        user_id = create_user(user_data)

    except IntegrityError as error:
        if error.errno == 1062:
            raise AuthError(
                "Email is already registered.", 409
            ) from error

        raise

    return get_user_by_id(user_id)


# Authenticate a user
def login_user(data):
    if not isinstance(data, dict):
        raise AuthError("Invalid request data.")

    email = normalize_email(data.get("email", ""))
    password = data.get("password", "")

    if not isinstance(password, str):
        raise AuthError("Invalid email or password.", 401)

    if not password or len(password) > 128:
        raise AuthError("Invalid email or password.", 401)

    user = get_user_by_email(email)

    if not user:
        raise AuthError("Invalid email or password.", 401)

    if not check_password_hash(user["password"], password):
        raise AuthError("Invalid email or password.", 401)

    access_token = create_access_token(
        identity=str(user["user_id"])
    )

    refresh_token = create_refresh_token(
        identity=str(user["user_id"])
    )

    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "user": get_user_by_id(user["user_id"])
    }


# Retrieve authenticated user profile
def fetch_user_profile(user_id):
    user = get_user_by_id(user_id)

    if not user:
        raise AuthError("User not found.", 404)

    return user
