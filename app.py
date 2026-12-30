
import os
import sqlite3
from datetime import datetime
from functools import wraps

from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash, abort
)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY", "change-this-secret-before-deployment"
)

DB = os.environ.get("DATABASE_PATH", "homework.db")

TEACHER_USERNAME = os.environ.get("TEACHER_USERNAME", "teacher")
TEACHER_PASSWORD = os.environ.get("TEACHER_PASSWORD", "ChangeMe123!")


# ---------------- QUESTIONS ----------------

QUESTIONS = [
    ("48 ÷ 6", 8),
    ("72 ÷ 8", 9),
    ("63 ÷ 7", 9),
    ("96 ÷ 4", 24),
    ("84 ÷ 3", 28),
    ("125 ÷ 5", 25),
    ("144 ÷ 6", 24),
    ("168 ÷ 7", 24),
    ("216 ÷ 8", 27),
    ("324 ÷ 9", 36),
    ("156 ÷ 4", 39),
    ("245 ÷ 5", 49),
    ("187 ÷ 6 (write quotient)", 31),
    ("239 ÷ 4 (write quotient)", 59),
    ("358 ÷ 7 (write quotient)", 51),
    ("96 pencils shared among 8 students. Each gets?", 12),
    ("135 cupcakes in 9 boxes. Each box?", 15),
    ("156 books on 6 shelves. Each shelf?", 26),
    ("247 oranges in bags of 5. Full bags?", 49),
    ("168 students, 42 per bus. Buses needed?", 4)
]


# ---------------- DATABASE ----------------

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con


def init_db():
    with db() as con:

        con.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'student'
            )
        """)

        con.execute("""
            CREATE TABLE IF NOT EXISTS submissions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                answers TEXT NOT NULL,
                score INTEGER NOT NULL,
                submitted_at TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(id)
            )
        """)

        teacher = con.execute(
            "SELECT id FROM users WHERE username = ?",
            (TEACHER_USERNAME,)
        ).fetchone()

        if not teacher:
            con.execute("""
                INSERT INTO users
                (username, full_name, password_hash, role)
                VALUES (?, ?, ?, ?)
            """, (
                TEACHER_USERNAME,
                "Teacher",
                generate_password_hash(TEACHER_PASSWORD),
                "teacher"
            ))

        con.commit()


# ---------------- LOGIN PROTECTION ----------------

def login_required(role=None):

    def decorator(function):

        @wraps(function)
        def wrapper(*args, **kwargs):

            if "user_id" not in session:
                return redirect(url_for("login"))

            if role and session.get("role") != role:
                abort(403)

            return function(*args, **kwargs)

        return wrapper

    return decorator


# ---------------- HOME ----------------

@app.route("/")
def index():

    if session.get("role") == "teacher":
        return redirect(url_for("dashboard"))

    if session.get("role") == "student":
        return redirect(url_for("homework"))

    return redirect(url_for("login"))


# ---------------- STUDENT REGISTRATION ----------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("full_name", "").strip()
        username = request.form.get("username", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not username or len(password) < 8:
            flash(
                "Enter your name and username. Password must be at least 8 characters.",
                "error"
            )

        else:

            try:
                with db() as con:
                    con.execute("""
                        INSERT INTO users
                        (username, full_name, password_hash, role)
                        VALUES (?, ?, ?, ?)
                    """, (
                        username,
                        name,
                        generate_password_hash(password),
                        "student"
                    ))

                flash("Account created. Please log in.", "success")
                return redirect(url_for("login"))

            except sqlite3.IntegrityError:
                flash(
                    "Username already exists. Choose another.",
                    "error"
                )

    return render_template("register.html")


# ---------------- LOGIN ----------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get(
            "username", ""
        ).strip().lower()

        password = request.form.get("password", "")

        with db() as con:
            user = con.execute(
                "SELECT * FROM users WHERE username = ?",
                (username,)
            ).fetchone()

        if user and check_password_hash(
            user["password_hash"], password
        ):

            session.clear()

            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["full_name"] = user["full_name"]
            session["role"] = user["role"]

            if user["role"] == "teacher":
                return redirect(url_for("dashboard"))

            return redirect(url_for("homework"))

        flash("Incorrect username or password.", "error")

    return render_template("login.html")


# ---------------- LOGOUT ----------------

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# ---------------- STUDENT HOMEWORK ----------------

@app.route("/homework", methods=["GET", "POST"])
@login_required("student")
def homework():

    with db() as con:

        previous = con.execute(
            """
            SELECT id FROM submissions
            WHERE user_id = ?
            ORDER BY id DESC LIMIT 1
            """,
            (session["user_id"],)
        ).fetchone()

    if request.method == "POST":

        answers = []
        score = 0

        for i, (_, correct) in enumerate(QUESTIONS, start=1):

            raw = request.form.get(
                f"q{i}", ""
            ).strip()

            answers.append(raw)

            try:
                if int(raw) == correct:
                    score += 1

            except ValueError:
                pass

        with db() as con:

            con.execute(
                """
                INSERT INTO submissions
                (user_id, answers, score, submitted_at)
                VALUES (?, ?, ?, ?)
                """,
                (
                    session["user_id"],
                    "|".join(answers),
                    score,
                    datetime.now().strftime("%Y-%m-%d %H:%M")
                )
            )

        return render_template(
            "submitted.html",
            score=score,
            total=len(QUESTIONS)
        )

    return render_template(
        "homework.html",
        questions=QUESTIONS,
        previous=bool(previous)
    )


# ---------------- TEACHER DASHBOARD ----------------

@app.route("/teacher")
@login_required("teacher")
def dashboard():

    with db() as con:

        students = con.execute("""
            SELECT
                u.id,
                u.full_name,
                u.username,

                (
                    SELECT COUNT(*)
                    FROM submissions s
                    WHERE s.user_id = u.id
                ) AS attempts,

                (
                    SELECT MAX(s.submitted_at)
                    FROM submissions s
                    WHERE s.user_id = u.id
                ) AS last_submit,

                (
                    SELECT s.score
                    FROM submissions s
                    WHERE s.user_id = u.id
                    ORDER BY s.id DESC LIMIT 1
                ) AS latest_score

            FROM users u
            WHERE u.role = 'student'
            ORDER BY u.full_name
        """).fetchall()

        submissions = con.execute("""
            SELECT
                s.id,
                u.full_name,
                u.username,
                s.answers,
                s.score,
                s.submitted_at

            FROM submissions s

            JOIN users u
            ON u.id = s.user_id

            ORDER BY s.id DESC
        """).fetchall()

    return render_template(
        "dashboard.html",
        students=students,
        submissions=submissions,
        questions=QUESTIONS
    )


# ---------------- VIEW STUDENT ANSWERS ----------------

@app.route("/teacher/submission/<int:submission_id>")
@login_required("teacher")
def submission_detail(submission_id):

    with db() as con:

        sub = con.execute("""
            SELECT s.*, u.full_name, u.username

            FROM submissions s

            JOIN users u
            ON u.id = s.user_id

            WHERE s.id = ?
        """, (submission_id,)).fetchone()

    if not sub:
        abort(404)

    answers = sub["answers"].split("|")

    return render_template(
        "detail.html",
        sub=sub,
        answers=answers,
        questions=QUESTIONS
    )


# ---------------- INITIALIZE DATABASE ----------------

# This runs when Gunicorn imports the application.
# It creates missing tables before requests are processed.

init_db()


# ---------------- START LOCAL SERVER ----------------

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)                                                                                                                                                                                                      
