from flask import Flask, jsonify
from flask_cors import CORS
from database import get_connection

app = Flask(__name__)

CORS(app)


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


if __name__ == "__main__":
    app.run(debug=True)