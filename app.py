
import os
import sqlite3
from io import BytesIO
from datetime import datetime
from functools import wraps

from flask import (
    Flask, request, redirect, url_for, session,
    flash, render_template_string, send_file
)
from werkzeug.security import generate_password_hash, check_password_hash
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")

DATABASE = os.environ.get(
    "DATABASE_PATH",
    os.path.join(app.root_path, "homework.db")
)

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

        username = os.environ.get("TEACHER_USERNAME", "teacher")
        password = os.environ.get("TEACHER_PASSWORD", "Teacher@123")

        teacher = db.execute(
            "SELECT id FROM users WHERE username=?", (username,)
        ).fetchone()

        if not teacher:
            db.execute(
                "INSERT INTO users(username,password,role) VALUES(?,?,?)",
                (username, generate_password_hash(password), "teacher")
            )


init_db()


def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper


BASE_STYLE = """
<style>
* { box-sizing: border-box; }
body {
    margin: 0;
    font-family: Arial, sans-serif;
    background: #f1f5f9;
    color: #1e293b;
}
.nav {
    background: #172554;
    color: white;
    padding: 18px 6%;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
}
.nav a { color: white; text-decoration: none; margin-left: 15px; }
.container { max-width: 1100px; margin: 30px auto; padding: 0 18px; }
.card {
    background: white;
    padding: 24px;
    border-radius: 14px;
    margin-bottom: 20px;
    box-shadow: 0 4px 15px #0000000b;
}
h1, h2 { color: #1e3a8a; }
input[type=text], input[type=password] {
    width: 100%; padding: 13px; margin: 8px 0 18px;
    border: 1px solid #cbd5e1; border-radius: 8px;
}
button, .btn {
    background: #2563eb; color: white; border: 0;
    padding: 12px 20px; border-radius: 8px;
    text-decoration: none; cursor: pointer; display: inline-block;
}
button:hover, .btn:hover { background: #1d4ed8; }
.question {
    padding: 18px; background: #f8fafc;
    border: 1px solid #e2e8f0; border-radius: 10px;
    margin: 14px 0;
}
.option { display: inline-block; margin: 10px 18px 5px 0; }
.stats {
    display: grid;
    grid-template-columns: repeat(auto-fit,minmax(170px,1fr));
    gap: 15px;
}
.stat {
    background: #eff6ff; padding: 20px; border-radius: 12px;
}
.stat strong { display: block; font-size: 28px; color: #1d4ed8; }
table { width: 100%; border-collapse: collapse; margin-top: 15px; }
th, td { padding: 12px; border-bottom: 1px solid #e2e8f0; text-align: left; }
th { background: #eaf0ff; color: #1e3a8a; }
.message { padding: 12px; background: #fef3c7; border-radius: 8px; }
.small { color: #64748b; font-size: 14px; }
@media(max-width:600px) {
    .container { margin-top: 15px; }
    .nav { padding: 15px; }
    th,td { padding: 8px; font-size: 13px; }
}
</style>
"""

def page(title, content, **context):
    template = """
    <!DOCTYPE html>
    <html>
    <head>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>{{ title }}</title>
        """ + BASE_STYLE + """
    </head>
    <body>
        <div class="nav">
            <strong>📚 Grade 4 Division Homework</strong>
            <div>
                {% if session.get('user_id') %}
                    <span>{{ session.get('username') }}</span>
                    <a href="{{ url_for('logout') }}">Logout</a>
                {% endif %}
            </div>
        </div>
        <div class="container">
            {% for message in get_flashed_messages() %}
                <p class="message">{{ message }}</p>
            {% endfor %}
            """ + content + """
        </div>
    </body>
    </html>
    """
    return render_template_string(template, title=title, **context)


@app.route("/")
def home():
    if session.get("user_id"):
        if session.get("role") == "teacher":
            return redirect(url_for("teacher_dashboard"))
        return redirect(url_for("student_dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        with get_db() as db:
            user = db.execute(
                "SELECT * FROM users WHERE username=?", (username,)
            ).fetchone()

        if user and check_password_hash(user["password"], password):
            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            session["role"] = user["role"]
            return redirect(url_for("home"))

        flash("Incorrect username or password.")

    content = """
    <div class="card" style="max-width:480px;margin:50px auto">
        <h1>Welcome back!</h1>
        <p class="small">Login to your homework account.</p>
        <form method="POST">
            <label>Username</label>
            <input type="text" name="username" required>
            <label>Password</label>
            <input type="password" name="password" required>
            <button type="submit">Login</button>
        </form>
        <p>New student? <a href="{{ url_for('register') }}">Register here</a></p>
    </div>
    """
    return page("Login", content)


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if len(username) < 3 or len(password) < 6:
            flash("Username needs 3 characters and password needs 6.")
            return redirect(url_for("register"))

        try:
            with get_db() as db:
                db.execute(
                    "INSERT INTO users(username,password,role) VALUES(?,?,?)",
                    (username, generate_password_hash(password), "student")
                )
            flash("Registration successful. Please log in.")
            return redirect(url_for("login"))
        except sqlite3.IntegrityError:
            flash("That username already exists.")

    content = """
    <div class="card" style="max-width:480px;margin:50px auto">
        <h1>Student Registration</h1>
        <form method="POST">
            <label>Choose username</label>
            <input type="text" name="username" required>
            <label>Choose password</label>
            <input type="password" name="password" minlength="6" required>
            <button type="submit">Create Account</button>
        </form>
        <p><a href="{{ url_for('login') }}">Back to login</a></p>
    </div>
    """
    return page("Registration", content)


@app.route("/student")
@login_required
def student_dashboard():
    if session.get("role") != "student":
        return redirect(url_for("teacher_dashboard"))

    with get_db() as db:
        attempts = db.execute(
            "SELECT COUNT(*) AS n FROM results WHERE student_id=?",
            (session["user_id"],)
        ).fetchone()["n"]

        best = db.execute(
            "SELECT MAX(score) AS best FROM results WHERE student_id=?",
            (session["user_id"],)
        ).fetchone()["best"]

    content = """
    <h1>Student Dashboard 👋</h1>
    <div class="stats">
        <div class="stat"><span>Total attempts</span><strong>{{ attempts }}</strong></div>
        <div class="stat"><span>Best score</span><strong>{{ best if best is not none else '-' }}/20</strong></div>
        <div class="stat"><span>Best percentage</span><strong>{{ ((best / 20) * 100)|round|int if best is not none else 0 }}%</strong></div>
    </div>
    <div class="card">
        <h2>Division Homework</h2>
        <p>Answer all 20 questions. Each question carries one mark.</p>
        <a class="btn" href="{{ url_for('homework') }}">Start Homework</a>
        <a class="btn" href="{{ url_for('history') }}">My Homework History</a>
    </div>
    <div class="card">
        <h2>Student Ranking</h2>
        <p>See your position among students.</p>
        <a class="btn" href="{{ url_for('ranking') }}">View Ranking</a>
    </div>
    """
    return page("Student Dashboard", content, attempts=attempts, best=best)


@app.route("/homework")
@login_required
def homework():
    if session.get("role") != "student":
        return redirect(url_for("teacher_dashboard"))

    content = """
    <div class="card">
        <h1>Grade 4 Division Homework</h1>
        <p>Answer all 20 questions. No timer.</p>
        <form method="POST" action="{{ url_for('submit_homework') }}">
        {% for q in questions %}
            {% set qi = loop.index0 %}
            <div class="question">
                <h3>{{ loop.index }}. {{ q.question }}</h3>
                {% for option in q.options %}
                    <label class="option">
                        <input type="radio" name="q{{ qi }}" value="{{ option }}" required>
                        {{ option }}
                    </label>
                {% endfor %}
            </div>
        {% endfor %}
        <button type="submit">Submit Homework</button>
        </form>
    </div>
    """
    return page("Homework", content, questions=QUESTIONS)


@app.route("/submit", methods=["POST"])
@login_required
def submit_homework():
    if session.get("role") != "student":
        return redirect(url_for("teacher_dashboard"))

    score = 0

    for index, question in enumerate(QUESTIONS):
        selected = request.form.get(f"q{index}")
        if selected is None:
            flash("Please answer all questions.")
            return redirect(url_for("homework"))
        try:
            if int(selected) == question["answer"]:
                score += 1
        except ValueError:
            flash("Invalid answer.")
            return redirect(url_for("homework"))

    percentage = round(score / len(QUESTIONS) * 100, 2)

    with get_db() as db:
        db.execute(
            """INSERT INTO results
            (student_id,score,total,submitted_at) VALUES(?,?,?,?)""",
            (
                session["user_id"], score, len(QUESTIONS),
                datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            )
        )

    content = """
    <div class="card" style="text-align:center">
        <h1>Homework Submitted! 🎉</h1>
        <div class="stat">
            <span>Your Score</span>
            <strong>{{ score }}/20</strong>
            <h2>{{ percentage }}%</h2>
        </div>
        <h2>{{ message }}</h2>
        <a class="btn" href="{{ url_for('student_dashboard') }}">Dashboard</a>
        <a class="btn" href="{{ url_for('history') }}">View History</a>
    </div>
    """
    if score >= 18:
        message = "Excellent work!"
    elif score >= 14:
        message = "Very good!"
    elif score >= 10:
        message = "Good effort. Keep practising!"
    else:
        message = "Keep practising. You can improve!"

    return page(
        "Your Result", content,
        score=score, percentage=percentage, message=message
    )


@app.route("/history")
@login_required
def history():
    if session.get("role") != "student":
        return redirect(url_for("teacher_dashboard"))

    with get_db() as db:
        records = db.execute(
            """SELECT score,total,submitted_at FROM results
            WHERE student_id=? ORDER BY id DESC""",
            (session["user_id"],)
        ).fetchall()

    content = """
    <div class="card">
        <h1>My Homework History</h1>
        <table>
            <tr><th>Date</th><th>Marks</th><th>Percentage</th></tr>
            {% for r in records %}
            <tr>
                <td>{{ r.submitted_at }}</td>
                <td>{{ r.score }}/{{ r.total }}</td>
                <td>{{ ((r.score / r.total) * 100)|round(2) }}%</td>
            </tr>
            {% else %}
            <tr><td colspan="3">No submissions yet.</td></tr>
            {% endfor %}
        </table>
        <br><a class="btn" href="{{ url_for('student_dashboard') }}">Back to Dashboard</a>
    </div>
    """
    return page("Homework History", content, records=records)


def get_rankings():
    with get_db() as db:
        return db.execute("""
            SELECT u.username,
                   MAX(r.score) AS best_score,
                   COUNT(r.id) AS attempts,
                   MAX(r.submitted_at) AS latest_submission
            FROM users u
            JOIN results r ON r.student_id = u.id
            WHERE u.role = 'student'
            GROUP BY u.id, u.username
            ORDER BY best_score DESC, u.username ASC
        """).fetchall()


@app.route("/ranking")
@login_required
def ranking():
    rankings = get_rankings()

    content = """
    <div class="card">
        <h1>🏆 Student Rankings</h1>
        <p>Rankings are based on each student's best score.</p>
        <table>
            <tr><th>Rank</th><th>Student</th><th>Best Marks</th><th>Percentage</th><th>Attempts</th></tr>
            {% for r in rankings %}
            <tr>
                <td>{{ loop.index }}</td>
                <td>{{ r.username }}</td>
                <td>{{ r.best_score }}/20</td>
                <td>{{ ((r.best_score / 20) * 100)|round|int }}%</td>
                <td>{{ r.attempts }}</td>
            </tr>
            {% else %}
            <tr><td colspan="5">No student results available.</td></tr>
            {% endfor %}
        </table>
    </div>
    """
    return page("Student Rankings", content, rankings=rankings)


@app.route("/teacher")
@login_required
def teacher_dashboard():
    if session.get("role") != "teacher":
        return redirect(url_for("student_dashboard"))

    rankings = get_rankings()

    with get_db() as db:
        total_students = db.execute(
            "SELECT COUNT(*) AS n FROM users WHERE role='student'"
        ).fetchone()["n"]

        total_submissions = db.execute(
            "SELECT COUNT(*) AS n FROM results"
        ).fetchone()["n"]

        average = db.execute(
            "SELECT AVG(score) AS avg FROM results"
        ).fetchone()["avg"]

        recent = db.execute("""
            SELECT u.username,r.score,r.total,r.submitted_at
            FROM results r JOIN users u ON u.id=r.student_id
            ORDER BY r.id DESC LIMIT 50
        """).fetchall()

    content = """
    <h1>Teacher Dashboard 👩‍🏫</h1>
    <div class="stats">
        <div class="stat"><span>Total students</span><strong>{{ total_students }}</strong></div>
        <div class="stat"><span>Submissions</span><strong>{{ total_submissions }}</strong></div>
        <div class="stat"><span>Average marks</span><strong>{{ average|round(2) if average is not none else 0 }}/20</strong></div>
    </div>

    <div class="card">
        <h2>🏆 Student Rankings</h2>
        <table>
            <tr><th>Rank</th><th>Student</th><th>Best Marks</th><th>Percentage</th><th>Attempts</th></tr>
            {% for r in rankings %}
            <tr>
                <td>{{ loop.index }}</td>
                <td>{{ r.username }}</td>
                <td>{{ r.best_score }}/20</td>
                <td>{{ ((r.best_score / 20) * 100)|round|int }}%</td>
                <td>{{ r.attempts }}</td>
            </tr>
            {% else %}
            <tr><td colspan="5">No results yet.</td></tr>
            {% endfor %}
        </table>
    </div>

    <div class="card">
        <h2>Recent Homework Submissions</h2>
        <table>
            <tr><th>Student</th><th>Marks</th><th>Percentage</th><th>Date</th></tr>
            {% for r in recent %}
            <tr>
                <td>{{ r.username }}</td>
                <td>{{ r.score }}/{{ r.total }}</td>
                <td>{{ ((r.score / r.total) * 100)|round(2) }}%</td>
                <td>{{ r.submitted_at }}</td>
            </tr>
            {% else %}
            <tr><td colspan="4">No submissions yet.</td></tr>
            {% endfor %}
        </table>
        <br>
        <a class="btn" href="{{ url_for('download_pdf') }}">Download PDF Results</a>
        <a class="btn" href="{{ url_for('ranking') }}">Full Ranking</a>
    </div>
    """
    return page(
        "Teacher Dashboard", content,
        total_students=total_students,
        total_submissions=total_submissions,
        average=average,
        rankings=rankings,
        recent=recent
    )


@app.route("/download-pdf")
@login_required
def download_pdf():
    if session.get("role") != "teacher":
        return redirect(url_for("student_dashboard"))

    with get_db() as db:
        results = db.execute("""
            SELECT u.username,r.score,r.total,r.submitted_at
            FROM results r JOIN users u ON u.id=r.student_id
            ORDER BY r.score DESC, r.submitted_at DESC
        """).fetchall()

    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph("Grade 4 Division Homework Results", styles["Title"]),
        Spacer(1, 15),
        Paragraph(
            "Generated: " + datetime.now().strftime("%d-%m-%Y %H:%M"),
            styles["Normal"]
        ),
        Spacer(1, 15)
    ]

    data = [["Student", "Marks", "Percentage", "Submission Date"]]

    for r in results:
        percentage = round((r["score"] / r["total"]) * 100, 2)
        data.append([
            r["username"],
            f'{r["score"]}/{r["total"]}',
            f"{percentage}%",
            r["submitted_at"]
        ])

    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#eff6ff")])
    ]))

    elements.append(table)
    doc.build(elements)
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="Grade4_Division_Results.pdf",
        mimetype="application/pdf"
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
