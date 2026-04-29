import os
import sqlite3
from functools import wraps

from flask import Flask, g, jsonify, redirect, render_template, request, send_from_directory, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash


BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "qatys.db"))

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "qatys-dev-secret-change-me")


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_error):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = sqlite3.connect(DB_PATH)
    cursor = db.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS progress (
            user_id INTEGER PRIMARY KEY,
            republic_olympiad INTEGER NOT NULL DEFAULT 80,
            almaty_coding INTEGER NOT NULL DEFAULT 55,
            young_physicists INTEGER NOT NULL DEFAULT 68,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
        """
    )
    db.commit()
    db.close()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login_page"))
        return view(*args, **kwargs)

    return wrapped


def get_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    db = get_db()
    return db.execute(
        "SELECT id, name, email FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()


def get_progress_for_user(user_id):
    db = get_db()
    row = db.execute(
        """
        SELECT republic_olympiad, almaty_coding, young_physicists
        FROM progress
        WHERE user_id = ?
        """,
        (user_id,),
    ).fetchone()
    if row:
        return {
            "republicOlympiad": row["republic_olympiad"],
            "almatyCoding": row["almaty_coding"],
            "youngPhysicists": row["young_physicists"],
        }
    return {"republicOlympiad": 80, "almatyCoding": 55, "youngPhysicists": 68}


def upsert_progress(user_id, payload):
    republic = int(payload.get("republicOlympiad", 80))
    almaty = int(payload.get("almatyCoding", 55))
    physicists = int(payload.get("youngPhysicists", 68))
    db = get_db()
    db.execute(
        """
        INSERT INTO progress (user_id, republic_olympiad, almaty_coding, young_physicists)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(user_id) DO UPDATE SET
            republic_olympiad = excluded.republic_olympiad,
            almaty_coding = excluded.almaty_coding,
            young_physicists = excluded.young_physicists
        """,
        (user_id, republic, almaty, physicists),
    )
    db.commit()


init_db()


@app.route("/")
def home():
    user = get_current_user()
    return render_template("index.html", user=user)


@app.route("/assets/<path:filename>")
def legacy_asset(filename):
    return send_from_directory(BASE_DIR, filename)


@app.route("/login")
def login_page():
    if session.get("user_id"):
        return redirect(url_for("progress_page"))
    return render_template("login.html")


@app.route("/register", methods=["POST"])
def register():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    if not name or not email or len(password) < 6:
        return jsonify({"ok": False, "message": "Invalid input."}), 400

    db = get_db()
    existing = db.execute("SELECT id FROM users WHERE email = ?", (email,)).fetchone()
    if existing:
        return jsonify({"ok": False, "message": "Email already registered."}), 409

    db.execute(
        "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
        (name, email, generate_password_hash(password)),
    )
    db.commit()
    user = db.execute("SELECT id, name, email FROM users WHERE email = ?", (email,)).fetchone()
    session["user_id"] = user["id"]
    return jsonify({"ok": True})


@app.route("/api/login", methods=["POST"])
def login_api():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    db = get_db()
    user = db.execute(
        "SELECT id, name, email, password_hash FROM users WHERE email = ?",
        (email,),
    ).fetchone()
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"ok": False, "message": "Invalid email or password."}), 401

    session["user_id"] = user["id"]
    return jsonify({"ok": True})


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"ok": True})


@app.route("/progress")
@login_required
def progress_page():
    user = get_current_user()
    return render_template("progress.html", user=user)


@app.route("/api/progress", methods=["GET", "POST"])
def progress_api():
    user = get_current_user()
    if not user:
        return jsonify({"ok": False, "message": "Unauthorized"}), 401

    if request.method == "GET":
        return jsonify({"ok": True, "progress": get_progress_for_user(user["id"])})

    payload = request.get_json(silent=True) or {}
    upsert_progress(user["id"], payload)
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
