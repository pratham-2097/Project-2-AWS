import os
import secrets
import sqlite3

from flask import (Flask, flash, g, redirect, render_template, request,
                   send_from_directory, session, url_for, Response, abort)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "users.db")
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
SECRET_FILE = os.path.join(BASE_DIR, "secret_key")


def load_secret_key():
    if os.path.exists(SECRET_FILE):
        with open(SECRET_FILE) as f:
            return f.read().strip()
    return secrets.token_hex(32)


app = Flask(__name__)
app.config["SECRET_KEY"] = load_secret_key()
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    firstname TEXT NOT NULL,
    lastname TEXT NOT NULL,
    email TEXT NOT NULL,
    address TEXT NOT NULL,
    filename TEXT,
    word_count INTEGER
);
"""


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA)
    conn.commit()
    conn.close()


init_db()


def current_user():
    uid = session.get("user_id")
    if uid is None:
        return None
    return get_db().execute("SELECT * FROM users WHERE id = ?", (uid,)).fetchone()


@app.route("/")
def index():
    if session.get("user_id"):
        return redirect(url_for("profile"))
    return redirect(url_for("register"))


@app.route("/register", methods=["GET", "POST"])
def register():
    form = {}
    if request.method == "POST":
        form = {k: request.form.get(k, "").strip() for k in
                ("username", "firstname", "lastname", "email", "address")}
        password = request.form.get("password", "")
        upload = request.files.get("file")

        missing = [k for k, v in form.items() if not v]
        if missing or not password:
            flash("Please fill in every field.", "error")
            return render_template("register.html", form=form), 400

        db = get_db()
        if db.execute("SELECT 1 FROM users WHERE username = ?",
                      (form["username"],)).fetchone():
            flash("That username is already taken. Please choose another.", "error")
            return render_template("register.html", form=form), 409

        stored_name, word_count = None, None
        if upload and upload.filename:
            safe = secure_filename(upload.filename)
            if not safe:
                flash("That file name is not valid.", "error")
                return render_template("register.html", form=form), 400
            data = upload.read()
            text = data.decode("utf-8", errors="replace")
            word_count = len(text.split())
            stored_name = f"{secrets.token_hex(8)}_{safe}"
            with open(os.path.join(UPLOAD_DIR, stored_name), "wb") as f:
                f.write(data)

        try:
            cur = db.execute(
                "INSERT INTO users (username, password, firstname, lastname, "
                "email, address, filename, word_count) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (form["username"], generate_password_hash(password),
                 form["firstname"], form["lastname"], form["email"],
                 form["address"], stored_name, word_count))
            db.commit()
        except sqlite3.IntegrityError:
            flash("That username is already taken. Please choose another.", "error")
            return render_template("register.html", form=form), 409

        session.clear()
        session["user_id"] = cur.lastrowid
        flash("Registration successful.", "success")
        return redirect(url_for("profile"))
    return render_template("register.html", form=form)


@app.route("/login", methods=["GET", "POST"])
def login():
    username = ""
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = get_db().execute("SELECT * FROM users WHERE username = ?",
                                (username,)).fetchone()
        if user is None or not check_password_hash(user["password"], password):
            flash("Invalid username or password.", "error")
            return render_template("login.html", username=username), 401
        session.clear()
        session["user_id"] = user["id"]
        return redirect(url_for("profile"))
    return render_template("login.html", username=username)


@app.route("/profile")
def profile():
    user = current_user()
    if user is None:
        flash("Please log in to view your information.", "error")
        return redirect(url_for("login"))
    original = user["filename"].split("_", 1)[-1] if user["filename"] else None
    return render_template("profile.html", user=user, original=original)


@app.route("/download")
def download():
    user = current_user()
    if user is None:
        return redirect(url_for("login"))
    if not user["filename"]:
        abort(404)
    return send_from_directory(UPLOAD_DIR, user["filename"], as_attachment=True,
                               download_name=user["filename"].split("_", 1)[-1])


@app.route("/download/wordcount")
def download_wordcount():
    user = current_user()
    if user is None:
        return redirect(url_for("login"))
    if user["word_count"] is None:
        abort(404)
    body = f"File: {user['filename'].split('_', 1)[-1]}\nWord count: {user['word_count']}\n"
    return Response(body, mimetype="text/plain",
                    headers={"Content-Disposition": "attachment; filename=word_count.txt"})


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))


@app.errorhandler(413)
def too_large(e):
    flash("That file is too large (2 MB max).", "error")
    return redirect(url_for("register"))


if __name__ == "__main__":
    app.run(debug=True)
