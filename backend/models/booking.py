from mysql.connector import Error
from database import get_connection


def get_show_pricing_info(show_id):
    """Fetch show metadata needed for availability and pricing calculations."""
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
                sh.show_date,
                sh.start_time,
                sh.end_time,
                sh.ticket_price,
                sh.status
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


def get_show_seat_map(show_id):
    """Return all seats for a show's screen along with availability status."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT
                s.seat_id,
                s.screen_id,
                s.row_label,
                s.seat_number,
                s.seat_type,
                s.status AS seat_status,
                sh.ticket_price,
                CASE
                    WHEN s.status != 'active' THEN 'unavailable'
                    WHEN EXISTS (
                        SELECT 1
                        FROM booking_seats bs
                        JOIN bookings b ON bs.booking_id = b.booking_id
                        WHERE bs.show_id = %s
                          AND bs.seat_id = s.seat_id
                          AND b.booking_status IN ('pending', 'confirmed')
                    ) THEN 'booked'
                    ELSE 'available'
                END AS availability
            FROM shows sh
            JOIN seats s ON s.screen_id = sh.screen_id
            WHERE sh.show_id = %s
            ORDER BY s.row_label ASC, s.seat_number ASC
        """
        cursor.execute(query, (show_id, show_id))
        return cursor.fetchall()
    except Error as exc:
        raise RuntimeError(
            f"Database error while fetching seat map for show {show_id}: {exc}"
        ) from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def get_booking_seats(booking_id):
    """Retrieve seats attached to a specific booking."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT
                bs.booking_seat_id,
                bs.booking_id,
                bs.show_id,
                bs.seat_id,
                s.row_label,
                s.seat_number,
                s.seat_type,
                bs.price
            FROM booking_seats bs
            JOIN seats s ON bs.seat_id = s.seat_id
            WHERE bs.booking_id = %s
            ORDER BY s.row_label ASC, s.seat_number ASC
        """
        cursor.execute(query, (booking_id,))
        return cursor.fetchall()
    except Error as exc:
        raise RuntimeError(
            f"Database error while fetching seats for booking {booking_id}: {exc}"
        ) from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def get_booking_by_id(booking_id):
    """Retrieve a booking header by booking_id."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT
                booking_id,
                booking_reference,
                user_id,
                show_id,
                total_amount,
                booking_status,
                created_at
            FROM bookings
            WHERE booking_id = %s
        """
        cursor.execute(query, (booking_id,))
        return cursor.fetchone()
    except Error as exc:
        raise RuntimeError(f"Database error while fetching booking {booking_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def user_exists(user_id):
    """Check whether a user_id exists in the users table."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT 1 FROM users WHERE user_id = %s LIMIT 1", (user_id,))
        return cursor.fetchone() is not None
    except Error as exc:
        raise RuntimeError(f"Database error while verifying user {user_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def create_booking_transaction(
    booking_reference,
    user_id,
    show_id,
    seat_prices,
    booking_status="pending",
):
    """Atomically verify seat availability, insert booking + booking_seats, and return the record."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        conn.start_transaction()
        cursor = conn.cursor(dictionary=True)

        # Lock any active/pending booking_seats rows for this show to reduce race conditions
        seat_ids = [seat_id for seat_id, _ in seat_prices]
        placeholders = ", ".join(["%s"] * len(seat_ids))
        lock_query = f"""
            SELECT bs.seat_id
            FROM booking_seats bs
            JOIN bookings b ON bs.booking_id = b.booking_id
            WHERE bs.show_id = %s
              AND bs.seat_id IN ({placeholders})
              AND b.booking_status IN ('pending', 'confirmed')
            FOR UPDATE
        """
        cursor.execute(lock_query, (show_id, *seat_ids))
        conflicts = cursor.fetchall()
        if conflicts:
            conn.rollback()
            conflict_ids = sorted({row["seat_id"] for row in conflicts})
            raise ValueError(f"Seats already booked or pending: {conflict_ids}")

        total_amount = sum((price for _, price in seat_prices), start=0)

        insert_booking = """
            INSERT INTO bookings (
                booking_reference,
                user_id,
                show_id,
                total_amount,
                booking_status
            )
            VALUES (%s, %s, %s, %s, %s)
        """
        cursor.execute(
            insert_booking,
            (booking_reference, user_id, show_id, total_amount, booking_status),
        )
        booking_id = cursor.lastrowid

        insert_seat = """
            INSERT INTO booking_seats (booking_id, show_id, seat_id, price)
            VALUES (%s, %s, %s, %s)
        """
        seat_params = [
            (booking_id, show_id, seat_id, price) for seat_id, price in seat_prices
        ]
        cursor.executemany(insert_seat, seat_params)

        conn.commit()
        return {
            "booking": get_booking_by_id(booking_id),
            "seats": get_booking_seats(booking_id),
        }
    except ValueError:
        if conn is not None and conn.is_connected():
            conn.rollback()
        raise
    except Error as exc:
        if conn is not None and conn.is_connected():
            conn.rollback()
        if getattr(exc, "errno", None) == 1062:
            raise ValueError(
                f"Seats already booked or pending for show {show_id}."
            ) from exc
        raise RuntimeError(f"Database error while creating booking: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()


def cancel_booking_transaction(booking_id):
    """Mark a booking as cancelled and return the updated booking + seats."""
    conn = None
    cursor = None
    try:
        conn = get_connection()
        conn.start_transaction()
        cursor = conn.cursor()

        cursor.execute(
            """
            UPDATE bookings
            SET booking_status = 'cancelled'
            WHERE booking_id = %s AND booking_status != 'cancelled'
            """,
            (booking_id,),
        )
        if cursor.rowcount == 0:
            conn.rollback()
            return None

        conn.commit()
        return {
            "booking": get_booking_by_id(booking_id),
            "seats": get_booking_seats(booking_id),
        }
    except Error as exc:
        if conn is not None and conn.is_connected():
            conn.rollback()
        raise RuntimeError(f"Database error while cancelling booking {booking_id}: {exc}") from exc
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None and conn.is_connected():
            conn.close()
