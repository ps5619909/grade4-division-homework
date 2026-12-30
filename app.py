
import os
import sqlite3
from datetime import datetime
from functools import wraps

from flask import (
    Flask, request, redirect, url_for,
    session, flash, render_template_string
)
from werkzeug.security import generate_password_hash, check_password_hash

# --------------------------------
# FLASK CONFIGURATION
# --------------------------------

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")

DATABASE = os.environ.get(
    "DATABASE_PATH",
    os.path.join(app.root_path, "homework.db")
)

# --------------------------------
# DIVISION QUESTIONS
# --------------------------------

QUESTIONS = [
    {"question": "48 ÷ 6", "options": [6, 8, 9, 12], "answer": 8},
    {"question": "72 ÷ 8", "options": [7, 8, 9, 10], "answer": 9},
    {"question": "63 ÷ 7", "options": [7, 8, 9, 11], "answer": 9},
    {"question": "96 ÷ 4", "options": [22, 23, 24, 26], "answer": 24},
    {"question": "84 ÷ 3", "options": [26, 27, 28, 29], "answer": 28},
    {"question": "125 ÷ 5", "options": [20, 24, 25, 30], "answer": 25},
    {"question": "144 ÷ 6", "options": [22, 23, 24, 26], "answer": 24},
    {"question": "168 ÷ 7", "options": [21, 23, 24, 26], "answer": 24},
    {"question": "216 ÷ 8", "options": [25, 26, 27, 28], "answer": 27},
    {"question": "324 ÷ 9", "options": [34, 35, 36, 38], "answer": 36},
    {"question": "156 ÷ 4", "options": [36, 38, 39, 40], "answer": 39},
    {"question": "245 ÷ 5", "options": [45, 47, 49, 50], "answer": 49},
    {"question": "187 ÷ 6 (write quotient)", "options": [30, 31, 32, 33], "answer": 31},
    {"question": "239 ÷ 4 (write quotient)", "options": [58, 59, 60, 61], "answer": 59},
    {"question": "358 ÷ 7 (write quotient)", "options": [49, 50, 51, 52], "answer": 51},
    {"question": "96 pencils shared among 8 students. Each gets?", "options": [10, 11, 12, 14], "answer": 12},
    {"question": "135 cupcakes in 9 boxes. Each box?", "options": [12, 14, 15, 16], "answer": 15},
    {"question": "156 books on 6 shelves. Each shelf?", "options": [24, 25, 26, 27], "answer": 26},
    {"question": "247 oranges in bags of 5. Full bags?", "options": [47, 48, 49, 50], "answer": 49},
    {"question": "168 students, 42 per bus. Buses needed?", "options": [3, 4, 5, 6], "answer": 4}
]

# --------------------------------
# DATABASE
# --------------------------------

def get_db():
    folder = os.path.dirname(DATABASE)
    if folder:
        os.makedirs(folder, exist_ok=True)

    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    return db


def init_db():
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                score INTEGER NOT NULL,
                total INTEGER NOT NULL,
                submitted_at TEXT NOT NULL,
                FOREIGN KEY(student_id) REFERENCES users(id)
            )
        """)

        # Create default teacher account if it does not exist.
        teacher_username = os.environ.get("TEACHER_USERNAME", "teacher")
        teacher_password = os.environ.get("TEACHER_PASSWORD", "Teacher@123")

        existing = db.execute(
            "SELECT id FROM users WHERE username = ?",
            (teacher_username,)
        ).fetchone()

        if not existing:
            db.execute(
                "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                (
                    teacher_username,
                    generate_password_hash(teacher_password),
                    "teacher"
                )
            )


# Initialize database when the application starts.
init_db()

# --------------------------------
# LOGIN PROTECTION
# --------------------------------

def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return wrapper


# --------------------------------
# HTML DESIGN
# --------------------------------

STYLE = """
<style>
body {
    font-family: Arial, sans-serif;
    background: #f0f4ff;
    margin: 0;
    padding: 20px;
    color: #222;
}
.container {
    max-width: 850px;
    margin: 25px auto;
    background: white;
    padding: 25px;
    border-radius: 14px;
    box-shadow: 0 3px 15px #0001;
}
h1, h2 { color: #243b80; }
input[type=text], input[type=password] {
    width: 95%;
    padding: 12px;
    margin: 8px 0 15px;
    border: 1px solid #bbb;
    border-radius: 7px;
}
button, .btn {
    background: #3159c9;
    color: white;
    padding: 11px 20px;
    border: none;
    border-radius: 7px;
    cursor: pointer;
    text-decoration: none;
    display: inline-block;
}
button:hover, .btn:hover { background: #203f9d; }
.question {
    padding: 15px;
    margin: 15px 0;
    background: #f7f8fc;
    border-radius: 9px;
}
.option {
    display: inline-block;
    margin: 9px 15px 5px 0;
}
.message {
    background: #fff1c7;
    padding: 10px;
    border-radius: 6px;
}
table {
    width: 100%;
    border-collapse: collapse;
    margin-top: 15px;
}
th, td {
    border: 1px solid #ddd;
    padding: 10px;
    text-align: left;
}
th { background: #e8edff; }
</style>
"""

# --------------------------------
# LOGIN PAGE
# --------------------------------

LOGIN_PAGE = """
<!DOCTYPE html>
<html>
<head>
<title>Grade 4 Division - Login</title>
""" + STYLE + """
</head>
<body>
<div class="container">
    <h1>Grade 4 Division Homework</h1>
    <h2>Login</h2>

    {% for message in get_flashed_messages() %}
        <p class="message">{{ message }}</p>
    {% endfor %}

    <form method="POST">
        <label>Username</label>
        <input type="text" name="username" required>

        <label>Password</label>
        <input type="password" name="password" required>

        <button type="submit">Login</button>
    </form>

    <p>New student? <a href="{{ url_for('register') }}">Create student account</a></p>
</div>
</body>
</html>
"""

# --------------------------------
# REGISTER PAGE
# --------------------------------

REGISTER_PAGE = """
<!DOCTYPE html>
<html>
<head>
<title>Student Registration</title>
""" + STYLE + """
</head>
<body>
<div class="container">
    <h1>Student Registration</h1>

    {% for message in get_flashed_messages() %}
        <p class="message">{{ message }}</p>
    {% endfor %}

    <form method="POST">
        <label>Choose username</label>
        <input type="text" name="username" required>

        <label>Choose password</label>
        <input type="password" name="password" minlength="6" required>

        <button type="submit">Register</button>
    </form>

    <p><a href="{{ url_for('login') }}">Back to Login</a></p>
</div>
</body>
</html>
"""

# --------------------------------
# STUDENT DASHBOARD
# --------------------------------

STUDENT_PAGE = """
<!DOCTYPE html>
<html>
<head>
<title>Division Homework</title>
""" + STYLE + """
</head>
<body>
<div class="container">
    <h1>Welcome, {{ username }}!</h1>
    <h2>Grade 4 Division Homework</h2>
    <p>Answer all 20 questions. Each question carries 1 mark.</p>

    {% for message in get_flashed_messages() %}
        <p class="message">{{ message }}</p>
    {% endfor %}

    <form method="POST" action="{{ url_for('submit_homework') }}">
        {% for q in questions %}
            {% set question_index = loop.index0 %}
            <div class="question">
                <h3>{{ loop.index }}. {{ q.question }}</h3>

                {% for option in q.options %}
                    <label class="option">
                        <input
                            type="radio"
                            name="q{{ question_index }}"
                            value="{{ option }}"
                            required
                        >
                        {{ option }}
                    </label>
                {% endfor %}
            </div>
        {% endfor %}

        <button type="submit">Submit Homework</button>
    </form>

    <p><a href="{{ url_for('logout') }}">Logout</a></p>
</div>
</body>
</html>
"""

# --------------------------------
# RESULT PAGE
# --------------------------------

RESULT_PAGE = """
<!DOCTYPE html>
<html>
<head>
<title>Your Result</title>
""" + STYLE + """
</head>
<body>
<div class="container">
    <h1>Homework Submitted!</h1>
    <h2>Your Score: {{ score }} / 20</h2>

    <h3>
    {% if score >= 18 %}
        Excellent work!
    {% elif score >= 14 %}
        Very good!
    {% elif score >= 10 %}
        Good effort! Keep practising.
    {% else %}
        Keep practising. You can improve!
    {% endif %}
    </h3>

    <a class="btn" href="{{ url_for('student_dashboard') }}">Back to Homework</a>
    <a class="btn" href="{{ url_for('logout') }}">Logout</a>
</div>
</body>
</html>
"""

# --------------------------------
# TEACHER DASHBOARD
# --------------------------------

TEACHER_PAGE = """
<!DOCTYPE html>
<html>
<head>
<title>Teacher Dashboard</title>
""" + STYLE + """
</head>
<body>
<div class="container">
    <h1>Teacher Dashboard</h1>
    <h2>Student Homework Results</h2>

    <table>
        <tr>
            <th>Student</th>
            <th>Score</th>
            <th>Total</th>
            <th>Submitted At</th>
        </tr>

        {% for result in results %}
        <tr>
            <td>{{ result.username }}</td>
            <td>{{ result.score }}</td>
            <td>{{ result.total }}</td>
            <td>{{ result.submitted_at }}</td>
        </tr>
        {% else %}
        <tr>
            <td colspan="4">No homework submitted yet.</td>
        </tr>
        {% endfor %}
    </table>

    <p><a class="btn" href="{{ url_for('logout') }}">Logout</a></p>
</div>
</body>
</html>
"""

# --------------------------------
# HOME PAGE
# --------------------------------

@app.route("/")
def home():
    if "user_id" in session:
        if session.get("role") == "teacher":
            return redirect(url_for("teacher_dashboard"))
        return redirect(url_for("student_dashboard"))

    return redirect(url_for("login"))


# --------------------------------
# LOGIN ROUTE
# --------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        with get_db() as db:
            user = db.execute(
                "SELECT * FROM users WHERE username = ?",
                (username,)
            ).fetchone()

        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]

            if user["role"] == "teacher":
                return redirect(url_for("teacher_dashboard"))

            return redirect(url_for("student_dashboard"))

        flash("Incorrect username or password.")

    return render_template_string(LOGIN_PAGE)


# --------------------------------
# STUDENT REGISTRATION
# --------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if len(username) < 3:
            flash("Username must contain at least 3 characters.")
            return render_template_string(REGISTER_PAGE)

        if len(password) < 6:
            flash("Password must contain at least 6 characters.")
            return render_template_string(REGISTER_PAGE)

        try:
            with get_db() as db:
                db.execute(
                    "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                    (
                        username,
                        generate_password_hash(password),
                        "student"
                    )
                )

            flash("Registration successful. Please log in.")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            flash("Username already exists. Choose another username.")

    return render_template_string(REGISTER_PAGE)


# --------------------------------
# STUDENT DASHBOARD
# --------------------------------

@app.route("/student")
@login_required
def student_dashboard():
    if session.get("role") != "student":
        return redirect(url_for("teacher_dashboard"))

    return render_template_string(
        STUDENT_PAGE,
        username=session["username"],
        questions=QUESTIONS
    )


# --------------------------------
# SUBMIT AND MARK HOMEWORK
# --------------------------------

@app.route("/submit", methods=["POST"])
@login_required
def submit_homework():
    if session.get("role") != "student":
        return redirect(url_for("teacher_dashboard"))

    score = 0

    for index, question in enumerate(QUESTIONS):
        selected = request.form.get(f"q{index}")

        if selected is None:
            flash("Please answer all 20 questions.")
            return redirect(url_for("student_dashboard"))

        try:
            answer = int(selected)
        except ValueError:
            flash("Invalid answer submitted.")
            return redirect(url_for("student_dashboard"))

        if answer == question["answer"]:
            score += 1

    with get_db() as db:
        db.execute(
            """
            INSERT INTO results
            (student_id, score, total, submitted_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                session["user_id"],
                score,
                len(QUESTIONS),
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
        )

    return render_template_string(RESULT_PAGE, score=score)


# --------------------------------
# TEACHER DASHBOARD
# --------------------------------

@app.route("/teacher")
@login_required
def teacher_dashboard():
    if session.get("role") != "teacher":
        return redirect(url_for("student_dashboard"))

    with get_db() as db:
        results = db.execute("""
            SELECT users.username, results.score,
                   results.total, results.submitted_at
            FROM results
            JOIN users ON users.id = results.student_id
            ORDER BY results.id DESC
        """).fetchall()

    return render_template_string(
        TEACHER_PAGE,
        results=results
    )


# --------------------------------
# LOGOUT
# --------------------------------

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# --------------------------------
# RUN APPLICATION
# --------------------------------

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
