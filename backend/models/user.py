
from database import get_connection


# Create a new customer account
def create_user(data):
    connection = get_connection()
    cursor = None

    try:
        cursor = connection.cursor()

        query = """
            INSERT INTO users
            (full_name, email, password, phone, role)
            VALUES (%s, %s, %s, %s, %s)
        """

        values = (
            data["full_name"],
            data["email"],
            data["password"],
            data.get("phone"),
            "customer"
        )

        cursor.execute(query, values)
        user_id = cursor.lastrowid

        connection.commit()

        return user_id

    except Exception:
        connection.rollback()
        raise

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


# Find a user by email for authentication
def get_user_by_email(email):
    connection = get_connection()
    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT user_id, full_name, email, password,
                   phone, role, created_at
            FROM users
            WHERE email = %s
        """

        cursor.execute(query, (email,))

        return cursor.fetchone()

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


# Retrieve user profile without password
def get_user_by_id(user_id):
    connection = get_connection()
    cursor = None

    try:
        cursor = connection.cursor(dictionary=True)

        query = """
            SELECT user_id, full_name, email,
                   phone, role, created_at
            FROM users
            WHERE user_id = %s
        """

        cursor.execute(query, (user_id,))

        return cursor.fetchone()

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()


# Update a user's hashed password
def update_password(user_id, hashed_password):
    connection = get_connection()
    cursor = None

    try:
        cursor = connection.cursor()

        query = """
            UPDATE users
            SET password = %s
            WHERE user_id = %s
        """

        cursor.execute(query, (hashed_password, user_id))

        updated = cursor.rowcount > 0

        connection.commit()

        return updated

    except Exception:
        connection.rollback()
        raise

    finally:
        if cursor is not None:
            cursor.close()
        connection.close()
