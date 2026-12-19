from mysql.connector import Error
from database import get_connection


def get_seats_by_screen_id(screen_id, include_inactive=False):
    """Retrieve seats for a screen ordered by row and seat number."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        if include_inactive:
            query = """
                SELECT seat_id, screen_id, row_label, seat_number, seat_type, status
                FROM seats
                WHERE screen_id = %s
                ORDER BY row_label ASC, seat_number ASC
            """
            cursor.execute(query, (screen_id,))
        else:
            query = """
                SELECT seat_id, screen_id, row_label, seat_number, seat_type, status
                FROM seats
                WHERE screen_id = %s AND status = %s
                ORDER BY row_label ASC, seat_number ASC
            """
            cursor.execute(query, (screen_id, "active"))

        return cursor.fetchall()
    except Error as exc:
        raise RuntimeError(
            f"Database error while fetching seats for screen {screen_id}: {exc}"
        ) from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def get_seat_by_id(seat_id):
    """Retrieve a single seat by seat_id."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT seat_id, screen_id, row_label, seat_number, seat_type, status
            FROM seats
            WHERE seat_id = %s
        """
        cursor.execute(query, (seat_id,))
        return cursor.fetchone()
    except Error as exc:
        raise RuntimeError(f"Database error while fetching seat {seat_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def count_seats_by_screen_id(screen_id):
    """Count total seats configured for a screen."""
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
            f"Database error while counting seats for screen {screen_id}: {exc}"
        ) from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()
def create_seats_bulk(seat_rows):
    """Insert multiple seat dictionaries in one transaction and return inserted count."""
    if not seat_rows:
        return 0

    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            INSERT INTO seats (screen_id, row_label, seat_number, seat_type, status)
            VALUES (%s, %s, %s, %s, %s)
        """
        params = [
            (
                row["screen_id"],
                row["row_label"],
                row["seat_number"],
                row.get("seat_type", "standard"),
                row.get("status", "active"),
            )
            for row in seat_rows
        ]
        cursor.executemany(query, params)
        conn.commit()
        return cursor.rowcount
    except Error as exc:
        if conn is not None and conn.is_connected():
            conn.rollback()
        raise RuntimeError(f"Database error while creating seats in bulk: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def update_seat(seat_id, data):
    """Update seat_type and/or status for a single seat and return the updated row."""
    allowed_fields = ("seat_type", "status")
    assignments = []
    params = []

    for field in allowed_fields:
        if field in data:
            assignments.append(f"{field} = %s")
            params.append(data[field])

    if not assignments:
        return get_seat_by_id(seat_id)

    params.append(seat_id)

    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = f"UPDATE seats SET {', '.join(assignments)} WHERE seat_id = %s"
        cursor.execute(query, tuple(params))
        conn.commit()

        if cursor.rowcount == 0:
            return None
        return get_seat_by_id(seat_id)
    except Error as exc:
        if conn is not None and conn.is_connected():
            conn.rollback()
        raise RuntimeError(f"Database error while updating seat {seat_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def deactivate_seat(seat_id):
    """Soft-deactivate a seat by setting status to 'inactive'."""
    return update_seat(seat_id, {"status": "inactive"})
