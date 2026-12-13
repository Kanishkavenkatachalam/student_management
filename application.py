
import os
import re
import csv
import io
import json
import statistics
from datetime import datetime, date
from flask import Flask, request, redirect, url_for, session, flash, render_template_string, Response
import psycopg

app = Flask(__name__)
app.secret_key = os.environ["SECRET_KEY"]

DATABASE_URL = os.environ["DATABASE_URL"]
APP_PASSWORD = os.environ["APP_PASSWORD"]


def get_db_connection():
    return psycopg.connect(DATABASE_URL)


def init_db():
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS raw_student_records (
                    record_id BIGSERIAL PRIMARY KEY,
                    student_id TEXT,
                    name TEXT,
                    gender TEXT,
                    age TEXT,
                    department TEXT,
                    email TEXT,
                    phone TEXT,
                    city TEXT,
                    marks TEXT,
                    scholarship_fee TEXT,
                    join_date TEXT
                )
            """)
        conn.commit()


LOGIN_PAGE = """
<!DOCTYPE html>
<html>
<head>
<title>Student Dataset Login</title>
<style>
* { box-sizing: border-box; }
body {
    font-family: Arial;
    background: #f1f4f8;
    display: flex;
    justify-content: center;
    align-items: center;
    min-height: 100vh;
    margin: 0;
}
.login-box {
    background: white;
    padding: 30px;
    width: 350px;
    border-radius: 10px;
    box-shadow: 0 3px 15px #ccc;
}
input, button {
    width: 100%;
    padding: 11px;
    margin-top: 12px;
    border: 1px solid #ccc;
    border-radius: 5px;
}
button {
    background: #1769aa;
    color: white;
    border: none;
    cursor: pointer;
}
.error { color: red; }
</style>
</head>
<body>
<div class="login-box">
    <h2>Student Dataset Login</h2>
    {% for message in get_flashed_messages() %}
        <p class="error">{{ message }}</p>
    {% endfor %}
    <form method="POST">
        <input type="password" name="password" placeholder="Enter password" required>
        <button type="submit">Login</button>
    </form>
</div>
</body>
</html>
"""


DASHBOARD_PAGE = """
<!DOCTYPE html>
<html>
<head>
<title>Student Data Management</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
* { box-sizing: border-box; }
body {
    font-family: Arial, sans-serif;
    background: #f1f4f8;
    margin: 0;
    padding: 15px;
    color: #222;
}
.container {
    background: white;
    padding: 25px;
    border-radius: 12px;
    margin: 0 auto 22px;
    max-width: 1600px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}
h2 { margin-top: 0; }
.description { margin-bottom: 18px; }
.form-grid {
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 14px 20px;
}
label {
    display: block;
    font-weight: bold;
    margin-bottom: 6px;
}
.form-grid input {
    width: 100%;
    padding: 10px;
    border: 1px solid #bbb;
    border-radius: 5px;
    font-size: 14px;
}
button, .button {
    display: inline-block;
    padding: 11px 17px;
    background: #1769aa;
    color: white;
    border: none;
    border-radius: 5px;
    text-decoration: none;
    cursor: pointer;
    margin-top: 17px;
}
.green { background: #23834a; }
.red { background: #c0392b; }
.notice {
    background: #fff2d2;
    padding: 13px;
    border-radius: 7px;
    margin: 15px 0;
}
.success { color: green; }
.table-wrap { overflow-x: auto; }
table {
    width: 100%;
    border-collapse: collapse;
    margin-top: 15px;
    white-space: nowrap;
    font-size: 14px;
}
th {
    background: #1769aa;
    color: white;
}
th, td {
    border: 1px solid #ddd;
    padding: 10px;
    text-align: left;
}
tr:nth-child(even) { background: #f8f9fb; }
@media(max-width: 750px) {
    .form-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media(max-width: 480px) {
    body { padding: 8px; }
    .container { padding: 15px; }
    .form-grid { grid-template-columns: 1fr; }
}
</style>
</head>
<body>

<div class="container">
    <h2>Student Data Entry</h2>
    <p class="description">
        Enter student data in different formats. Original values are stored without cleaning.
    </p>

    {% for message in get_flashed_messages() %}
        <p class="success">{{ message }}</p>
    {% endfor %}

    <form method="POST" action="{{ url_for('add_record') }}">
        <div class="form-grid">
            <div><label>Student ID</label><input name="student_id" type="text"></div>
            <div><label>Name</label><input name="name" type="text"></div>
            <div><label>Gender</label><input name="gender" type="text"></div>
            <div><label>Age</label><input name="age" type="text"></div>
            <div><label>Department</label><input name="department" type="text"></div>
            <div><label>Email</label><input name="email" type="text"></div>
            <div><label>Phone</label><input name="phone" type="text"></div>
            <div><label>City</label><input name="city" type="text"></div>
            <div><label>Marks</label><input name="marks" type="text"></div>
            <div><label>Scholarship Fee</label><input name="scholarship_fee" type="text"></div>
            <div><label>Join Date</label><input name="join_date" type="text"></div>
        </div>
        <button type="submit">Save Raw Record</button>
    </form>
</div>

<div class="container">
    <h2>Raw Student Dataset</h2>
    <p>Total raw records: <b>{{ records|length }}</b></p>
    <div class="notice">
        Original submitted data is displayed without cleaning or duplicate removal.
    </div>
    <div class="table-wrap">
        <table>
            <thead>
                <tr>
                    <th>Record ID</th>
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
            </thead>
            <tbody>
                {% for record in records %}
                <tr>
                    {% for value in record %}
                    <td>{{ value if value is not none else "" }}</td>
                    {% endfor %}
                </tr>
                {% else %}
                <tr><td colspan="12">No records available.</td></tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>

<div class="container">
    <h2>Cleaned Dataset Export</h2>
    <p>Cleaning and duplicate removal are applied only during export.</p>
    <a class="button green" href="{{ url_for('export_csv') }}">Download Cleaned CSV</a>
    <a class="button green" href="{{ url_for('export_json') }}">Download Cleaned JSON</a>
    <a class="button red" href="{{ url_for('logout') }}">Logout</a>
</div>

</body>
</html>
"""


def is_logged_in():
    return session.get("logged_in") is True


@app.route("/", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("password", "") == APP_PASSWORD:
            session["logged_in"] = True
            return redirect(url_for("home"))
        flash("Incorrect password")
    return render_template_string(LOGIN_PAGE)


@app.route("/home")
def home():
    if not is_logged_in():
        return redirect(url_for("login"))

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT record_id, student_id, name, gender, age,
                       department, email, phone, city, marks,
                       scholarship_fee, join_date
                FROM raw_student_records
                ORDER BY record_id ASC
            """)
            records = cur.fetchall()

    return render_template_string(DASHBOARD_PAGE, records=records)


@app.route("/add", methods=["POST"])
def add_record():
    if not is_logged_in():
        return redirect(url_for("login"))

    fields = [
        "student_id", "name", "gender", "age", "department",
        "email", "phone", "city", "marks", "scholarship_fee",
        "join_date"
    ]

    values = [request.form.get(field, "") for field in fields]

    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO raw_student_records (
                    student_id, name, gender, age, department,
                    email, phone, city, marks, scholarship_fee, join_date
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, values)
        conn.commit()

    flash("Record saved successfully.")
    return redirect(url_for("home"))


def clean_gender(value):
    value = str(value or "").strip().upper()
    if value in ["M", "MALE", "MAN"]:
        return "Male"
    if value in ["F", "FEMALE", "WOMAN"]:
        return "Female"
    if value in ["O", "OTHER"]:
        return "Other"
    return ""


def clean_age(value):
    match = re.search(r"\d+", str(value or "").strip())
    if not match:
        return None
    age = int(match.group())
    return age if 17 <= age <= 100 else None


def clean_marks(value):
    value = str(value or "").strip().replace("%", "").replace(",", "")
    try:
        number = float(value)
        return number if 0 <= number <= 100 else None
    except (ValueError, TypeError):
        return None


def clean_fee(value):
    value = str(value or "").strip()
    value = re.sub(r"(?i)rs\.?|₹|,", "", value).strip()
    try:
        number = float(value)
        return number if number >= 0 else None
    except (ValueError, TypeError):
        return None


def clean_date(value):
    value = str(value or "").strip()
    formats = [
        "%Y-%m-%d",
        "%d-%m-%Y",
        "%d/%m/%Y",
        "%m/%d/%Y",
        "%d-%m-%y",
        "%d/%m/%y",
        "%d %b %Y",
        "%d %B %Y",
        "%b %d, %Y",
        "%B %d, %Y"
    ]

    for fmt in formats:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            pass

    return None


def clean_department(value):
    value = re.sub(r"[^A-Z]", "", str(value or "").upper().strip())

    departments = {
        "CSE": "CSE",
        "COMPUTERSCIENCE": "CSE",
        "COMPUTERSCIENCEENGINEERING": "CSE",
        "ECE": "ECE",
        "ELECTRONICS": "ECE",
        "ELECTRONICSANDCOMMUNICATION": "ECE",
        "IT": "IT",
        "INFORMATIONTECHNOLOGY": "IT",
        "MECH": "MECH",
        "MECHANICAL": "MECH"
    }

    return departments.get(value, value)


def fill_numeric_missing(records, field):
    valid = [
        record[field] for record in records
        if record[field] is not None
    ]

    replacement = statistics.median(valid) if valid else 0

    for record in records:
        if record[field] is None:
            record[field] = replacement


def fill_categorical_missing(records, field):
    valid = [
        record[field] for record in records
        if record[field]
    ]

    replacement = statistics.mode(valid) if valid else "Not Available"

    for record in records:
        if not record[field]:
            record[field] = replacement


def get_cleaned_students():
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT student_id, name, gender, age, department,
                       email, phone, city, marks, scholarship_fee, join_date
                FROM raw_student_records
                ORDER BY record_id ASC
            """)
            rows = cur.fetchall()

    cleaned = []
    seen_ids = set()

    for row in rows:
        student_id = str(row[0] or "").strip()
        duplicate_key = student_id.casefold()

        if not student_id or duplicate_key in seen_ids:
            continue

        seen_ids.add(duplicate_key)

        cleaned.append({
            "Student_ID": student_id,
            "Name": str(row[1] or "").strip().title(),
            "Gender": clean_gender(row[2]),
            "Age": clean_age(row[3]),
            "Department": clean_department(row[4]),
            "Email": str(row[5] or "").strip().lower(),
            "Phone": str(row[6] or "").strip(),
            "City": str(row[7] or "").strip().title(),
            "Marks": clean_marks(row[8]),
            "Scholarship_Fee": clean_fee(row[9]),
            "Join_Date": clean_date(row[10])
        })

    for field in ["Age", "Marks", "Scholarship_Fee"]:
        fill_numeric_missing(cleaned, field)

    valid_dates = [
        record["Join_Date"] for record in cleaned
        if record["Join_Date"] is not None
    ]

    if valid_dates:
        date_replacement = date.fromordinal(
            int(statistics.median([d.toordinal() for d in valid_dates]))
        )
    else:
        date_replacement = date.today()

    for record in cleaned:
        if record["Join_Date"] is None:
            record["Join_Date"] = date_replacement

    for field in [
        "Name", "Gender", "Department", "Email", "Phone", "City"
    ]:
        fill_categorical_missing(cleaned, field)

    for record in cleaned:
        record["Join_Date"] = record["Join_Date"].isoformat()

    return cleaned


@app.route("/export/csv")
def export_csv():
    if not is_logged_in():
        return redirect(url_for("login"))

    records = get_cleaned_students()
    output = io.StringIO()

    fields = [
        "Student_ID", "Name", "Gender", "Age", "Department",
        "Email", "Phone", "City", "Marks",
        "Scholarship_Fee", "Join_Date"
    ]

    writer = csv.DictWriter(output, fieldnames=fields)
    writer.writeheader()
    writer.writerows(records)

    return Response(
        "\ufeff" + output.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={
            "Content-Disposition":
            "attachment; filename=cleaned_student_dataset.csv"
        }
    )


@app.route("/export/json")
def export_json():
    if not is_logged_in():
        return redirect(url_for("login"))

    records = get_cleaned_students()

    return Response(
        json.dumps(records, indent=4, ensure_ascii=False),
        mimetype="application/json",
        headers={
            "Content-Disposition":
            "attachment; filename=cleaned_student_dataset.json"
        }
    )


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


init_db()

if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
