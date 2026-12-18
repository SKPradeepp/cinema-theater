from mysql.connector import Error
from database import get_connection


def get_all_theatres(include_inactive=False):
    """Retrieve theatres from the database using parameterized SQL."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        if include_inactive:
            query = """
                SELECT
                    theatre_id,
                    theatre_name,
                    address,
                    city,
                    state,
                    pincode,
                    contact_number,
                    email,
                    status,
                    created_at
                FROM theatres
                ORDER BY theatre_id ASC
            """
            cursor.execute(query)
        else:
            query = """
                SELECT
                    theatre_id,
                    theatre_name,
                    address,
                    city,
                    state,
                    pincode,
                    contact_number,
                    email,
                    status,
                    created_at
                FROM theatres
                WHERE status = %s
                ORDER BY theatre_id ASC
            """
            cursor.execute(query, ("active",))

        return cursor.fetchall()
    except Error as exc:
        raise RuntimeError(f"Database error while fetching theatres: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def get_theatre_by_id(theatre_id):
    """Retrieve a single theatre by its theatre_id."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT
                theatre_id,
                theatre_name,
                address,
                city,
                state,
                pincode,
                contact_number,
                email,
                status,
                created_at
            FROM theatres
            WHERE theatre_id = %s
        """
        cursor.execute(query, (theatre_id,))
        return cursor.fetchone()
    except Error as exc:
        raise RuntimeError(f"Database error while fetching theatre {theatre_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def create_theatre(data):
    """Insert a new theatre record and return the newly created row."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            INSERT INTO theatres (
                theatre_name,
                address,
                city,
                state,
                pincode,
                contact_number,
                email,
                status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """
        params = (
            data["theatre_name"],
            data["address"],
            data["city"],
            data["state"],
            data.get("pincode"),
            data.get("contact_number"),
            data.get("email"),
            data.get("status", "active"),
        )
        cursor.execute(query, params)
        conn.commit()

        new_id = cursor.lastrowid
        return get_theatre_by_id(new_id)
    except Error as exc:
        if conn is not None and conn.is_connected():
            conn.rollback()
        raise RuntimeError(f"Database error while creating theatre: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def update_theatre(theatre_id, data):
    """Update allowed fields on an existing theatre and return the updated row."""
    allowed_fields = [
        "theatre_name",
        "address",
        "city",
        "state",
        "pincode",
        "contact_number",
        "email",
        "status",
    ]
    assignments = []
    params = []

    for field in allowed_fields:
        if field in data:
            assignments.append(f"{field} = %s")
            params.append(data[field])

    if not assignments:
        return get_theatre_by_id(theatre_id)

    params.append(theatre_id)

    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = f"""
            UPDATE theatres
            SET {", ".join(assignments)}
            WHERE theatre_id = %s
        """
        cursor.execute(query, tuple(params))
        conn.commit()

        if cursor.rowcount == 0:
            return None
        return get_theatre_by_id(theatre_id)
    except Error as exc:
        if conn is not None and conn.is_connected():
            conn.rollback()
        raise RuntimeError(f"Database error while updating theatre {theatre_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def count_theatre_screens(theatre_id):
    """Count screens linked to a theatre before deactivation or removal."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = "SELECT COUNT(*) AS screen_count FROM screens WHERE theatre_id = %s"
        cursor.execute(query, (theatre_id,))
        row = cursor.fetchone()
        return row["screen_count"] if row else 0
    except Error as exc:
        raise RuntimeError(f"Database error while checking screens for theatre {theatre_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def deactivate_theatre(theatre_id):
    """Soft-deactivate a theatre by setting status to 'inactive'."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            UPDATE theatres
            SET status = %s
            WHERE theatre_id = %s
        """
        cursor.execute(query, ("inactive", theatre_id))
        conn.commit()

        if cursor.rowcount == 0:
            return None
        return get_theatre_by_id(theatre_id)
    except Error as exc:
        if conn is not None and conn.is_connected():
            conn.rollback()
        raise RuntimeError(f"Database error while deactivating theatre {theatre_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()
