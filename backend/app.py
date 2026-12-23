import os
from datetime import timedelta
from dotenv import load_dotenv
from flask_jwt_extended import JWTManager
from routes.auth_routes import auth_bp

from flask import Flask, jsonify
from flask_cors import CORS

from database import get_connection
from routes.booking_routes import booking_bp
from routes.screen_routes import screen_bp
from routes.seat_routes import seat_bp
from routes.show_routes import show_bp
from routes.theatre_routes import theatre_bp

# Coordinate with Member 1 before enabling:
from routes.movie_routes import movie_bp

load_dotenv()

app = Flask(__name__)

CORS(app)

app.config["JWT_SECRET_KEY"] = os.environ["JWT_SECRET_KEY"]

app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(minutes=15)

app.config["JWT_REFRESH_TOKEN_EXPIRES"] = timedelta(days=7)

jwt = JWTManager(app)

@app.route("/")
def home():
    return jsonify({
        "message": "Welcome to CINEBOOK API!",
        "status": "Running"
    })


@app.route("/api/health")
def health():
    return jsonify({
        "status": "success",
        "message": "CINEBOOK backend is running!"
    })


@app.route("/api/db-check")
def database_check():
    try:
        connection = get_connection()

        cursor = connection.cursor()
        cursor.execute("SELECT DATABASE()")

        database_name = cursor.fetchone()[0]

        cursor.close()
        connection.close()

        return jsonify({
            "status": "success",
            "message": "MySQL connected successfully!",
            "database": database_name
        })

    except Exception as error:
        return jsonify({
            "status": "error",
            "message": str(error)
        }), 500
    
app.register_blueprint(theatre_bp)
app.register_blueprint(screen_bp)
app.register_blueprint(seat_bp)
app.register_blueprint(show_bp)
app.register_blueprint(booking_bp)
app.register_blueprint(movie_bp)
app.register_blueprint(auth_bp)

if __name__ == "__main__":
    app.run(debug=True)