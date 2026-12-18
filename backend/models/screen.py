from mysql.connector import Error
from database import get_connection


def get_all_screens(include_inactive=False):
    """Retrieve screens from the database using parameterized SQL."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        if include_inactive:
            query = """
                SELECT screen_id, theatre_id, screen_name, total_seats, screen_type, status
                FROM screens
                ORDER BY screen_id ASC
            """
            cursor.execute(query)
        else:
            query = """
                SELECT screen_id, theatre_id, screen_name, total_seats, screen_type, status
                FROM screens
                WHERE status = %s
                ORDER BY screen_id ASC
            """
            cursor.execute(query, ("active",))

        return cursor.fetchall()
    except Error as exc:
        raise RuntimeError(f"Database error while fetching screens: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def get_screen_by_id(screen_id):
    """Retrieve a single screen by screen_id."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT screen_id, theatre_id, screen_name, total_seats, screen_type, status
            FROM screens
            WHERE screen_id = %s
        """
        cursor.execute(query, (screen_id,))
        return cursor.fetchone()
    except Error as exc:
        raise RuntimeError(f"Database error while fetching screen {screen_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def get_screens_by_theatre_id(theatre_id, include_inactive=False):
    """Retrieve all screens belonging to a given theatre."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        if include_inactive:
            query = """
                SELECT screen_id, theatre_id, screen_name, total_seats, screen_type, status
                FROM screens
                WHERE theatre_id = %s
                ORDER BY screen_id ASC
            """
            cursor.execute(query, (theatre_id,))
        else:
            query = """
                SELECT screen_id, theatre_id, screen_name, total_seats, screen_type, status
                FROM screens
                WHERE theatre_id = %s AND status = %s
                ORDER BY screen_id ASC
            """
            cursor.execute(query, (theatre_id, "active"))

        return cursor.fetchall()
    except Error as exc:
        raise RuntimeError(
            f"Database error while fetching screens for theatre {theatre_id}: {exc}"
        ) from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def create_screen(data):
    """Insert a new screen record and return the created row."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            INSERT INTO screens (theatre_id, screen_name, total_seats, screen_type, status)
            VALUES (%s, %s, %s, %s, %s)
        """
        params = (
            data["theatre_id"],
            data["screen_name"],
            data["total_seats"],
            data.get("screen_type", "2D"),
            data.get("status", "active"),
        )
        cursor.execute(query, params)
        conn.commit()

        return get_screen_by_id(cursor.lastrowid)
    except Error as exc:
        if conn is not None and conn.is_connected():
            conn.rollback()
        raise RuntimeError(f"Database error while creating screen: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def update_screen(screen_id, data):
    """Update allowed fields on a screen and return the updated row."""
    allowed_fields = ("screen_name", "total_seats", "screen_type", "status")
    assignments = []
    params = []

    for field in allowed_fields:
        if field in data:
            assignments.append(f"{field} = %s")
            params.append(data[field])

    if not assignments:
        return get_screen_by_id(screen_id)

    params.append(screen_id)

    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = f"UPDATE screens SET {', '.join(assignments)} WHERE screen_id = %s"
        cursor.execute(query, tuple(params))
        conn.commit()

        if cursor.rowcount == 0:
            return None
        return get_screen_by_id(screen_id)
    except Error as exc:
        if conn is not None and conn.is_connected():
            conn.rollback()
        raise RuntimeError(f"Database error while updating screen {screen_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def count_screen_seats(screen_id):
    """Count seats linked to a screen before deactivation/removal checks."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = "SELECT COUNT(*) AS seat_count FROM seats WHERE screen_id = %s"
        cursor.execute(query, (screen_id,))
        row = cursor.fetchone()
        return row["seat_count"] if row else 0
    except Error as exc:
        raise RuntimeError(
            f"Database error while checking seats for screen {screen_id}: {exc}"
        ) from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def deactivate_screen(screen_id):
    """Soft-deactivate a screen by setting status to 'inactive'."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = "UPDATE screens SET status = %s WHERE screen_id = %s"
        cursor.execute(query, ("inactive", screen_id))
        conn.commit()

        if cursor.rowcount == 0:
            return None
        return get_screen_by_id(screen_id)
    except Error as exc:
        if conn is not None and conn.is_connected():
            conn.rollback()
        raise RuntimeError(
            f"Database error while deactivating screen {screen_id}: {exc}"
        ) from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()
