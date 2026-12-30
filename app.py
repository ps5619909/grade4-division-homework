
import os
import json
import sqlite3
from datetime import datetime
from io import BytesIO
from functools import wraps

from flask import (
    Flask, request, redirect, url_for, session,
    render_template_string, flash, send_file
)
from werkzeug.security import generate_password_hash, check_password_hash

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
)


# ==================================================
# APP CONFIGURATION
# ==================================================

app = Flask(__name__)
app.secret_key = os.environ.get(
    "SECRET_KEY", "replace-this-with-a-long-random-secret"
)

DATABASE_PATH = os.environ.get("DATABASE_PATH", "homework.db")


# ==================================================
# QUESTIONS
# ==================================================

QUESTIONS = [
    {"question": "48 ÷ 6", "options": [6, 8, 9, 12], "answer": 8},
    {"question": "72 ÷ 8", "options": [7, 8, 10, 9], "answer": 9},
    {"question": "63 ÷ 7", "options": [9, 8, 7, 11], "answer": 9},
    {"question": "96 ÷ 4", "options": [22, 23, 24, 26], "answer": 24},
    {"question": "84 ÷ 3", "options": [26, 27, 28, 29], "answer": 28},
    {"question": "125 ÷ 5", "options": [20, 24, 25, 30], "answer": 25},
    {"question": "144 ÷ 6", "options": [24, 23, 22, 26], "answer": 24},
    {"question": "168 ÷ 7", "options": [21, 23, 24, 26], "answer": 24},
    {"question": "216 ÷ 8", "options": [25, 26, 27, 28], "answer": 27},
    {"question": "324 ÷ 9", "options": [34, 36, 35, 38], "answer": 36},
    {"question": "156 ÷ 4", "options": [36, 38, 39, 40], "answer": 39},
    {"question": "245 ÷ 5", "options": [45, 47, 49, 50], "answer": 49},
    {"question": "What is the quotient of 187 ÷ 6?",
     "options": [30, 31, 32, 33], "answer": 31},
    {"question": "What is the quotient of 239 ÷ 4?",
     "options": [58, 59, 60, 61], "answer": 59},
    {"question": "What is the quotient of 358 ÷ 7?",
     "options": [49, 50, 52, 51], "answer": 51},
    {"question": "96 pencils are shared among 8 students. How many does each get?",
     "options": [10, 11, 12, 14], "answer": 12},
    {"question": "135 cupcakes are placed in 9 boxes. How many in each box?",
     "options": [12, 14, 15, 16], "answer": 15},
    {"question": "156 books are placed equally on 6 shelves. How many per shelf?",
     "options": [26, 25, 24, 27], "answer": 26},
    {"question": "247 oranges are packed in bags of 5. How many full bags can be made?",
     "options": [47, 48, 49, 50], "answer": 49},
    {"question": "168 students travel in buses holding 42 students each. How many buses are needed?",
     "options": [3, 4, 5, 6], "answer": 4}
]


# ==================================================
# DATABASE
# ==================================================

def get_db():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db():
    folder = os.path.dirname(os.path.abspath(DATABASE_PATH))
    os.makedirs(folder, exist_ok=True)

    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'student'
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            score INTEGER NOT NULL,
            total INTEGER NOT NULL,
            percentage REAL NOT NULL,
            answers TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    # Create the teacher account only if it does not already exist.
    teacher_username = os.environ.get("TEACHER_USERNAME", "teacher")
    teacher_password = os.environ.get("TEACHER_PASSWORD", "Teacher@123")

    teacher = conn.execute(
        "SELECT id FROM users WHERE username = ?",
        (teacher_username,)
    ).fetchone()

    if teacher is None:
        conn.execute("""
            INSERT INTO users (username, password, role)
            VALUES (?, ?, 'teacher')
        """, (
            teacher_username,
            generate_password_hash(teacher_password)
        ))

    conn.commit()
    conn.close()


init_db()


# ==================================================
# DESIGN / CSS
# ==================================================

BASE_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <title>{{ title or "Division Academy | Grade 4" }}</title>

    <style>
        :root {
            --primary: #4f46e5;
            --primary-dark: #3730a3;
            --secondary: #0f766e;
            --background: #f5f7ff;
            --text: #172033;
            --muted: #64748b;
            --border: #e2e8f0;
            --white: #ffffff;
            --success: #15803d;
            --danger: #dc2626;
        }

        * {
            box-sizing: border-box;
        }

        body {
            margin: 0;
            min-height: 100vh;
            background:
                radial-gradient(circle at top left, #e0e7ff, transparent 35%),
                var(--background);
            color: var(--text);
            font-family: Inter, Arial, sans-serif;
        }

        .topbar {
            background: rgba(255,255,255,0.92);
            border-bottom: 1px solid var(--border);
            padding: 16px 5%;
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 12px;
            flex-wrap: wrap;
        }

        .brand {
            font-size: 19px;
            font-weight: 800;
            color: var(--primary);
            text-decoration: none;
        }

        .top-link {
            color: var(--muted);
            text-decoration: none;
            font-size: 14px;
            font-weight: 600;
        }

        .main {
            width: min(920px, 94%);
            margin: 35px auto;
        }

        .card {
            background: var(--white);
            border: 1px solid var(--border);
            border-radius: 20px;
            padding: 28px;
            box-shadow: 0 12px 35px rgba(30, 41, 59, 0.06);
            margin-bottom: 22px;
        }

        .hero {
            background: linear-gradient(135deg, #4338ca, #6366f1);
            color: white;
            border-radius: 22px;
            padding: 30px;
            margin-bottom: 22px;
            box-shadow: 0 14px 30px rgba(79, 70, 229, 0.18);
        }

        .hero h1 {
            color: white;
            margin: 0 0 10px;
            font-size: clamp(26px, 5vw, 38px);
        }

        .hero p {
            color: #e0e7ff;
            line-height: 1.6;
            margin: 0;
        }

        h1, h2, h3 {
            margin-top: 0;
        }

        h2 {
            font-size: 23px;
        }

        .muted {
            color: var(--muted);
            line-height: 1.6;
        }

        label.field-label {
            display: block;
            margin: 17px 0 7px;
            font-weight: 700;
            font-size: 14px;
        }

        input[type="text"],
        input[type="password"] {
            width: 100%;
            padding: 14px;
            border: 1px solid var(--border);
            border-radius: 11px;
            font-size: 16px;
            outline: none;
            background: #fbfdff;
        }

        input:focus {
            border-color: var(--primary);
            box-shadow: 0 0 0 3px #c7d2fe;
        }

        .btn {
            display: inline-block;
            padding: 13px 19px;
            border: none;
            border-radius: 11px;
            background: var(--primary);
            color: white;
            font-size: 15px;
            font-weight: 700;
            text-decoration: none;
            cursor: pointer;
            text-align: center;
            transition: 0.2s;
        }

        .btn:hover {
            background: var(--primary-dark);
            transform: translateY(-1px);
        }

        .btn-full {
            width: 100%;
            margin-top: 20px;
        }

        .btn-secondary {
            background: #e0e7ff;
            color: #3730a3;
        }

        .btn-secondary:hover {
            background: #c7d2fe;
        }

        .btn-green {
            background: var(--secondary);
        }

        .btn-green:hover {
            background: #115e59;
        }

        .question-card {
            background: white;
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 21px;
            margin: 17px 0;
            box-shadow: 0 5px 16px rgba(15, 23, 42, 0.035);
        }

        .question-number {
            display: inline-block;
            background: #eef2ff;
            color: var(--primary);
            font-size: 12px;
            font-weight: 800;
            padding: 6px 10px;
            border-radius: 30px;
            margin-bottom: 12px;
        }

        .question-text {
            font-size: 18px;
            font-weight: 750;
            line-height: 1.5;
            margin-bottom: 16px;
        }

        .option {
            display: flex;
            align-items: center;
            gap: 11px;
            border: 1px solid var(--border);
            border-radius: 11px;
            padding: 12px;
            margin: 9px 0;
            cursor: pointer;
            transition: 0.15s;
        }

        .option:hover {
            background: #f5f3ff;
            border-color: #a5b4fc;
        }

        .option input {
            width: 17px;
            height: 17px;
            accent-color: var(--primary);
            flex-shrink: 0;
        }

        .progress-wrap {
            background: #e2e8f0;
            height: 9px;
            border-radius: 20px;
            overflow: hidden;
            margin-top: 12px;
        }

        .progress-bar {
            height: 100%;
            background: linear-gradient(90deg, #4f46e5, #818cf8);
            width: 100%;
        }

        .flash {
            padding: 13px 16px;
            border-radius: 11px;
            margin-bottom: 15px;
            background: #fff7ed;
            color: #9a3412;
            border: 1px solid #fed7aa;
        }

        .score {
            font-size: 54px;
            font-weight: 900;
            color: var(--primary);
            margin: 12px 0;
        }

        .success-text {
            color: var(--success);
            font-weight: 700;
        }

        .stat-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 13px;
        }

        .stat {
            background: #f8fafc;
            padding: 18px;
            border-radius: 14px;
            border: 1px solid var(--border);
        }

        .stat strong {
            display: block;
            font-size: 25px;
            margin-top: 6px;
            color: var(--primary);
        }

        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 15px;
            min-width: 550px;
        }

        th, td {
            text-align: left;
            padding: 13px;
            border-bottom: 1px solid var(--border);
            font-size: 14px;
        }

        th {
            background: #eef2ff;
            color: #3730a3;
        }

        .table-wrap {
            overflow-x: auto;
        }

        .footer {
            text-align: center;
            color: var(--muted);
            padding: 25px 10px;
            font-size: 13px;
        }

        @media(max-width: 600px) {
            .main {
                margin: 18px auto;
                width: 94%;
            }

            .card {
                padding: 19px;
                border-radius: 16px;
            }

            .hero {
                padding: 23px;
            }

            .question-card {
                padding: 16px;
            }

            .question-text {
                font-size: 16px;
            }

            .btn {
                width: 100%;
                margin: 5px 0;
            }
        }
    </style>
</head>

<body>

    <header class="topbar">
        <a class="brand" href="/">✦ Division Academy</a>

        {% if session.get("user_id") %}
            <span class="top-link">
                {{ session.get("username") }}
                &nbsp; · &nbsp;
                <a class="top-link" href="{{ url_for('logout') }}">Logout</a>
            </span>
        {% else %}
            <a class="top-link" href="{{ url_for('login') }}">Teacher Login</a>
        {% endif %}
    </header>

    <main class="main">
        {% with messages = get_flashed_messages() %}
            {% for message in messages %}
                <div class="flash">{{ message }}</div>
            {% endfor %}
        {% endwith %}

        {{ content|safe }}
    </main>

    <footer class="footer">
        Grade 4 Division Homework · Learn, Practise, Improve
    </footer>

</body>
</html>
"""


def render_page(template, title="Division Academy", **context):
    inner_html = render_template_string(template, **context)

    return render_template_string(
        BASE_TEMPLATE,
        content=inner_html,
        title=title
    )


# ==================================================
# ACCESS CONTROL
# ==================================================

def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please create a student account or login.")
            return redirect(url_for("register"))
        return function(*args, **kwargs)
    return wrapper


def student_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("register"))

        if session.get("role") != "student":
            flash("This page is for students.")
            return redirect(url_for("teacher_dashboard"))

        return function(*args, **kwargs)
    return wrapper


def teacher_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("login"))

        if session.get("role") != "teacher":
            flash("Teacher access only.")
            return redirect(url_for("home"))

        return function(*args, **kwargs)
    return wrapper


# ==================================================
# HOME
# ==================================================

@app.route("/")
def home():
    if session.get("role") == "teacher":
        return redirect(url_for("teacher_dashboard"))

    if session.get("role") == "student":
        return redirect(url_for("homework"))

    return redirect(url_for("register"))


# ==================================================
# STUDENT REGISTRATION
# CREATE ACCOUNT AND OPEN QUESTIONS AUTOMATICALLY
# ==================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if session.get("role") == "student":
        return redirect(url_for("homework"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if len(username) < 3 or len(username) > 30:
            flash("Username must be between 3 and 30 characters.")
            return redirect(url_for("register"))

        if not username.replace("_", "").isalnum():
            flash("Username can contain only letters, numbers and underscores.")
            return redirect(url_for("register"))

        if len(password) < 6:
            flash("Password must contain at least 6 characters.")
            return redirect(url_for("register"))

        if password != confirm_password:
            flash("Passwords do not match.")
            return redirect(url_for("register"))

        conn = get_db()

        try:
            cursor = conn.execute("""
                INSERT INTO users (username, password, role)
                VALUES (?, ?, 'student')
            """, (
                username,
                generate_password_hash(password)
            ))

            conn.commit()

            # Automatically log in the newly registered student.
            session.clear()
            session["user_id"] = cursor.lastrowid
            session["username"] = username
            session["role"] = "student"

            return redirect(url_for("homework"))

        except sqlite3.IntegrityError:
            flash("This username already exists. Please choose another.")

        finally:
            conn.close()

    template = """
    <section class="hero">
        <h1>Welcome to Division Academy! ✨</h1>
        <p>Practise division, improve your maths skills and see your result instantly.</p>
    </section>

    <section class="card">
        <h2>🎓 Create Your Student Account</h2>
        <p class="muted">
            Register once and your homework will open automatically.
            You do not need to log in again after registration.
        </p>

        <form method="POST">
            <label class="field-label">Student Username</label>
            <input type="text" name="username"
                   minlength="3" maxlength="30"
                   placeholder="Choose a username"
                   autocomplete="username" required>

            <label class="field-label">Create Password</label>
            <input type="password" name="password"
                   minlength="6"
                   placeholder="At least 6 characters"
                   autocomplete="new-password" required>

            <label class="field-label">Confirm Password</label>
            <input type="password" name="confirm_password"
                   placeholder="Enter password again"
                   autocomplete="new-password" required>

            <button class="btn btn-full" type="submit">
                Create Account & Start Homework →
            </button>
        </form>

        <p class="muted" style="text-align:center; margin-top:20px;">
            Already have an account?
            <a href="{{ url_for('login') }}">Student / Teacher Login</a>
        </p>
    </section>
    """

    return render_page(template, title="Student Registration")


# ==================================================
# LOGIN
# ==================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        conn = get_db()

        user = conn.execute(
            "SELECT * FROM users WHERE username = ?",
            (username,)
        ).fetchone()

        conn.close()

        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]

            if user["role"] == "teacher":
                return redirect(url_for("teacher_dashboard"))

            return redirect(url_for("homework"))

        flash("Incorrect username or password.")

    template = """
    <section class="hero">
        <h1>Welcome Back 👋</h1>
        <p>Continue learning with Division Academy.</p>
    </section>

    <section class="card">
        <h2>Account Login</h2>

        <form method="POST">
            <label class="field-label">Username</label>
            <input type="text" name="username"
                   autocomplete="username" required>

            <label class="field-label">Password</label>
            <input type="password" name="password"
                   autocomplete="current-password" required>

            <button class="btn btn-full" type="submit">Login →</button>
        </form>

        <p class="muted" style="text-align:center; margin-top:20px;">
            New student?
            <a href="{{ url_for('register') }}">Create an account</a>
        </p>
    </section>
    """

    return render_page(template, title="Login")


# ==================================================
# STUDENT HOMEWORK
# ==================================================

@app.route("/homework")
@student_required
def homework():

    template = """
    <section class="hero">
        <h1>Let's Practise Division! 📚</h1>
        <p>Hello {{ username }}! Answer all 20 questions carefully.
           Your result will appear immediately after submission.</p>

        <div class="progress-wrap">
            <div class="progress-bar"></div>
        </div>

        <p style="margin-top:12px; font-weight:700;">
            20 Questions · 20 Marks · No Timer
        </p>
    </section>

    <form method="POST" action="{{ url_for('submit_homework') }}">

        {% for q in questions %}
            {% set question_index = loop.index0 %}

            <section class="question-card">
                <span class="question-number">
                    QUESTION {{ loop.index }} OF 20
                </span>

                <div class="question-text">
                    {{ q.question }}
                </div>

                {% for option in q.options %}
                    <label class="option">
                        <input
                            type="radio"
                            name="q{{ question_index }}"
                            value="{{ option }}"
                            required
                        >
                        <span>{{ option }}</span>
                    </label>
                {% endfor %}
            </section>
        {% endfor %}

        <section class="card">
            <h2>Ready to submit? 🎯</h2>
            <p class="muted">
                Check your answers before submitting your homework.
            </p>
            <button class="btn btn-green btn-full" type="submit">
                Submit My Homework ✓
            </button>
        </section>

    </form>
    """

    return render_page(
        template,
        title="Division Homework",
        questions=QUESTIONS,
        username=session["username"]
    )


# ==================================================
# SUBMIT AND MARK HOMEWORK
# ==================================================

@app.route("/submit", methods=["POST"])
@student_required
def submit_homework():

    score = 0
    submitted_answers = []

    for index, question in enumerate(QUESTIONS):
        selected = request.form.get(f"q{index}")

        try:
            selected_value = int(selected)
        except (TypeError, ValueError):
            selected_value = None

        if selected_value not in question["options"]:
            flash("Please answer all questions using the available options.")
            return redirect(url_for("homework"))

        correct = selected_value == question["answer"]

        if correct:
            score += 1

        submitted_answers.append({
            "question": question["question"],
            "selected": selected_value,
            "correct_answer": question["answer"],
            "correct": correct
        })

    total = len(QUESTIONS)
    percentage = round((score / total) * 100, 2)
    submitted_at = datetime.now().strftime("%d-%m-%Y %I:%M %p")

    conn = get_db()

    cursor = conn.execute("""
        INSERT INTO results
        (user_id, score, total, percentage, answers, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        session["user_id"],
        score,
        total,
        percentage,
        json.dumps(submitted_answers),
        submitted_at
    ))

    result_id = cursor.lastrowid

    conn.commit()
    conn.close()

    return redirect(url_for("result", result_id=result_id))


# ==================================================
# STUDENT RESULT
# ==================================================

@app.route("/result/<int:result_id>")
@student_required
def result(result_id):

    conn = get_db()

    result_data = conn.execute("""
        SELECT * FROM results
        WHERE id = ? AND user_id = ?
    """, (
        result_id,
        session["user_id"]
    )).fetchone()

    conn.close()

    if result_data is None:
        flash("Result not found.")
        return redirect(url_for("homework"))

    answers = json.loads(result_data["answers"] or "[]")

    template = """
    <section class="hero">
        <h1>Homework Completed! 🎉</h1>
        <p>Great effort, {{ username }}. Here is your result.</p>
    </section>

    <section class="card" style="text-align:center;">
        <p class="muted">YOUR SCORE</p>

        <div class="score">
            {{ result.score }} / {{ result.total }}
        </div>

        <h2>{{ result.percentage }}%</h2>

        {% if result.score >= 18 %}
            <p class="success-text">Outstanding work! 🌟</p>
        {% elif result.score >= 14 %}
            <p class="success-text">Very good! Keep it up! 👏</p>
        {% elif result.score >= 10 %}
            <p>Good effort! Keep practising. 👍</p>
        {% else %}
            <p>Keep learning. You can do better next time! 💪</p>
        {% endif %}

        <p class="muted">Submitted: {{ result.created_at }}</p>
    </section>

    <section class="card">
        <h2>Answer Review</h2>

        {% for answer in answers %}
            <div style="padding:13px 0; border-bottom:1px solid #e2e8f0;">
                <strong>Q{{ loop.index }}. {{ answer.question }}</strong>

                <p style="margin-bottom:4px;">
                    Your answer: {{ answer.selected }}
                </p>

                {% if answer.correct %}
                    <span class="success-text">✓ Correct</span>
                {% else %}
                    <span style="color:#dc2626; font-weight:700;">
                        ✗ Incorrect
                    </span>
                    <p class="muted">
                        Correct answer: {{ answer.correct_answer }}
                    </p>
                {% endif %}
            </div>
        {% endfor %}
    </section>

    <a class="btn btn-full" href="{{ url_for('homework') }}">
        Practise Again →
    </a>
    """

    return render_page(
        template,
        title="Your Result",
        result=result_data,
        answers=answers,
        username=session["username"]
    )


# ==================================================
# STUDENT HISTORY
# ==================================================

@app.route("/history")
@student_required
def history():

    conn = get_db()

    results = conn.execute("""
        SELECT * FROM results
        WHERE user_id = ?
        ORDER BY id DESC
    """, (session["user_id"],)).fetchall()

    conn.close()

    template = """
    <section class="hero">
        <h1>My Homework History</h1>
        <p>Review your previous homework attempts.</p>
    </section>

    <section class="card">
        <div class="table-wrap">
            <table>
                <tr>
                    <th>Date</th>
                    <th>Score</th>
                    <th>Percentage</th>
                </tr>

                {% for r in results %}
                <tr>
                    <td>{{ r.created_at }}</td>
                    <td>{{ r.score }} / {{ r.total }}</td>
                    <td>{{ r.percentage }}%</td>
                </tr>
                {% else %}
                <tr>
                    <td colspan="3">No homework submitted yet.</td>
                </tr>
                {% endfor %}
            </table>
        </div>
    </section>

    <a class="btn btn-secondary" href="{{ url_for('homework') }}">
        Back to Homework
    </a>
    """

    return render_page(
        template,
        title="My History",
        results=results
    )


# ==================================================
# TEACHER DASHBOARD
# ==================================================

@app.route("/teacher")
@teacher_required
def teacher_dashboard():

    conn = get_db()

    students = conn.execute("""
        SELECT id, username
        FROM users
        WHERE role = 'student'
        ORDER BY username
    """).fetchall()

    results = conn.execute("""
        SELECT
            results.id,
            users.username,
            results.score,
            results.total,
            results.percentage,
            results.created_at
        FROM results
        JOIN users ON users.id = results.user_id
        ORDER BY results.id DESC
    """).fetchall()

    total_attempts = len(results)
    average_score = (
        round(sum(r["score"] for r in results) / total_attempts, 2)
        if total_attempts else 0
    )

    conn.close()

    template = """
    <section class="hero">
        <h1>Teacher Dashboard 👩‍🏫</h1>
        <p>Welcome, {{ username }}. Manage students and review homework results.</p>
    </section>

    <section class="card">
        <div class="stat-grid">
            <div class="stat">
                Registered Students
                <strong>{{ students|length }}</strong>
            </div>

            <div class="stat">
                Total Submissions
                <strong>{{ total_attempts }}</strong>
            </div>

            <div class="stat">
                Average Score
                <strong>{{ average_score }}/20</strong>
            </div>
        </div>

        <p style="margin-top:22px;">
            <a class="btn btn-green" href="{{ url_for('download_pdf') }}">
                Download Results PDF ↓
            </a>
        </p>
    </section>

    <section class="card">
        <h2>Registered Students</h2>

        <div class="table-wrap">
            <table>
                <tr>
                    <th>No.</th>
                    <th>Student Username</th>
                </tr>

                {% for student in students %}
                <tr>
                    <td>{{ loop.index }}</td>
                    <td>{{ student.username }}</td>
                </tr>
                {% else %}
                <tr><td colspan="2">No students registered.</td></tr>
                {% endfor %}
            </table>
        </div>
    </section>

    <section class="card">
        <h2>Homework Submissions</h2>

        <div class="table-wrap">
            <table>
                <tr>
                    <th>Student</th>
                    <th>Score</th>
                    <th>Percentage</th>
                    <th>Date</th>
                </tr>

                {% for r in results %}
                <tr>
                    <td>{{ r.username }}</td>
                    <td>{{ r.score }}/{{ r.total }}</td>
                    <td>{{ r.percentage }}%</td>
                    <td>{{ r.created_at }}</td>
                </tr>
                {% else %}
                <tr><td colspan="4">No submissions yet.</td></tr>
                {% endfor %}
            </table>
        </div>
    </section>
    """

    return render_page(
        template,
        title="Teacher Dashboard",
        username=session["username"],
        students=students,
        results=results,
        total_attempts=total_attempts,
        average_score=average_score
    )


# ==================================================
# TEACHER PDF REPORT
# ==================================================

@app.route("/download-pdf")
@teacher_required
def download_pdf():

    conn = get_db()

    results = conn.execute("""
        SELECT
            users.username,
            results.score,
            results.total,
            results.percentage,
            results.created_at
        FROM results
        JOIN users ON users.id = results.user_id
        ORDER BY results.id DESC
    """).fetchall()

    conn.close()

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=35,
        leftMargin=35,
        topMargin=35,
        bottomMargin=35
    )

    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph(
        "Grade 4 Division Homework",
        styles["Title"]
    ))

    story.append(Spacer(1, 10))

    story.append(Paragraph(
        "Student Results Report",
        styles["Heading2"]
    ))

    story.append(Spacer(1, 15))

    data = [[
        "Student",
        "Score",
        "Percentage",
        "Submission Date"
    ]]

    for r in results:
        data.append([
            r["username"],
            f'{r["score"]}/{r["total"]}',
            f'{r["percentage"]}%',
            r["created_at"]
        ])

    if not results:
        data.append(["No submissions", "-", "-", "-"])

    table = Table(
        data,
        repeatRows=1,
        colWidths=[115, 65, 85, 200]
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4338ca")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
            colors.white,
            colors.HexColor("#eef2ff")
        ])
    ]))

    story.append(table)
    document.build(story)

    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="grade4_division_results.pdf",
        mimetype="application/pdf"
    )


# ==================================================
# LOGOUT
# ==================================================

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("register"))


# ==================================================
# START APPLICATION
# ==================================================

if __name__ == "__main__":
    app.run(debug=True)
