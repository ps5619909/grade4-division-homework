
import os
import json
import sqlite3
from datetime import datetime
from functools import wraps
from io import BytesIO

from flask import (
    Flask, request, redirect, url_for, session,
    render_template_string, flash, send_file
)
from werkzeug.security import generate_password_hash, check_password_hash

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle


# --------------------------------------------------
# APP CONFIGURATION
# --------------------------------------------------

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")

DATABASE_PATH = os.environ.get("DATABASE_PATH", "homework.db")


# --------------------------------------------------
# DIVISION QUESTIONS
# --------------------------------------------------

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
    {"question": "187 ÷ 6", "options": [30, 31, 32, 33], "answer": 31},
    {"question": "239 ÷ 4", "options": [58, 59, 60, 61], "answer": 59},
    {"question": "358 ÷ 7", "options": [49, 50, 52, 51], "answer": 51},
    {"question": "96 pencils shared among 8 students. Each gets?",
     "options": [10, 11, 12, 14], "answer": 12},
    {"question": "135 cupcakes in 9 boxes. Each box?",
     "options": [12, 14, 15, 16], "answer": 15},
    {"question": "156 books on 6 shelves. Each shelf?",
     "options": [26, 25, 24, 27], "answer": 26},
    {"question": "247 oranges in bags of 5. Full bags?",
     "options": [47, 48, 49, 50], "answer": 49},
    {"question": "168 students, 42 per bus. Buses needed?",
     "options": [3, 4, 5, 6], "answer": 4}
]


# --------------------------------------------------
# DATABASE
# --------------------------------------------------

def get_db():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    db_folder = os.path.dirname(os.path.abspath(DATABASE_PATH))
    os.makedirs(db_folder, exist_ok=True)

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'student'
        )
    """)

    cursor.execute("""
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

    teacher_username = os.environ.get("TEACHER_USERNAME", "teacher")
    teacher_password = os.environ.get("TEACHER_PASSWORD", "Teacher@123")

    cursor.execute(
        "SELECT id FROM users WHERE username = ?",
        (teacher_username,)
    )

    if cursor.fetchone() is None:
        cursor.execute(
            "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
            (
                teacher_username,
                generate_password_hash(teacher_password),
                "teacher"
            )
        )

    conn.commit()
    conn.close()


init_db()


# --------------------------------------------------
# COMMON HTML TEMPLATE
# --------------------------------------------------

BASE = """
<!DOCTYPE html>
<html>
<head>
    <title>Grade 4 Division Homework</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <style>
        * { box-sizing: border-box; }

        body {
            margin: 0;
            padding: 20px;
            font-family: Arial, sans-serif;
            background: #f1f5f9;
            color: #1e293b;
        }

        .container {
            max-width: 900px;
            margin: 25px auto;
            background: white;
            padding: 28px;
            border-radius: 14px;
            box-shadow: 0 4px 18px rgba(0,0,0,0.08);
        }

        h1, h2 { color: #1d4ed8; }

        input, button {
            width: 100%;
            padding: 12px;
            margin: 8px 0;
            border-radius: 7px;
            font-size: 16px;
        }

        input {
            border: 1px solid #cbd5e1;
        }

        button, .btn {
            background: #2563eb;
            color: white;
            border: none;
            cursor: pointer;
            text-decoration: none;
            display: inline-block;
            text-align: center;
            padding: 11px 16px;
            border-radius: 7px;
            margin: 5px 3px;
        }

        button:hover, .btn:hover { background: #1d4ed8; }

        .secondary { background: #475569; }
        .danger { background: #dc2626; }

        .question {
            padding: 16px;
            margin: 16px 0;
            background: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 9px;
        }

        .option {
            display: block;
            padding: 9px;
            margin: 6px 0;
            background: white;
            border: 1px solid #e2e8f0;
            border-radius: 6px;
        }

        .option input {
            width: auto;
            margin-right: 8px;
        }

        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 15px;
        }

        th, td {
            border: 1px solid #cbd5e1;
            padding: 10px;
            text-align: left;
        }

        th { background: #dbeafe; }

        .message {
            background: #fef3c7;
            padding: 10px;
            border-radius: 7px;
            margin: 10px 0;
        }

        .score {
            font-size: 30px;
            font-weight: bold;
            color: #15803d;
        }

        .nav { margin-bottom: 15px; }

        @media (max-width: 600px) {
            body { padding: 8px; }
            .container { padding: 16px; margin: 10px auto; }
            table { font-size: 13px; }
            th, td { padding: 7px; }
        }
    </style>
</head>

<body>
<div class="container">

    <div class="nav">
        {% if session.get('user_id') %}
            <a class="btn secondary" href="{{ url_for('logout') }}">Logout</a>
        {% endif %}
    </div>

    {% with messages = get_flashed_messages() %}
        {% for message in messages %}
            <div class="message">{{ message }}</div>
        {% endfor %}
    {% endwith %}

    {{ content|safe }}

</div>
</body>
</html>
"""


def page(content, **context):
    return render_template_string(BASE, content=content, **context)


# --------------------------------------------------
# LOGIN PROTECTION
# --------------------------------------------------

def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please login first.")
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return wrapper


def teacher_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("login"))

        if session.get("role") != "teacher":
            flash("Teacher access only.")
            return redirect(url_for("student_dashboard"))

        return function(*args, **kwargs)
    return wrapper


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.route("/")
def home():
    if session.get("role") == "teacher":
        return redirect(url_for("teacher_dashboard"))

    if session.get("role") == "student":
        return redirect(url_for("student_dashboard"))

    return redirect(url_for("login"))


# --------------------------------------------------
# REGISTER
# --------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if len(username) < 3 or len(password) < 4:
            flash("Username must have at least 3 characters and password at least 4.")
            return redirect(url_for("register"))

        conn = get_db()

        try:
            conn.execute(
                "INSERT INTO users (username, password, role) VALUES (?, ?, ?)",
                (username, generate_password_hash(password), "student")
            )
            conn.commit()
            flash("Registration successful. Please login.")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:
            flash("Username already exists. Choose another username.")
            return redirect(url_for("register"))

        finally:
            conn.close()

    content = """
    <h1>Student Registration</h1>

    <form method="POST">
        <label>Choose Username</label>
        <input name="username" required minlength="3" placeholder="Enter username">

        <label>Choose Password</label>
        <input type="password" name="password" required minlength="4"
               placeholder="Enter password">

        <button type="submit">Register</button>
    </form>

    <p>Already registered? <a href="/login">Login here</a></p>
    """

    return page(content)


# --------------------------------------------------
# LOGIN
# --------------------------------------------------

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

            return redirect(url_for("student_dashboard"))

        flash("Incorrect username or password.")

    content = """
    <h1>Grade 4 Division Homework</h1>
    <h2>Login</h2>

    <form method="POST">
        <label>Username</label>
        <input name="username" required placeholder="Enter username">

        <label>Password</label>
        <input type="password" name="password" required placeholder="Enter password">

        <button type="submit">Login</button>
    </form>

    <p>New student? <a href="/register">Register here</a></p>
    """

    return page(content)


# --------------------------------------------------
# STUDENT DASHBOARD
# --------------------------------------------------

@app.route("/student")
@login_required
def student_dashboard():

    if session.get("role") != "student":
        return redirect(url_for("teacher_dashboard"))

    conn = get_db()

    results = conn.execute("""
        SELECT * FROM results
        WHERE user_id = ?
        ORDER BY id DESC
    """, (session["user_id"],)).fetchall()

    best = conn.execute("""
        SELECT MAX(score) AS best_score
        FROM results WHERE user_id = ?
    """, (session["user_id"],)).fetchone()

    conn.close()

    best_score = best["best_score"] if best["best_score"] is not None else 0

    content = """
    <h1>Welcome, {{ username }}!</h1>
    <h2>Student Dashboard</h2>

    <p><strong>Best Score:</strong> {{ best_score }} / 20</p>
    <p><strong>Total Attempts:</strong> {{ attempts }}</p>

    <a class="btn" href="/homework">Start Homework</a>
    <a class="btn secondary" href="/history">My Results</a>
    <a class="btn secondary" href="/ranking">Student Ranking</a>
    """

    return page(
        content,
        username=session["username"],
        best_score=best_score,
        attempts=len(results)
    )


# --------------------------------------------------
# HOMEWORK
# --------------------------------------------------

@app.route("/homework")
@login_required
def homework():

    if session.get("role") != "student":
        return redirect(url_for("teacher_dashboard"))

    content = """
    <h1>Grade 4 Division Homework</h1>
    <p>Answer all 20 questions. Select one option for each question.</p>

    <form method="POST" action="/submit">

    {% for q in questions %}
        <div class="question">
            <h3>Question {{ loop.index }}: {{ q.question }}</h3>

            {% for option in q.options %}
                <label class="option">
                    <input type="radio"
                           name="q{{ loop.index0 }}"
                           value="{{ option }}"
                           required>
                    {{ option }}
                </label>
            {% endfor %}
        </div>
    {% endfor %}

        <button type="submit">Submit Homework</button>
    </form>
    """

    return page(content, questions=QUESTIONS)


# --------------------------------------------------
# SUBMIT HOMEWORK
# --------------------------------------------------

@app.route("/submit", methods=["POST"])
@login_required
def submit_homework():

    if session.get("role") != "student":
        return redirect(url_for("teacher_dashboard"))

    score = 0
    submitted_answers = []

    for index, question in enumerate(QUESTIONS):
        selected = request.form.get(f"q{index}")

        try:
            selected_value = int(selected)
        except (TypeError, ValueError):
            selected_value = None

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
    created_at = datetime.now().strftime("%d-%m-%Y %I:%M %p")

    conn = get_db()

    conn.execute("""
        INSERT INTO results
        (user_id, score, total, percentage, answers, created_at)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        session["user_id"],
        score,
        total,
        percentage,
        json.dumps(submitted_answers),
        created_at
    ))

    conn.commit()
    conn.close()

    return redirect(url_for("result", score=score))


# --------------------------------------------------
# RESULT
# --------------------------------------------------

@app.route("/result")
@login_required
def result():

    score = request.args.get("score", "0")

    try:
        score = int(score)
    except ValueError:
        score = 0

    score = max(0, min(score, len(QUESTIONS)))
    percentage = round(score / len(QUESTIONS) * 100, 2)

    content = """
    <h1>Homework Submitted Successfully!</h1>

    <h2>Your Result</h2>

    <p class="score">{{ score }} / 20</p>
    <h2>{{ percentage }}%</h2>

    {% if score >= 18 %}
        <h2>Excellent work! 🌟</h2>
    {% elif score >= 14 %}
        <h2>Very good! Keep practising! 👏</h2>
    {% elif score >= 10 %}
        <h2>Good effort! Keep learning! 👍</h2>
    {% else %}
        <h2>Keep practising. You can improve! 💪</h2>
    {% endif %}

    <a class="btn" href="/homework">Try Again</a>
    <a class="btn secondary" href="/student">Dashboard</a>
    """

    return page(content, score=score, percentage=percentage)


# --------------------------------------------------
# STUDENT HISTORY
# --------------------------------------------------

@app.route("/history")
@login_required
def history():

    if session.get("role") != "student":
        return redirect(url_for("teacher_dashboard"))

    conn = get_db()

    results = conn.execute("""
        SELECT * FROM results
        WHERE user_id = ?
        ORDER BY id DESC
    """, (session["user_id"],)).fetchall()

    conn.close()

    content = """
    <h1>My Homework History</h1>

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
        <tr><td colspan="3">No homework submitted yet.</td></tr>
        {% endfor %}
    </table>

    <a class="btn secondary" href="/student">Back to Dashboard</a>
    """

    return page(content, results=results)


# --------------------------------------------------
# STUDENT RANKING
# --------------------------------------------------

@app.route("/ranking")
@login_required
def ranking():

    conn = get_db()

    rankings = conn.execute("""
        SELECT
            users.username,
            MAX(results.score) AS best_score,
            MAX(results.percentage) AS best_percentage
        FROM users
        JOIN results ON users.id = results.user_id
        WHERE users.role = 'student'
        GROUP BY users.id
        ORDER BY best_score DESC, users.username ASC
    """).fetchall()

    conn.close()

    content = """
    <h1>Student Ranking</h1>

    <table>
        <tr>
            <th>Rank</th>
            <th>Student</th>
            <th>Best Score</th>
            <th>Percentage</th>
        </tr>

        {% for r in rankings %}
        <tr>
            <td>{{ loop.index }}</td>
            <td>{{ r.username }}</td>
            <td>{{ r.best_score }} / 20</td>
            <td>{{ r.best_percentage }}%</td>
        </tr>
        {% else %}
        <tr><td colspan="4">No results available yet.</td></tr>
        {% endfor %}
    </table>

    <a class="btn secondary" href="/student">Back to Dashboard</a>
    """

    return page(content, rankings=rankings)


# --------------------------------------------------
# TEACHER DASHBOARD
# --------------------------------------------------

@app.route("/teacher")
@teacher_required
def teacher_dashboard():

    conn = get_db()

    students = conn.execute("""
        SELECT id, username FROM users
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

    conn.close()

    content = """
    <h1>Teacher Dashboard</h1>
    <h2>Welcome, {{ username }}</h2>

    <p><strong>Total Students:</strong> {{ students|length }}</p>
    <p><strong>Total Submissions:</strong> {{ results|length }}</p>

    <a class="btn" href="/download-pdf">Download Results PDF</a>
    <a class="btn secondary" href="/ranking">Student Ranking</a>

    <h2>Registered Students</h2>

    <table>
        <tr><th>Student Username</th></tr>
        {% for s in students %}
        <tr><td>{{ s.username }}</td></tr>
        {% else %}
        <tr><td>No students registered.</td></tr>
        {% endfor %}
    </table>

    <h2>Homework Submissions</h2>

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
            <td>{{ r.score }} / {{ r.total }}</td>
            <td>{{ r.percentage }}%</td>
            <td>{{ r.created_at }}</td>
        </tr>
        {% else %}
        <tr><td colspan="4">No submissions yet.</td></tr>
        {% endfor %}
    </table>
    """

    return page(
        content,
        username=session["username"],
        students=students,
        results=results
    )


# --------------------------------------------------
# DOWNLOAD RESULTS PDF
# --------------------------------------------------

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

    story.append(Paragraph("Grade 4 Division Homework", styles["Title"]))
    story.append(Spacer(1, 12))
    story.append(Paragraph("Student Results Report", styles["Heading2"]))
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

    table = Table(data, repeatRows=1)

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563eb")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#eff6ff")])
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


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for("login"))


# --------------------------------------------------
# RUN APP
# --------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)
