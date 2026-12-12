
import os
import csv
import io
import json
from decimal import Decimal
from datetime import date
from functools import wraps

import psycopg
from psycopg.rows import dict_row

from flask import (
    Flask, request, redirect, url_for,
    session, flash, render_template_string, Response
)

# Create Flask application
app = Flask(__name__)

# Read configuration from environment variables
app.secret_key = os.environ["SECRET_KEY"]

DATABASE_URL = os.environ["DATABASE_URL"]
APP_PASSWORD = os.environ["APP_PASSWORD"]


# Connect to Neon PostgreSQL database
def get_db():
    return psycopg.connect(
        DATABASE_URL,
        row_factory=dict_row
    )


# Create student table
def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS students (
                student_id VARCHAR(30) PRIMARY KEY,
                name VARCHAR(100) NOT NULL,
                gender VARCHAR(20) NOT NULL,
                age INTEGER NOT NULL,
                department VARCHAR(50) NOT NULL,
                email VARCHAR(120) NOT NULL,
                phone VARCHAR(20) NOT NULL,
                city VARCHAR(60) NOT NULL,
                marks NUMERIC(5,2) NOT NULL,
                scholarship_fee NUMERIC(10,2) NOT NULL,
                join_date DATE NOT NULL
            )
        """)


# Restrict pages to logged-in users
def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("logged_in"):
            return redirect(url_for("login"))
        return function(*args, **kwargs)
    return wrapper


# Login page
LOGIN_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>Student Management Login</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body {
            font-family: Arial;
            background: #eef2f7;
            padding: 40px 15px;
        }
        .container {
            max-width: 380px;
            margin: auto;
            background: white;
            padding: 25px;
            border-radius: 12px;
        }
        input, button {
            width: 100%;
            padding: 12px;
            margin-top: 12px;
            box-sizing: border-box;
        }
        button {
            background: #1769aa;
            color: white;
            border: none;
            cursor: pointer;
        }
    </style>
</head>
<body>
    <div class="container">
        <h2>Student Management System</h2>
        <form method="POST">
            <label>Application Password</label>
            <input type="password" name="password" required>
            <button type="submit">Login</button>
        </form>
        {% for message in get_flashed_messages() %}
            <p>{{ message }}</p>
        {% endfor %}
    </div>
</body>
</html>
"""


# Main application page
HOME_PAGE = """
<!DOCTYPE html>
<html>
<head>
    <title>Student Management System</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <style>
        body {
            font-family: Arial, sans-serif;
            background: #f2f5f9;
            margin: 0;
            padding: 20px;
        }
        .container {
            max-width: 1100px;
            margin: auto;
        }
        .panel {
            background: white;
            padding: 20px;
            margin-bottom: 20px;
            border-radius: 10px;
        }
        .form-grid {
            display: grid;
            grid-template-columns: repeat(
                auto-fit, minmax(220px, 1fr)
            );
            gap: 12px;
        }
        input, select, button {
            width: 100%;
            padding: 11px;
            box-sizing: border-box;
            margin-top: 6px;
        }
        button, .link-button {
            background: #1769aa;
            color: white;
            border: none;
            border-radius: 5px;
            padding: 11px;
            cursor: pointer;
            text-decoration: none;
            display: inline-block;
        }
        .actions {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            margin-bottom: 15px;
        }
        .table-wrap {
            overflow-x: auto;
        }
        table {
            border-collapse: collapse;
            width: 100%;
            background: white;
        }
        th, td {
            border: 1px solid #ddd;
            padding: 9px;
            text-align: left;
            white-space: nowrap;
        }
        th {
            background: #1769aa;
            color: white;
        }
        .message {
            background: #e1f5e7;
            padding: 10px;
            margin-bottom: 10px;
        }
        @media (max-width: 600px) {
            body {
                padding: 10px;
            }
        }
    </style>
</head>

<body>
<div class="container">

    <h1>Student Management System</h1>
    <p>Enter and manage student records in the shared database.</p>

    {% for message in get_flashed_messages() %}
        <div class="message">{{ message }}</div>
    {% endfor %}

    <div class="panel">
        <h2>Enter Student Details</h2>

        <form action="/add" method="POST">
            <div class="form-grid">

                <div>
                    <label>Student ID</label>
                    <input name="student_id" required>
                </div>

                <div>
                    <label>Name</label>
                    <input name="name" required>
                </div>

                <div>
                    <label>Gender</label>
                    <select name="gender" required>
                        <option value="">Select Gender</option>
                        <option>Male</option>
                        <option>Female</option>
                        <option>Other</option>
                    </select>
                </div>

                <div>
                    <label>Age</label>
                    <input type="number" name="age"
                           min="17" max="100" required>
                </div>

                <div>
                    <label>Department</label>
                    <input name="department" required>
                </div>

                <div>
                    <label>Email</label>
                    <input type="email" name="email" required>
                </div>

                <div>
                    <label>Phone</label>
                    <input type="tel" name="phone" required>
                </div>

                <div>
                    <label>City</label>
                    <input name="city" required>
                </div>

                <div>
                    <label>Marks</label>
                    <input type="number" name="marks"
                           min="0" max="100" step="0.01" required>
                </div>

                <div>
                    <label>Scholarship Fee</label>
                    <input type="number" name="scholarship_fee"
                           min="0" step="0.01" required>
                </div>

                <div>
                    <label>Join Date</label>
                    <input type="date" name="join_date" required>
                </div>

            </div>

            <br>
            <button type="submit">Save Student Record</button>
        </form>
    </div>

    <div class="panel">
        <h2>Student Dataset</h2>

        <div class="actions">
            <a class="link-button" href="/export/csv">
                Download CSV
            </a>

            <a class="link-button" href="/export/json">
                Download JSON
            </a>

            <a class="link-button" href="/logout">
                Logout
            </a>
        </div>

        <p>Total student records:
            <strong>{{ students|length }}</strong>
        </p>

        <div class="table-wrap">
            <table>
                <tr>
                    <th>Student ID</th>
                    <th>Name</th>
                    <th>Gender</th>
                    <th>Age</th>
                    <th>Department</th>
                    <th>Email</th>
                    <th>Phone</th>
                    <th>City</th>
                    <th>Marks</th>
                    <th>Scholarship Fee</th>
                    <th>Join Date</th>
                </tr>

                {% for s in students %}
                <tr>
                    <td>{{ s.student_id }}</td>
                    <td>{{ s.name }}</td>
                    <td>{{ s.gender }}</td>
                    <td>{{ s.age }}</td>
                    <td>{{ s.department }}</td>
                    <td>{{ s.email }}</td>
                    <td>{{ s.phone }}</td>
                    <td>{{ s.city }}</td>
                    <td>{{ s.marks }}</td>
                    <td>{{ s.scholarship_fee }}</td>
                    <td>{{ s.join_date }}</td>
                </tr>
                {% endfor %}
            </table>
        </div>
    </div>

</div>
</body>
</html>
"""


# Login route
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("password") == APP_PASSWORD:
            session["logged_in"] = True
            return redirect(url_for("home"))

        flash("Incorrect password. Please try again.")

    return render_template_string(LOGIN_PAGE)


# Home route
@app.route("/")
@login_required
def home():
    init_db()

    with get_db() as conn:
        students = conn.execute(
            "SELECT * FROM students ORDER BY student_id"
        ).fetchall()

    return render_template_string(
        HOME_PAGE,
        students=students
    )


# Add student record
@app.route("/add", methods=["POST"])
@login_required
def add_student():
    try:
        student_id = request.form["student_id"].strip()
        name = request.form["name"].strip()
        gender = request.form["gender"].strip()
        age = int(request.form["age"])
        department = request.form["department"].strip()
        email = request.form["email"].strip()
        phone = request.form["phone"].strip()
        city = request.form["city"].strip()
        marks = Decimal(request.form["marks"])
        fee = Decimal(request.form["scholarship_fee"])
        join_date = date.fromisoformat(
            request.form["join_date"]
        )

        if not all([
            student_id, name, gender, department,
            email, phone, city
        ]):
            raise ValueError("Required field is empty")

        if age < 17 or age > 100:
            raise ValueError("Invalid age")

        if marks < 0 or marks > 100:
            raise ValueError("Invalid marks")

        if fee < 0:
            raise ValueError("Invalid fee")

        init_db()

        with get_db() as conn:
            conn.execute("""
                INSERT INTO students (
                    student_id, name, gender, age, department,
                    email, phone, city, marks,
                    scholarship_fee, join_date
                )
                VALUES (
                    %s, %s, %s, %s, %s, %s, %s,
                    %s, %s, %s, %s
                )
            """, (
                student_id, name, gender, age, department,
                email, phone, city, marks, fee, join_date
            ))

        flash("Student record saved successfully!")

    except psycopg.errors.UniqueViolation:
        flash("This Student ID already exists.")

    except (ValueError, TypeError):
        flash("Invalid data. Please check all entered values.")

    except Exception:
        flash("Unable to save the record. Please check the application.")

    return redirect(url_for("home"))


# Export dataset as CSV
@app.route("/export/csv")
@login_required
def export_csv():
    init_db()

    with get_db() as conn:
        students = conn.execute(
            "SELECT * FROM students ORDER BY student_id"
        ).fetchall()

    output = io.StringIO()

    columns = [
        "student_id", "name", "gender", "age", "department",
        "email", "phone", "city", "marks",
        "scholarship_fee", "join_date"
    ]

    writer = csv.writer(output)
    writer.writerow(columns)

    for student in students:
        writer.writerow([
            student[column] for column in columns
        ])

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=student_dataset.csv"
        }
    )


# Export dataset as JSON
@app.route("/export/json")
@login_required
def export_json():
    init_db()

    with get_db() as conn:
        students = conn.execute(
            "SELECT * FROM students ORDER BY student_id"
        ).fetchall()

    records = []

    for student in students:
        record = dict(student)
        record["join_date"] = record["join_date"].isoformat()
        record["marks"] = float(record["marks"])
        record["scholarship_fee"] = float(
            record["scholarship_fee"]
        )
        records.append(record)

    return Response(
        json.dumps(records, indent=4),
        mimetype="application/json",
        headers={
            "Content-Disposition":
            "attachment; filename=student_dataset.json"
        }
    )


# Logout route
@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# Run application
if __name__ == "__main__":
    init_db()
    app.run(debug=True)
