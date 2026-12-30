GRADE 4 DIVISION HOMEWORK WEBSITE

WHAT IT DOES
- Student registration and login
- 20 division questions
- Automatic score out of 20
- Teacher dashboard with student list and submissions
- Teacher can open each submission and review every answer

RUN LOCALLY
1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Run:  pip install -r requirements.txt
4. Run:  python app.py
5. Open: http://127.0.0.1:5000

TEACHER LOGIN (DEFAULT DEMO)
Username: teacher
Password: ChangeMe123!

IMPORTANT SECURITY / INTERNET HOSTING
- Change the default teacher password before sharing this site.
- Set environment variables SECRET_KEY, TEACHER_USERNAME and TEACHER_PASSWORD.
- This project is ready to run as a small Flask app, but it is not yet published on the internet.
- To let students submit from different homes/devices, deploy it to a Python hosting service and use persistent storage for homework.db.
- Use HTTPS and a persistent database volume in production. Do not use the Flask development server for public production hosting.
- Student accounts and submissions are stored in the server's SQLite database, not in each student's browser.
