from mysql.connector import Error
from database import get_connection


def get_all_shows(movie_id=None, screen_id=None, show_date=None, status=None):
    """Retrieve shows with optional parameterized filters."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT
                sh.show_id,
                sh.movie_id,
                sh.screen_id,
                sc.theatre_id,
                sc.screen_name,
                sc.screen_type,
                sh.show_date,
                sh.start_time,
                sh.end_time,
                sh.ticket_price,
                sh.status,
                sh.created_at
            FROM shows sh
            JOIN screens sc ON sh.screen_id = sc.screen_id
            WHERE 1 = 1
        """
        params = []

        if movie_id is not None:
            query += " AND sh.movie_id = %s"
            params.append(movie_id)
        if screen_id is not None:
            query += " AND sh.screen_id = %s"
            params.append(screen_id)
        if show_date is not None:
            query += " AND sh.show_date = %s"
            params.append(show_date)
        if status is not None:
            query += " AND sh.status = %s"
            params.append(status)

        query += " ORDER BY sh.show_date ASC, sh.start_time ASC, sh.show_id ASC"
        cursor.execute(query, tuple(params))
        return cursor.fetchall()
    except Error as exc:
        raise RuntimeError(f"Database error while fetching shows: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def get_show_by_id(show_id):
    """Retrieve a single show by show_id."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT
                sh.show_id,
                sh.movie_id,
                sh.screen_id,
                sc.theatre_id,
                sc.screen_name,
                sc.screen_type,
                sh.show_date,
                sh.start_time,
                sh.end_time,
                sh.ticket_price,
                sh.status,
                sh.created_at
            FROM shows sh
            JOIN screens sc ON sh.screen_id = sc.screen_id
            WHERE sh.show_id = %s
        """
        cursor.execute(query, (show_id,))
        return cursor.fetchone()
    except Error as exc:
        raise RuntimeError(f"Database error while fetching show {show_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def get_overlapping_shows(screen_id, show_date, start_time, end_time, exclude_show_id=None):
    """Find non-cancelled shows on the same screen and date whose time ranges overlap."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT show_id, movie_id, screen_id, show_date, start_time, end_time, status
            FROM shows
            WHERE screen_id = %s
              AND show_date = %s
              AND status != 'cancelled'
              AND start_time < %s
              AND end_time > %s
        """
        params = [screen_id, show_date, end_time, start_time]

        if exclude_show_id is not None:
            query += " AND show_id != %s"
            params.append(exclude_show_id)

        cursor.execute(query, tuple(params))
        return cursor.fetchall()
    except Error as exc:
        raise RuntimeError(
            f"Database error while checking show overlaps for screen {screen_id}: {exc}"
        ) from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def movie_exists(movie_id):
    """Check whether a movie_id exists in the movies table."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM movies WHERE movie_id = %s LIMIT 1", (movie_id,))
        return cursor.fetchone() is not None
    except Error as exc:
        raise RuntimeError(f"Database error while verifying movie {movie_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def screen_exists(screen_id):
    """Check whether a screen_id exists in the screens table."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM screens WHERE screen_id = %s LIMIT 1", (screen_id,))
        return cursor.fetchone() is not None
    except Error as exc:
        raise RuntimeError(f"Database error while verifying screen {screen_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()
def create_show(data):
    """Insert a new show record and return the created show row."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = """
            INSERT INTO shows (
                movie_id,
                screen_id,
                show_date,
                start_time,
                end_time,
                ticket_price,
                status
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        params = (
            data["movie_id"],
            data["screen_id"],
            data["show_date"],
            data["start_time"],
            data["end_time"],
            data["ticket_price"],
            data.get("status", "scheduled"),
        )
        cursor.execute(query, params)
        conn.commit()
        return get_show_by_id(cursor.lastrowid)
    except Error as exc:
        if conn is not None and conn.is_connected():
            conn.rollback()
        raise RuntimeError(f"Database error while creating show: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def update_show(show_id, data):
    """Update allowed fields on a show and return the updated row."""
    allowed_fields = ("show_date", "start_time", "end_time", "ticket_price", "status")
    assignments = []
    params = []

    for field in allowed_fields:
        if field in data:
            assignments.append(f"{field} = %s")
            params.append(data[field])

    if not assignments:
        return get_show_by_id(show_id)

    params.append(show_id)

    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()

        query = f"UPDATE shows SET {', '.join(assignments)} WHERE show_id = %s"
        cursor.execute(query, tuple(params))
        conn.commit()

        if cursor.rowcount == 0:
            return None
        return get_show_by_id(show_id)
    except Error as exc:
        if conn is not None and conn.is_connected():
            conn.rollback()
        raise RuntimeError(f"Database error while updating show {show_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def count_show_bookings(show_id):
    """Count bookings linked to a show before cancellation/guard checks."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = "SELECT COUNT(*) AS booking_count FROM bookings WHERE show_id = %s"
        cursor.execute(query, (show_id,))
        row = cursor.fetchone()
        return row["booking_count"] if row else 0
    except Error as exc:
        raise RuntimeError(
            f"Database error while checking bookings for show {show_id}: {exc}"
        ) from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def cancel_show(show_id):
    """Mark a show as cancelled instead of deleting historical records."""
    return update_show(show_id, {"status": "cancelled"})
