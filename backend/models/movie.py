from database import get_connection


# Retrieve all movies
def get_all_movies():
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM movies")
            return cursor.fetchall()
        finally:
            cursor.close()
    finally:
        conn.close()


# Retrieve a movie by ID
def get_movie_by_id(movie_id):
    conn = get_connection()
    try:
        cursor = conn.cursor(dictionary=True)
        try:
            query = "SELECT * FROM movies WHERE movie_id = %s"
            cursor.execute(query, (movie_id,))
            return cursor.fetchone()
        finally:
            cursor.close()
    finally:
        conn.close()
# Add a new movie
def add_movie(data):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        try:
            query = """
                INSERT INTO movies
                (title, description, language, genre,
                 duration, release_date, certificate,
                 rating, poster_url, trailer_url, status)
                VALUES (%s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s)
            """

            values = (
                data["title"],
                data.get("description"),
                data["language"],
                data.get("genre"),
                data["duration"],
                data.get("release_date"),
                data.get("certificate"),
                data.get("rating"),
                data.get("poster_url"),
                data.get("trailer_url"),
                data.get("status", "coming_soon")
            )

            cursor.execute(query, values)
            conn.commit()
            return cursor.lastrowid

        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
    finally:
        conn.close()
# Update an existing movie
def update_movie(movie_id, data):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        try:
            query = """
                UPDATE movies
                SET title = %s,
                    description = %s,
                    language = %s,
                    genre = %s,
                    duration = %s,
                    release_date = %s,
                    certificate = %s,
                    rating = %s,
                    poster_url = %s,
                    trailer_url = %s,
                    status = %s
                WHERE movie_id = %s
            """

            values = (
                data["title"],
                data.get("description"),
                data["language"],
                data.get("genre"),
                data["duration"],
                data.get("release_date"),
                data.get("certificate"),
                data.get("rating"),
                data.get("poster_url"),
                data.get("trailer_url"),
                data["status"],
                movie_id
            )

            cursor.execute(query, values)
            conn.commit()
            return cursor.rowcount

        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
    finally:
        conn.close()
# Delete an existing movie safely
def delete_movie(movie_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        try:
            query = """
                DELETE FROM movies
                WHERE movie_id = %s
            """

            cursor.execute(query, (movie_id,))
            conn.commit()
            return cursor.rowcount

        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
    finally:
        conn.close()
# Check whether a movie has associated shows
def has_related_shows(movie_id):
    conn = get_connection()
    try:
        cursor = conn.cursor()
        try:
            query = """
                SELECT COUNT(*)
                FROM shows
                WHERE movie_id = %s
            """

            cursor.execute(query, (movie_id,))
            return cursor.fetchone()[0] > 0

        finally:
            cursor.close()
    finally:
        conn.close()        